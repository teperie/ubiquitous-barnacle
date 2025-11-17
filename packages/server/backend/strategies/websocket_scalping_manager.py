"""
WebSocket-based Ultra-Fast Scalping Manager
Real-time position management with strict 10-40 second holding windows
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from uuid import uuid4

from backend.api.upbit_websocket import get_websocket_client, TickData, AggregatedTick
from backend.api.upbit_client import get_upbit_client
from backend.strategies.websocket_pattern_detector import (
    get_pattern_detector,
    EntryPattern,
    PatternSignal
)
from backend.database.database import get_db
from backend.database.models import UltraFastPosition
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class WebsocketSessionStatus(Enum):
    """웹소켓 세션 상태"""
    IDLE = "idle"
    CONNECTING = "connecting"
    RUNNING = "running"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class WebsocketPosition:
    """활성 포지션"""
    ticker: str
    entry_price: float
    entry_time: datetime
    entry_pattern: EntryPattern
    position_size_pct: float  # 30-40% (보유자금의 비율)
    entry_amount_krw: float  # 진입액

    stop_loss: float
    take_profit: float
    max_holding_seconds: int

    partial_sold: bool = False
    partial_sold_time: Optional[datetime] = None
    partial_sold_price: Optional[float] = None

    @property
    def duration_seconds(self) -> int:
        """보유 시간 (초)"""
        return int((datetime.now() - self.entry_time).total_seconds())

    @property
    def is_expired(self) -> bool:
        """최대 보유 시간 초과"""
        return self.duration_seconds > self.max_holding_seconds

    @property
    def is_stop_loss(self, current_price: float) -> bool:
        """손절 조건"""
        return current_price <= self.stop_loss

    @property
    def is_take_profit(self, current_price: float) -> bool:
        """익절 조건"""
        return current_price >= self.take_profit


@dataclass
class WebsocketScalpingSession:
    """웹소켓 스켈핑 세션"""
    id: str
    status: WebsocketSessionStatus = WebsocketSessionStatus.IDLE
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None

    # 설정
    enabled_coins: List[str] = field(default_factory=list)
    position_size_pct: float = 0.35  # 30-40%, 기본 35%
    max_positions: int = 3
    max_daily_trades: int = 50

    # 통계
    active_positions: Dict[str, WebsocketPosition] = field(default_factory=dict)
    total_trades: int = 0
    daily_trades: int = 0
    total_profit: float = 0.0
    daily_profit: float = 0.0
    total_loss: float = 0.0
    daily_loss: float = 0.0

    # 상태
    error_count: int = 0
    error_message: Optional[str] = None
    last_check_time: Optional[datetime] = None


class WebsocketScalpingManager:
    """웹소켓 기반 극고속 스켈핑 매니저"""

    def __init__(self):
        self.sessions: Dict[str, WebsocketScalpingSession] = {}
        self.ws_client = get_websocket_client()
        self.pattern_detector = get_pattern_detector()
        self.upbit_client = get_upbit_client()
        self.lock = asyncio.Lock()

        logger.info("WebsocketScalpingManager initialized")

    async def create_session(self, config: Dict) -> WebsocketScalpingSession:
        """세션 생성"""
        session = WebsocketScalpingSession(
            id=str(uuid4()),
            enabled_coins=config.get('enabled_coins', []),
            position_size_pct=config.get('position_size_pct', 0.35),
            max_positions=config.get('max_positions', 3),
            max_daily_trades=config.get('max_daily_trades', 50)
        )

        async with self.lock:
            self.sessions[session.id] = session

        logger.info(f"[WS-Scalping] Session created: {session.id}")
        return session

    async def start_session(self, session_id: str) -> WebsocketScalpingSession:
        """세션 시작 (WebSocket 연결은 백그라운드에서)"""
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        session.status = WebsocketSessionStatus.CONNECTING
        session.started_at = datetime.now()

        # 콜백 등록 (백그라운드 작업 전에)
        self.ws_client.on_aggregated = self._on_aggregated_tick

        # WebSocket 연결을 백그라운드 태스크로 실행 (비동기 논블로킹)
        coins = session.enabled_coins or self._get_all_coins()
        asyncio.create_task(self._connect_websocket(session_id, coins))

        # 모니터링 루프 시작
        asyncio.create_task(self._monitor_loop(session_id))

        logger.info(f"[WS-Scalping-{session.id}] Session created, WebSocket connection starting in background")

        return session

    async def _connect_websocket(self, session_id: str, coins: List[str]) -> None:
        """백그라운드에서 WebSocket 연결 (비동기)"""
        session = self.sessions.get(session_id)
        if not session:
            return

        try:
            logger.info(f"[WS-Scalping-{session_id}] Connecting to WebSocket with {len(coins)} coins...")
            await self.ws_client.connect(coins)
            session.status = WebsocketSessionStatus.RUNNING
            logger.info(f"[WS-Scalping-{session_id}] WebSocket connected successfully")

        except Exception as e:
            session.status = WebsocketSessionStatus.ERROR
            session.error_message = str(e)
            logger.error(f"[WS-Scalping-{session_id}] WebSocket connection failed: {str(e)}")

    async def stop_session(self, session_id: str) -> WebsocketScalpingSession:
        """세션 중지"""
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")

        session.status = WebsocketSessionStatus.STOPPING

        # 모든 포지션 강제 매도
        for ticker in list(session.active_positions.keys()):
            await self._force_sell_position(session, ticker, "Session stopped")

        # WebSocket 연결 종료
        await self.ws_client.disconnect()

        session.status = WebsocketSessionStatus.STOPPED
        session.stopped_at = datetime.now()

        logger.info(f"[WS-Scalping-{session.id}] Session stopped")
        return session

    async def get_session(self, session_id: str) -> Optional[WebsocketScalpingSession]:
        """세션 조회"""
        return self.sessions.get(session_id)

    async def _on_aggregated_tick(self, agg_tick: AggregatedTick) -> None:
        """5초 집계 틱 처리"""
        try:
            # 모든 활성 세션에서 신호 확인
            for session in self.sessions.values():
                if session.status != WebsocketSessionStatus.RUNNING:
                    continue

                # 신호 감지
                signal = await self._detect_entry_signal(agg_tick.ticker, agg_tick)

                if signal:
                    # 진입 조건 확인
                    if len(session.active_positions) < session.max_positions and \
                       session.daily_trades < session.max_daily_trades:
                        await self._execute_entry(session, signal, agg_tick)

                # 기존 포지션 모니터링
                await self._check_exit_conditions(session, agg_tick)

        except Exception as e:
            logger.error(f"[WS-Scalping] Error in aggregated tick: {str(e)}")

    async def _detect_entry_signal(
        self,
        ticker: str,
        agg_tick: AggregatedTick
    ) -> Optional[PatternSignal]:
        """진입 신호 감지"""
        try:
            # 최근 틱 데이터 조회
            recent_ticks = self.ws_client.get_latest_ticks(ticker, count=100)

            if len(recent_ticks) < 10:
                return None

            # 스프레드 조회 (REST API)
            spread = self._get_spread(ticker)

            # 매수 비율
            fill_ratio = agg_tick.fill_ratio

            # 이전 평균 거래량 (최근 1시간)
            prev_avg_volume = self._get_avg_volume(ticker)

            # Pattern A 감지
            signal_a = self.pattern_detector.detect_pattern_a(
                ticker=ticker,
                current_price=agg_tick.close_price,
                recent_ticks=recent_ticks[-50:],  # 최근 5초
                prev_avg_volume=prev_avg_volume,
                spread=spread,
                fill_ratio=fill_ratio
            )

            if signal_a and self.pattern_detector.evaluate_signal(signal_a):
                # 금지 패턴 체크
                is_allowed, reason = self.pattern_detector.check_forbidden_patterns(
                    ticker=ticker,
                    current_price=agg_tick.close_price,
                    spread=spread,
                    recent_pump_pct=0.0,  # 최근 펌프 비율 (필요시 계산)
                    market_cap=0.0,  # 시가총액 (필요시 조회)
                    last_candle_color="green" if agg_tick.close_price >= agg_tick.open_price else "red"
                )

                if is_allowed:
                    return signal_a

            # Pattern B / C 감지 (유사하게)
            # 생략 (필요시 추가)

            return None

        except Exception as e:
            logger.debug(f"[Signal] Error for {ticker}: {str(e)}")
            return None

    async def _execute_entry(
        self,
        session: WebsocketScalpingSession,
        signal: PatternSignal,
        agg_tick: AggregatedTick
    ) -> None:
        """진입 실행"""
        try:
            ticker = signal.ticker
            entry_price = signal.entry_price

            # 현재 잔고 조회
            balance = self.upbit_client.get_balance("KRW")

            if balance <= 0:
                logger.warning(f"[Entry] No balance for {ticker}")
                return

            # 진입액 계산 (30-40%)
            entry_amount = balance * session.position_size_pct

            # 매수 주문
            order = self.upbit_client.buy_market_order(ticker, entry_amount)

            if not order:
                logger.error(f"[Entry] Failed to buy {ticker}")
                return

            # 포지션 생성
            position = WebsocketPosition(
                ticker=ticker,
                entry_price=entry_price,
                entry_time=datetime.now(),
                entry_pattern=signal.pattern,
                position_size_pct=session.position_size_pct,
                entry_amount_krw=entry_amount,
                stop_loss=self.pattern_detector.get_stop_loss(entry_price, signal.pattern),
                take_profit=self.pattern_detector.get_take_profit(entry_price, signal.pattern),
                max_holding_seconds=self.pattern_detector.get_holding_time_limit(signal.pattern)
            )

            async with self.lock:
                session.active_positions[ticker] = position
                session.daily_trades += 1
                session.total_trades += 1

            # 데이터베이스 저장
            await self._save_position_to_db(session.id, position)

            logger.info(
                f"[Entry-{signal.pattern.value}] {ticker} @ {entry_price:,.0f} KRW | "
                f"Amount: {entry_amount:,.0f} | "
                f"SL: {position.stop_loss:,.0f} | TP: {position.take_profit:,.0f} | "
                f"Hold: {position.max_holding_seconds}s"
            )

        except Exception as e:
            logger.error(f"[Entry] Error for {signal.ticker}: {str(e)}")

    async def _check_exit_conditions(
        self,
        session: WebsocketScalpingSession,
        agg_tick: AggregatedTick
    ) -> None:
        """매출 조건 확인"""
        try:
            ticker = agg_tick.ticker
            position = session.active_positions.get(ticker)

            if not position:
                return

            current_price = agg_tick.close_price

            # 손절 체크
            if current_price <= position.stop_loss:
                await self._execute_exit(
                    session,
                    position,
                    current_price,
                    "Stop loss",
                    1.0  # 전량 매도
                )
                return

            # 익절 체크
            if current_price >= position.take_profit:
                # 부분 매도 또는 전량 매도 판단
                profit_pct = (current_price - position.entry_price) / position.entry_price
                sell_ratio = 0.5 if 0.005 <= profit_pct < 0.015 else 1.0

                await self._execute_exit(
                    session,
                    position,
                    current_price,
                    f"Take profit ({profit_pct:.2%})",
                    sell_ratio
                )
                return

            # 시간 초과 체크
            if position.is_expired:
                await self._execute_exit(
                    session,
                    position,
                    current_price,
                    "Time limit exceeded",
                    1.0
                )
                return

        except Exception as e:
            logger.error(f"[Exit Check] Error for {agg_tick.ticker}: {str(e)}")

    async def _execute_exit(
        self,
        session: WebsocketScalpingSession,
        position: WebsocketPosition,
        current_price: float,
        reason: str,
        sell_ratio: float = 1.0
    ) -> None:
        """매출 실행"""
        try:
            ticker = position.ticker

            # 매도 주문
            holdings = self.upbit_client.get_amount(ticker)

            if holdings and holdings > 0:
                sell_amount = holdings * sell_ratio
                order = self.upbit_client.sell_market_order(ticker, sell_amount)

                if order:
                    # 수익/손실 계산
                    profit_krw = position.entry_amount_krw * (current_price - position.entry_price) / position.entry_price
                    profit_pct = (current_price - position.entry_price) / position.entry_price * 100

                    # 통계 업데이트
                    async with self.lock:
                        if profit_krw > 0:
                            session.daily_profit += profit_krw
                            session.total_profit += profit_krw
                        else:
                            session.daily_loss += abs(profit_krw)
                            session.total_loss += abs(profit_krw)

                        # 전량 매도 시만 포지션 제거
                        if sell_ratio >= 1.0:
                            del session.active_positions[ticker]

                    # 데이터베이스 업데이트
                    await self._update_position_in_db(session.id, position, current_price, reason)

                    logger.info(
                        f"[Exit-{reason}] {ticker} @ {current_price:,.0f} KRW | "
                        f"Profit: {profit_krw:+,.0f} KRW ({profit_pct:+.2f}%) | "
                        f"Duration: {position.duration_seconds}s"
                    )

        except Exception as e:
            logger.error(f"[Exit] Error for {position.ticker}: {str(e)}")

    async def _force_sell_position(
        self,
        session: WebsocketScalpingSession,
        ticker: str,
        reason: str
    ) -> None:
        """강제 매도"""
        position = session.active_positions.get(ticker)

        if position:
            current_price = self.upbit_client.get_current_price(ticker)

            if current_price:
                await self._execute_exit(session, position, current_price, reason, 1.0)

    async def _monitor_loop(self, session_id: str) -> None:
        """모니터링 루프"""
        session = self.sessions.get(session_id)

        if not session:
            return

        try:
            while session.status == WebsocketSessionStatus.RUNNING:
                session.last_check_time = datetime.now()

                # 주기적 포지션 점검
                for ticker in list(session.active_positions.keys()):
                    current_price = self.upbit_client.get_current_price(ticker)

                    if current_price:
                        position = session.active_positions.get(ticker)

                        if position:
                            # 추가 체크 로직 (필요시)
                            pass

                await asyncio.sleep(1)

        except asyncio.CancelledError:
            logger.info(f"[Monitor] Loop cancelled for {session_id}")
        except Exception as e:
            logger.error(f"[Monitor] Error in loop: {str(e)}")

    async def _save_position_to_db(
        self,
        session_id: str,
        position: WebsocketPosition
    ) -> None:
        """포지션을 데이터베이스에 저장"""
        try:
            db = next(get_db())

            db_position = UltraFastPosition(
                session_id=session_id,
                ticker=position.ticker,
                buy_price=position.entry_price,
                buy_amount=position.entry_amount_krw,
                buy_time=position.entry_time,
                current_price=position.entry_price,
                profit_pct=0.0,
                profit_krw=0.0,
                is_active=True
            )

            db.add(db_position)
            db.commit()

        except Exception as e:
            logger.error(f"[DB] Error saving position {position.ticker}: {str(e)}")

    async def _update_position_in_db(
        self,
        session_id: str,
        position: WebsocketPosition,
        current_price: float,
        reason: str
    ) -> None:
        """포지션 매도 정보 업데이트"""
        try:
            db = next(get_db())

            db_position = db.query(UltraFastPosition).filter(
                UltraFastPosition.session_id == session_id,
                UltraFastPosition.ticker == position.ticker,
                UltraFastPosition.is_active == True
            ).first()

            if db_position:
                profit_pct = (current_price - position.entry_price) / position.entry_price * 100
                profit_krw = position.entry_amount_krw * profit_pct / 100

                db_position.sell_price = current_price
                db_position.sell_time = datetime.now()
                db_position.sell_reason = reason
                db_position.profit_pct = profit_pct
                db_position.profit_krw = profit_krw
                db_position.is_active = False

                db.commit()

        except Exception as e:
            logger.error(f"[DB] Error updating position {position.ticker}: {str(e)}")

    def _get_all_coins(self) -> List[str]:
        """전체 코인 목록 조회"""
        if not self.upbit_client:
            return []

        try:
            coins = self.upbit_client.get_tickers()
            logger.info(f"[WS-Scalping] Total coins: {len(coins)}")
            return coins
        except Exception as e:
            logger.error(f"[Coins] Error: {str(e)}")
            return []

    def _get_spread(self, ticker: str) -> float:
        """스프레드 조회"""
        # 실제 구현: orderbook에서 ask/bid 조회
        return 0.001  # 기본값 0.1%

    def _get_avg_volume(self, ticker: str) -> float:
        """평균 거래량 조회"""
        # 최근 60개 틱의 평균 거래량
        ticks = self.ws_client.get_latest_ticks(ticker, count=60)

        if not ticks:
            return 1.0

        total_volume = sum(t.trade_volume for t in ticks)
        return total_volume / len(ticks)


# 글로벌 WebSocket 스켈핑 매니저 인스턴스
_websocket_manager: Optional[WebsocketScalpingManager] = None


def get_websocket_scalping_manager() -> WebsocketScalpingManager:
    """WebSocket 스켈핑 매니저 싱글톤"""
    global _websocket_manager
    if _websocket_manager is None:
        _websocket_manager = WebsocketScalpingManager()
    return _websocket_manager
