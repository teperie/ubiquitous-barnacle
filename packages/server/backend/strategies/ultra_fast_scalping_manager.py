"""
극고속 틱 기반 스켈핑 자동매매 매니저

독립적인 세션 관리를 통해 틱 단위로 거래를 실행합니다.
- 매 1분마다 코인 분석 및 거래 신호 확인
- 보유 중인 코인은 매 1초마다 익절/손절 확인
- 거래량 우선 분석으로 급등주 감지
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Optional, List, Any
from uuid import uuid4
from backend.utils.logger import get_logger
from backend.strategies.ultra_fast_scalping import UltraFastScalpingStrategy
from backend.api.upbit_client import get_upbit_client
from backend.database.database import get_db
from backend.database.models import UltraFastPosition

logger = get_logger(__name__)


class UltraFastSessionStatus(Enum):
    """세션 상태"""
    IDLE = "idle"
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class UltraFastSession:
    """극고속 스켈핑 세션"""
    id: str = field(default_factory=lambda: str(uuid4()))
    status: UltraFastSessionStatus = UltraFastSessionStatus.IDLE
    config: Dict[str, Any] = field(default_factory=dict)

    # 통계
    total_trades: int = 0
    total_profit: float = 0.0
    total_loss: float = 0.0
    daily_trades: int = 0
    daily_profit: float = 0.0
    daily_loss: float = 0.0

    # 포지션 정보
    active_positions: List[str] = field(default_factory=list)
    position_details: Dict[str, Dict[str, Any]] = field(default_factory=dict)

    # 시간 정보
    start_time: Optional[datetime] = None
    last_check_time: Optional[datetime] = None
    error_count: int = 0
    error_message: Optional[str] = None

    # 구동 태스크
    task: Optional[asyncio.Task] = None


class UltraFastScalpingManager:
    """극고속 스켈핑 자동매매 매니저"""

    def __init__(self):
        self.sessions: Dict[str, UltraFastSession] = {}
        self.upbit_client = get_upbit_client()
        self.lock = asyncio.Lock()

    async def create_session(self, config: Dict[str, Any]) -> UltraFastSession:
        """세션 생성"""
        session = UltraFastSession(config=config)
        async with self.lock:
            self.sessions[session.id] = session
        logger.info(f"[ULTRA-FAST] Session created: {session.id}")
        return session

    async def start_session(self, session_id: str) -> UltraFastSession:
        """세션 시작"""
        async with self.lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session {session_id} not found")

            session = self.sessions[session_id]
            if session.status == UltraFastSessionStatus.RUNNING:
                raise ValueError(f"Session {session_id} is already running")

            session.status = UltraFastSessionStatus.RUNNING
            session.start_time = datetime.now()

            # 백그라운드 태스크 시작
            session.task = asyncio.create_task(self._run_session(session))
            logger.info(f"[ULTRA-FAST] Session started: {session_id}")

        return session

    async def stop_session(self, session_id: str) -> UltraFastSession:
        """세션 중지"""
        async with self.lock:
            if session_id not in self.sessions:
                raise ValueError(f"Session {session_id} not found")

            session = self.sessions[session_id]
            session.status = UltraFastSessionStatus.STOPPED

            # 태스크 취소
            if session.task and not session.task.done():
                session.task.cancel()

            logger.info(f"[ULTRA-FAST] Session stopped: {session_id}")

        return session

    async def get_session(self, session_id: str) -> Optional[UltraFastSession]:
        """세션 조회"""
        return self.sessions.get(session_id)

    async def _run_session(self, session: UltraFastSession) -> None:
        """세션 메인 루프"""
        enabled_coins = session.config.get('enabled_coins') or []
        amount_per_trade = session.config.get('amount_per_trade', 50000)
        max_daily_trades = session.config.get('max_daily_trades', 100)
        take_profit_pct = session.config.get('take_profit_percent', 3.0)
        stop_loss_pct = session.config.get('stop_loss_percent', -1.5)
        volume_multiplier = session.config.get('volume_multiplier', 2.5)  # 최적화: 3.0→2.5

        # 거래할 코인 목록 결정
        coins_to_trade = enabled_coins if enabled_coins else self._get_all_coins()

        logger.info(f"[ULTRA-FAST-{session.id}] Starting with {len(coins_to_trade)} coins (all coins)")
        logger.info(f"[ULTRA-FAST-{session.id}] Config: VOL={volume_multiplier}x | BUY={amount_per_trade:,.0f} KRW | TP={take_profit_pct}% | SL={stop_loss_pct}%")

        # 현재 잔고 확인
        current_balance = self.upbit_client.get_balance("KRW")
        min_required = amount_per_trade * 0.5
        logger.info(f"[ULTRA-FAST-{session.id}] Balance: {current_balance:,.0f} KRW (min required: {min_required:,.0f} KRW)")

        # 이전 세션의 활성 포지션 복구
        restored_positions = await self._restore_positions(session.id)
        async with self.lock:
            for ticker, position_data in restored_positions.items():
                session.active_positions.append(ticker)
                session.position_details[ticker] = position_data
                logger.info(f"[ULTRA-FAST-{session.id}] Restored position: {ticker} (buy_price: {position_data['buy_price']:,.0f})")

        cycle_count = 0

        try:
            while session.status == UltraFastSessionStatus.RUNNING:
                cycle_count += 1
                session.last_check_time = datetime.now()

                try:
                    # 1. 보유 중인 코인 매도 모니터링 (매 사이클마다)
                    await self._monitor_positions(session, take_profit_pct, stop_loss_pct)

                    # 2. 매수 기회 탐색 (일일 한도 확인)
                    if session.daily_trades < max_daily_trades:
                        await self._find_and_buy(
                            session,
                            coins_to_trade,
                            amount_per_trade,
                            volume_multiplier
                        )

                    # 초단위 거래를 위해 짧은 대기
                    await asyncio.sleep(1)  # 1초 대기

                except asyncio.CancelledError:
                    logger.info(f"[ULTRA-FAST] Session {session.id} cancelled")
                    break
                except Exception as e:
                    logger.debug(f"[ULTRA-FAST] Cycle error: {str(e)}")
                    session.error_count += 1
                    session.error_message = str(e)
                    if session.error_count > 10:
                        logger.error(f"[ULTRA-FAST] Too many errors, stopping session {session.id}")
                        session.status = UltraFastSessionStatus.ERROR
                        break
                    await asyncio.sleep(5)

        except Exception as e:
            logger.error(f"[ULTRA-FAST] Fatal error: {str(e)}")
            session.status = UltraFastSessionStatus.ERROR
            session.error_message = str(e)

    async def _find_and_buy(
        self,
        session: UltraFastSession,
        coins: List[str],
        amount_per_trade: float,
        volume_multiplier: float
    ) -> None:
        """매수 기회 탐색 및 매수 실행 (배치 API 최적화)"""
        if not self.upbit_client:
            return

        try:
            # 1단계: 배치 API로 현재가 모두 조회 (1회 API 호출)
            current_prices = self.upbit_client.get_current_prices(coins)
            if not current_prices:
                logger.debug("[ULTRA-FAST] Failed to get current prices")
                return

            # 2단계: OHLCV 데이터 비동기 병렬 조회 (최대 동시성 제어)
            ohlcv_data = await self._fetch_ohlcv_concurrent(coins)

            # 3단계: 보유 현금 조회 (1회 API 호출)
            balance = self.upbit_client.get_balance("KRW")

            # 최소 필요 금액: amount_per_trade의 50% 이상 (유연한 기준)
            min_balance = amount_per_trade * 0.5
            if not balance or balance < min_balance:
                logger.debug(f"[ULTRA-FAST] Insufficient balance ({balance}KRW < {min_balance}KRW required)")
                return

            # 4단계: 신호 확인 및 매수 실행
            for ticker in coins:
                try:
                    # 현재가가 없으면 스킵
                    current_price = current_prices.get(ticker)
                    if not current_price:
                        continue

                    # OHLCV 데이터가 없으면 스킵
                    df = ohlcv_data.get(ticker)
                    if df is None or df.empty:
                        continue

                    # 전략 생성 및 신호 확인 (미리 로드된 데이터 사용)
                    strategy = UltraFastScalpingStrategy(
                        ticker=ticker,
                        upbit_client=self.upbit_client,
                        params={
                            "volume_multiplier": volume_multiplier,
                            "take_profit_percent": session.config.get('take_profit_percent', 3.0),
                            "stop_loss_percent": session.config.get('stop_loss_percent', -1.5),
                        }
                    )

                    # 미리 로드된 OHLCV로 신호 확인 (API 호출 없음)
                    signal, _, _ = strategy.check_signal(df=df)

                    if signal == "buy":
                        # 실제 매수 금액 결정
                        trade_amount = min(amount_per_trade, balance)

                        # 매수 실행
                        await self._execute_buy(session, ticker, current_price, trade_amount, strategy)

                        # 매번 한 코인씩만 매수 (동시성 제어)
                        return

                except Exception as e:
                    logger.debug(f"[ULTRA-FAST] Error analyzing {ticker}: {str(e)}")
                    continue

        except Exception as e:
            logger.debug(f"[ULTRA-FAST] Error in _find_and_buy: {str(e)}")

    async def _fetch_ohlcv_concurrent(self, coins: List[str]) -> Dict[str, Any]:
        """OHLCV 데이터를 비동기 병렬로 조회 (동시성 제어)"""
        if not self.upbit_client:
            return {}

        # 동시성 제어: 최대 10개씩 병렬 처리
        max_concurrent = 10
        ohlcv_data = {}

        async def fetch_one(ticker: str):
            try:
                df = self.upbit_client.get_ohlcv(ticker, interval="minute1", count=200)
                return ticker, df
            except Exception as e:
                logger.debug(f"[ULTRA-FAST] Failed to fetch OHLCV for {ticker}: {str(e)}")
                return ticker, None

        # 배치 처리
        for i in range(0, len(coins), max_concurrent):
            batch = coins[i:i + max_concurrent]
            tasks = [fetch_one(ticker) for ticker in batch]
            results = await asyncio.gather(*tasks)

            for ticker, df in results:
                if df is not None:
                    ohlcv_data[ticker] = df

        return ohlcv_data

    async def _execute_buy(
        self,
        session: UltraFastSession,
        ticker: str,
        price: float,
        amount: float,
        strategy: UltraFastScalpingStrategy
    ) -> None:
        """매수 실행"""
        if not self.upbit_client:
            return

        try:
            # 매수 주문
            order = self.upbit_client.buy_market(ticker, amount)
            if not order:
                logger.debug(f"[ULTRA-FAST] Failed to buy {ticker}")
                return

            # 포지션 정보 저장
            async with self.lock:
                session.active_positions.append(ticker)
                session.position_details[ticker] = {
                    "buy_price": price,
                    "amount": amount,
                    "buy_time": datetime.now().isoformat(),
                    "strategy": strategy
                }
                session.daily_trades += 1
                session.total_trades += 1

            logger.info(f"[BUY] {ticker} | {amount:,.0f}KRW @ {price:,.0f}KRW | 거래 #{session.total_trades}")

            # 포지션을 데이터베이스에 저장
            await self._save_position(session.id, ticker, session.position_details[ticker])

        except Exception as e:
            logger.error(f"[ULTRA-FAST] Error buying {ticker}: {str(e)}")

    async def _monitor_positions(
        self,
        session: UltraFastSession,
        take_profit_pct: float,
        stop_loss_pct: float
    ) -> None:
        """보유 포지션 모니터링 및 매도 (배치 API 최적화)"""
        if not self.upbit_client or not session.active_positions:
            return

        tickers_to_remove = []

        # 배치 API: 모든 보유 코인의 현재가를 한 번에 조회
        current_prices = self.upbit_client.get_current_prices(session.active_positions)
        if not current_prices:
            logger.debug("[ULTRA-FAST] Failed to get current prices for positions")
            return

        for ticker in session.active_positions[:]:  # Copy list to avoid modification during iteration
            try:
                position = session.position_details.get(ticker)
                if not position:
                    continue

                # 배치로 조회한 현재가 사용 (API 호출 없음)
                current_price = current_prices.get(ticker)
                if not current_price:
                    continue

                buy_price = position['buy_price']
                profit_pct = ((current_price - buy_price) / buy_price) * 100

                # 전략에서 매도 판단
                strategy = position.get('strategy')
                if strategy:
                    # OHLCV 데이터 조회 (매도 판단에 필수: RSI, MACD, 상승추세 계산)
                    df = self.upbit_client.get_ohlcv(ticker, interval="minute1", count=200)

                    if df is None or df.empty:
                        logger.debug(f"[ULTRA-FAST] Failed to get OHLCV for {ticker} - skipping sell check")
                        continue

                    # 매도 판단 (손절, 익절, 상승추세 보류)
                    should_sell, reason, sell_qty_ratio = strategy.should_sell(
                        current_price=current_price,
                        data=df,
                        avg_buy_price=buy_price
                    )

                    if should_sell:
                        # 매도 실행 (부분 또는 전량)
                        await self._execute_sell(ticker, current_price, position, profit_pct, reason, sell_qty_ratio)

                        # 매도 정보를 데이터베이스에 저장
                        await self._update_position_sell(session.id, ticker, position, reason)

                        # 전량 매도 시만 포지션 제거, 부분 매도는 계속 모니터링
                        if sell_qty_ratio >= 1.0:
                            tickers_to_remove.append(ticker)
                        logger.info(f"[SELL] {ticker} | {profit_pct:+.2f}% | {reason}")

            except Exception as e:
                logger.debug(f"[ULTRA-FAST] Error monitoring {ticker}: {str(e)}")

        # 매도된 코인 제거
        async with self.lock:
            for ticker in tickers_to_remove:
                if ticker in session.active_positions:
                    session.active_positions.remove(ticker)
                    profit = session.position_details.get(ticker, {}).get('profit', 0)
                    if profit > 0:
                        session.daily_profit += profit
                        session.total_profit += profit
                    else:
                        session.daily_loss += profit
                        session.total_loss += profit

    async def _execute_sell(
        self,
        ticker: str,
        price: float,
        position: Dict,
        profit_pct: float,
        reason: str,
        sell_qty_ratio: float = 1.0
    ) -> None:
        """
        매도 실행 (부분 또는 전량)

        Args:
            sell_qty_ratio: 판매량 비율 (0.0 ~ 1.0)
                - 1.0: 전량 매도 (손절, 익절 시 상승추세 종료, 시간 초과)
                - 0.5: 50% 부분 매도 (익절 시 상승추세 중 - 수익 보호 + 추가 이익 기회)
                - 0.0: 보유 (매도 안함)
        """
        if not self.upbit_client or sell_qty_ratio <= 0.0:
            return

        try:
            # 해당 코인의 보유량 조회
            holdings = self.upbit_client.get_balance(ticker)
            if holdings and holdings > 0:
                # 실제 매도량 계산 (비율에 따라)
                sell_amount = holdings * sell_qty_ratio

                # 소수 자리 처리 (최소 거래 단위 고려)
                sell_amount = round(sell_amount, 8)

                if sell_amount <= 0:
                    return

                # 매도 주문
                order = self.upbit_client.sell_market(ticker, sell_amount)
                if order:
                    # 수익/손실 계산 및 기록
                    buy_amount = position.get('amount', 0)
                    profit = buy_amount * profit_pct / 100

                    async with self.lock:
                        # 부분 매도인 경우 기존 수익에 추가
                        if sell_qty_ratio < 1.0:
                            existing_profit = position.get('profit', 0)
                            position['profit'] = existing_profit + profit
                            position['partial_sells'] = position.get('partial_sells', 0) + 1
                            logger.info(f"[ULTRA-FAST] {ticker}: {sell_qty_ratio*100:.0f}% partial sell (profit: {profit:,.0f}KRW)")
                        else:
                            position['profit'] = profit
                            logger.info(f"[ULTRA-FAST] {ticker}: full sell (profit: {profit:,.0f}KRW)")

                        position['sell_price'] = price
                        position['sell_time'] = datetime.now().isoformat()
                        position['sell_ratio'] = sell_qty_ratio

        except Exception as e:
            logger.error(f"[ULTRA-FAST] Error selling {ticker}: {str(e)}")

    def _get_all_coins(self) -> List[str]:
        """전체 코인 목록 조회"""
        if not self.upbit_client:
            return []

        try:
            # Upbit에서 전체 거래 가능한 코인 조회 (모든 코인 분석)
            coins = self.upbit_client.get_tickers()
            if coins:
                logger.info(f"[ULTRA-FAST] Total coins to analyze: {len(coins)}")
                return coins  # 전체 코인 반환 (제한 없음)
        except Exception as e:
            logger.error(f"Error getting coin list: {str(e)}")

        return []

    async def _save_position(self, session_id: str, ticker: str, position: Dict) -> None:
        """포지션을 데이터베이스에 저장"""
        try:
            db = next(get_db())

            current_price = position.get('current_price', position.get('buy_price', 0))
            profit_pct = position.get('profit_pct', 0)
            profit_krw = position.get('amount', 0) * (profit_pct / 100) if profit_pct else 0

            # 기존 포지션 조회
            existing = db.query(UltraFastPosition).filter(
                UltraFastPosition.session_id == session_id,
                UltraFastPosition.ticker == ticker,
                UltraFastPosition.is_active == True
            ).first()

            if existing:
                # 업데이트
                existing.current_price = current_price
                existing.profit_pct = profit_pct
                existing.profit_krw = profit_krw
                existing.partial_sells = position.get('partial_sells', 0)
                existing.total_sold_ratio = position.get('total_sold_ratio', 0.0)
                existing.updated_at = datetime.now()
            else:
                # 새로 생성
                db_position = UltraFastPosition(
                    session_id=session_id,
                    ticker=ticker,
                    buy_price=position.get('buy_price', 0),
                    buy_amount=position.get('amount', 0),
                    buy_time=datetime.fromisoformat(position.get('buy_time', datetime.now().isoformat())),
                    current_price=current_price,
                    profit_pct=profit_pct,
                    profit_krw=profit_krw,
                    partial_sells=position.get('partial_sells', 0),
                    is_active=True
                )
                db.add(db_position)

            db.commit()
        except Exception as e:
            logger.error(f"[ULTRA-FAST] Error saving position {ticker}: {str(e)}")

    async def _update_position_sell(self, session_id: str, ticker: str, position: Dict, reason: str) -> None:
        """포지션 매도 정보 업데이트"""
        try:
            db = next(get_db())

            db_position = db.query(UltraFastPosition).filter(
                UltraFastPosition.session_id == session_id,
                UltraFastPosition.ticker == ticker,
                UltraFastPosition.is_active == True
            ).first()

            if db_position:
                db_position.sell_price = position.get('sell_price', 0)
                db_position.sell_time = datetime.fromisoformat(position.get('sell_time', datetime.now().isoformat()))
                db_position.sell_reason = reason
                db_position.is_active = False
                db_position.updated_at = datetime.now()
                db.commit()
                logger.info(f"[ULTRA-FAST] Position saved: {ticker} - {reason}")
        except Exception as e:
            logger.error(f"[ULTRA-FAST] Error updating sell position {ticker}: {str(e)}")

    async def _restore_positions(self, session_id: str) -> Dict[str, Dict]:
        """이전 세션의 활성 포지션 복구"""
        try:
            db = next(get_db())

            # 활성 포지션만 복구
            positions = db.query(UltraFastPosition).filter(
                UltraFastPosition.session_id == session_id,
                UltraFastPosition.is_active == True
            ).all()

            restored = {}
            for pos in positions:
                restored[pos.ticker] = {
                    'buy_price': pos.buy_price,
                    'amount': pos.buy_amount,
                    'buy_time': pos.buy_time.isoformat(),
                    'current_price': pos.current_price,
                    'profit_pct': pos.profit_pct,
                    'partial_sells': pos.partial_sells,
                    'total_sold_ratio': pos.total_sold_ratio,
                    'strategy': None  # 새 세션에서 재생성
                }

            logger.info(f"[ULTRA-FAST] Restored {len(restored)} positions for session {session_id}")
            return restored
        except Exception as e:
            logger.error(f"[ULTRA-FAST] Error restoring positions: {str(e)}")
            return {}


# 글로벌 매니저 인스턴스
_manager: Optional[UltraFastScalpingManager] = None


def get_ultra_fast_manager() -> UltraFastScalpingManager:
    """극고속 스켈핑 매니저 싱글톤"""
    global _manager
    if _manager is None:
        _manager = UltraFastScalpingManager()
    return _manager
