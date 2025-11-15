"""Auto Trading Manager Service

자동 매매를 관리하고 제어하는 서비스
"""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Callable, List, Dict, Any
from uuid import uuid4


class AutoTradingStatus(Enum):
    """자동 매매 상태"""
    IDLE = "idle"                    # 대기 중
    RUNNING = "running"              # 실행 중
    PAUSED = "paused"               # 일시중지
    STOPPED = "stopped"             # 중지됨
    ERROR = "error"                 # 에러 상태
    COMPLETED = "completed"         # 완료됨


class TradingFrequency(Enum):
    """거래 빈도"""
    EVERY_1MIN = "1m"
    EVERY_5MIN = "5m"
    EVERY_15MIN = "15m"
    EVERY_30MIN = "30m"
    EVERY_1HOUR = "1h"
    EVERY_4HOUR = "4h"
    EVERY_1DAY = "1d"


@dataclass
class AutoTradingConfig:
    """자동 매매 설정"""
    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""                           # 자동 매매 이름
    strategy_type: str = "scalping"          # scalping, swing, safe
    amount_per_trade: float = 50000          # 거래당 금액
    max_daily_trades: int = 1000000               # 일일 최대 거래 수
    max_daily_loss: float = -200000          # 일일 최대 손실
    frequency: TradingFrequency = TradingFrequency.EVERY_30MIN  # 거래 빈도
    min_confidence: float = 70.0             # 최소 신뢰도
    enabled_coins: Optional[List[str]] = None  # 활성화된 코인 (None = 모든 코인)
    disabled_coins: Optional[List[str]] = None  # 비활성화된 코인
    auto_stop_loss: float = -1.0             # 자동 손절 비율 (%)
    auto_take_profit: float = 2.0            # 자동 익절 비율 (%)
    diversification_limit: float = 0.3       # 단일 코인 최대 비율 (30%)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AutoTradingSession:
    """자동 매매 세션"""
    id: str = field(default_factory=lambda: str(uuid4()))
    config: AutoTradingConfig = None
    status: AutoTradingStatus = AutoTradingStatus.IDLE
    total_trades: int = 0
    total_profit: float = 0.0
    total_loss: float = 0.0
    daily_trades: int = 0
    daily_profit: float = 0.0
    daily_loss: float = 0.0
    active_positions: List[str] = field(default_factory=list)  # 보유 중인 코인
    last_trade_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    error_count: int = 0
    trades_log: List[Dict[str, Any]] = field(default_factory=list)
    statistics: Dict[str, Any] = field(default_factory=dict)

    def is_active(self) -> bool:
        """활성 세션인지 확인"""
        return self.status == AutoTradingStatus.RUNNING

    def can_trade(self) -> bool:
        """거래 가능한지 확인"""
        return (
            self.is_active() and
            self.daily_trades < self.config.max_daily_trades and
            self.daily_loss > self.config.max_daily_loss
        )

    def add_trade(self, ticker: str, profit: float):
        """거래 기록 추가"""
        self.total_trades += 1
        self.daily_trades += 1
        self.last_trade_time = datetime.utcnow()

        if profit > 0:
            self.total_profit += profit
            self.daily_profit += profit
        else:
            self.total_loss += profit
            self.daily_loss += profit

        self.trades_log.append({
            "ticker": ticker,
            "profit": profit,
            "timestamp": datetime.utcnow().isoformat()
        })

    def reset_daily_stats(self):
        """일일 통계 초기화"""
        self.daily_trades = 0
        self.daily_profit = 0.0
        self.daily_loss = 0.0

    def add_position(self, ticker: str):
        """포지션 추가"""
        if ticker not in self.active_positions:
            self.active_positions.append(ticker)

    def remove_position(self, ticker: str):
        """포지션 제거"""
        if ticker in self.active_positions:
            self.active_positions.remove(ticker)

    def get_roi(self) -> float:
        """ROI 계산"""
        total = self.total_profit + self.total_loss
        if total == 0:
            return 0.0
        return ((self.total_profit + self.total_loss) / (self.config.amount_per_trade * self.total_trades)) * 100 if self.total_trades > 0 else 0.0

    def get_daily_roi(self) -> float:
        """일일 ROI 계산"""
        total = self.daily_profit + self.daily_loss
        if total == 0:
            return 0.0
        return (total / (self.config.amount_per_trade * self.daily_trades)) * 100 if self.daily_trades > 0 else 0.0

    def get_statistics(self) -> Dict[str, Any]:
        """통계 반환"""
        return {
            "status": self.status.value,
            "total_trades": self.total_trades,
            "daily_trades": self.daily_trades,
            "total_profit": self.total_profit,
            "total_loss": self.total_loss,
            "daily_profit": self.daily_profit,
            "daily_loss": self.daily_loss,
            "roi": self.get_roi(),
            "daily_roi": self.get_daily_roi(),
            "active_positions": self.active_positions,
            "error_count": self.error_count,
            "last_trade_time": self.last_trade_time.isoformat() if self.last_trade_time else None,
            "start_time": self.start_time.isoformat() if self.start_time else None,
        }


class AutoTradingManager:
    """자동 매매 매니저"""

    def __init__(self, market_analyzer=None, trading_service=None, upbit_client=None):
        """매니저 초기화

        Args:
            market_analyzer: 시장 분석 서비스 (선택)
            trading_service: 거래 서비스 (선택)
            upbit_client: Upbit API 클라이언트 (선택)
        """
        self.sessions: Dict[str, AutoTradingSession] = {}
        self.active_session: Optional[AutoTradingSession] = None
        self._tasks: Dict[str, asyncio.Task] = {}
        self._callbacks: Dict[str, List[Callable]] = {
            "on_trade": [],
            "on_error": [],
            "on_status_change": [],
            "on_position_change": []
        }
        self.market_analyzer = market_analyzer
        self.trading_service = trading_service
        self.upbit_client = upbit_client

    def create_session(self, config: AutoTradingConfig) -> AutoTradingSession:
        """자동 매매 세션 생성

        Args:
            config: 설정

        Returns:
            생성된 세션
        """
        self._validate_config(config)

        session = AutoTradingSession(config=config)
        self.sessions[session.id] = session

        return session

    def start_session(self, session_id: str) -> AutoTradingSession:
        """세션 시작

        Args:
            session_id: 세션 ID

        Returns:
            시작된 세션

        Raises:
            ValueError: 유효하지 않은 세션 ID
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]

        # 기존 활성 세션 중지
        if self.active_session and self.active_session.id != session_id:
            self.stop_session(self.active_session.id)

        # 세션 시작
        session.status = AutoTradingStatus.RUNNING
        session.start_time = datetime.utcnow()
        self.active_session = session

        # 백그라운드 거래 루프 시작
        if self.market_analyzer and self.trading_service:
            try:
                task = asyncio.create_task(self._run_trading_loop(session_id))
                self._tasks[session_id] = task
            except RuntimeError:
                # 이벤트 루프가 없을 때 대비
                self._emit_event("on_error", {
                    "session_id": session_id,
                    "error": "Cannot start trading loop: no event loop"
                })

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "running"
        })

        return session

    def stop_session(self, session_id: str) -> AutoTradingSession:
        """세션 중지

        Args:
            session_id: 세션 ID

        Returns:
            중지된 세션

        Raises:
            ValueError: 유효하지 않은 세션 ID
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]

        # 백그라운드 작업 취소
        if session_id in self._tasks:
            task = self._tasks[session_id]
            if not task.done():
                task.cancel()
            del self._tasks[session_id]

        # 모든 포지션 청산
        session.active_positions.clear()

        # 세션 상태 업데이트
        session.status = AutoTradingStatus.STOPPED
        session.end_time = datetime.utcnow()

        if self.active_session and self.active_session.id == session_id:
            self.active_session = None

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "stopped"
        })

        return session

    def pause_session(self, session_id: str) -> AutoTradingSession:
        """세션 일시중지

        Args:
            session_id: 세션 ID

        Returns:
            일시중지된 세션
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]
        session.status = AutoTradingStatus.PAUSED

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "paused"
        })

        return session

    def resume_session(self, session_id: str) -> AutoTradingSession:
        """세션 재개

        Args:
            session_id: 세션 ID

        Returns:
            재개된 세션
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]
        session.status = AutoTradingStatus.RUNNING

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "running"
        })

        return session

    def record_trade(
        self,
        session_id: str,
        ticker: str,
        profit: float
    ) -> AutoTradingSession:
        """거래 기록

        Args:
            session_id: 세션 ID
            ticker: 코인
            profit: 수익/손실

        Returns:
            업데이트된 세션
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]
        session.add_trade(ticker, profit)

        self._emit_event("on_trade", {
            "session_id": session_id,
            "ticker": ticker,
            "profit": profit
        })

        return session

    def add_position(
        self,
        session_id: str,
        ticker: str
    ) -> AutoTradingSession:
        """포지션 추가

        Args:
            session_id: 세션 ID
            ticker: 코인

        Returns:
            업데이트된 세션
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]
        session.add_position(ticker)

        self._emit_event("on_position_change", {
            "session_id": session_id,
            "action": "add",
            "ticker": ticker
        })

        return session

    def remove_position(
        self,
        session_id: str,
        ticker: str
    ) -> AutoTradingSession:
        """포지션 제거

        Args:
            session_id: 세션 ID
            ticker: 코인

        Returns:
            업데이트된 세션
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]
        session.remove_position(ticker)

        self._emit_event("on_position_change", {
            "session_id": session_id,
            "action": "remove",
            "ticker": ticker
        })

        return session

    def get_session(self, session_id: str) -> Optional[AutoTradingSession]:
        """세션 조회

        Args:
            session_id: 세션 ID

        Returns:
            세션, 없으면 None
        """
        return self.sessions.get(session_id)

    def get_active_session(self) -> Optional[AutoTradingSession]:
        """활성 세션 조회

        Returns:
            활성 세션, 없으면 None
        """
        return self.active_session

    def list_sessions(self) -> List[AutoTradingSession]:
        """모든 세션 조회

        Returns:
            세션 리스트
        """
        return list(self.sessions.values())

    def delete_session(self, session_id: str) -> bool:
        """세션 삭제

        Args:
            session_id: 세션 ID

        Returns:
            삭제 성공 여부
        """
        if session_id not in self.sessions:
            return False

        session = self.sessions[session_id]

        # 실행 중이면 먼저 중지
        if session.is_active():
            self.stop_session(session_id)

        del self.sessions[session_id]
        return True

    def register_callback(self, event: str, callback: Callable) -> None:
        """이벤트 콜백 등록

        Args:
            event: 이벤트 이름 (on_trade, on_error, on_status_change, on_position_change)
            callback: 콜백 함수
        """
        if event in self._callbacks:
            self._callbacks[event].append(callback)

    async def _run_trading_loop(self, session_id: str) -> None:
        """거래 메인 루프 (비동기)

        Args:
            session_id: 세션 ID
        """
        import logging
        logger = logging.getLogger(__name__)

        session = self.sessions.get(session_id)
        if not session:
            logger.error(f"Session {session_id} not found")
            return

        try:
            # frequency를 초 단위로 변환
            frequency_seconds = self._frequency_to_seconds(session.config.frequency)
            logger.info(f"[AUTO-TRADING] 세션 시작: {session.config.name}")
            logger.info(f"[AUTO-TRADING] 거래 빈도: {session.config.frequency.value} (약{frequency_seconds}초)")
            logger.info(f"[AUTO-TRADING] 전략: {session.config.strategy_type}")
            logger.info(f"[AUTO-TRADING] 1회 거래액: {session.config.amount_per_trade:,.0f} KRW")
            logger.info(f"[AUTO-TRADING] 익절: {session.config.auto_take_profit}%, 손절: {session.config.auto_stop_loss}%")

            cycle_count = 0
            while session.status == AutoTradingStatus.RUNNING:
                try:
                    # frequency 간격으로 대기
                    await asyncio.sleep(frequency_seconds)
                    cycle_count += 1

                    # 거래 실행
                    if session.status == AutoTradingStatus.RUNNING:
                        logger.info(f"\n[CYCLE #{cycle_count}] 거래 사이클 시작 - {asyncio.get_event_loop().time()}")
                        await self._analyze_and_trade(session)
                        logger.info(f"[CYCLE #{cycle_count}] 거래 사이클 완료")

                except asyncio.CancelledError:
                    logger.info(f"[AUTO-TRADING] 세션 취소됨")
                    break
                except Exception as e:
                    logger.error(f"[AUTO-TRADING] 에러 발생: {str(e)}", exc_info=True)
                    self._emit_event("on_error", {
                        "session_id": session_id,
                        "error": str(e)
                    })
                    await asyncio.sleep(5)  # 에러 후 5초 대기

        except Exception as e:
            logger.error(f"[AUTO-TRADING] 치명적 에러: {str(e)}", exc_info=True)
            session.status = AutoTradingStatus.ERROR
            session.error_message = str(e)
            self._emit_event("on_error", {
                "session_id": session_id,
                "error": str(e)
            })

    async def _analyze_and_trade(self, session: AutoTradingSession) -> None:
        """시장 분석 및 거래 실행 (매도 모니터링 + 매수 실행)

        Args:
            session: 세션
        """
        import logging
        logger = logging.getLogger(__name__)

        try:
            from datetime import datetime
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # 1단계: 활성 포지션 모니터링 및 매도 실행
            logger.info(f"  [1단계] 활성 포지션 모니터링 시작...")
            await self._monitor_and_close_positions(session)
            logger.info(f"  [1단계] 활성 포지션 모니터링 완료")
            logger.info(f"         현재 보유 포지션: {', '.join(session.active_positions) if session.active_positions else '없음'}")
            logger.info(f"         누적 거래: {session.total_trades}회 (수익: {session.total_profit:+,.0f} KRW)")

            # 2단계: 새로운 매수 기회 탐색
            logger.info(f"  [2단계] 매수 기회 탐색 시작...")
            logger.info(f"         거래 가능 여부: {session.can_trade()}")
            logger.info(f"         일일 거래: {session.daily_trades}/{session.config.max_daily_trades}")
            logger.info(f"         일일 손실: {session.daily_loss:,.0f} KRW (한도: {session.config.max_daily_loss:,.0f} KRW)")

            if session.can_trade():
                # 2-0단계: 시장 데이터 수집 및 코인 분석
                logger.info(f"  [2-0단계] 시장 데이터 수집 및 코인 분석 중...")
                await self._analyze_all_coins(session)
                logger.info(f"  [2-0단계] 코인 분석 완료")

                logger.info(f"  [2-1단계] 최고 신뢰도 코인 검색 중...")
                best_coin = await self._get_best_coin(session)

                if not best_coin:
                    logger.warning(f"  [2-1단계] 조건을 만족하는 코인 없음")
                    logger.info(f"         필터 조건: 신뢰도 >= {session.config.min_confidence}%")
                    logger.info(f"                   전략: {session.config.strategy_type}")
                    return

                logger.info(f"  [2-1단계] 최고 신뢰도 코인 발견!")
                logger.info(f"         코인: {best_coin['ticker']}")
                logger.info(f"         현재가: {best_coin['price']:,.0f} KRW")
                logger.info(f"         신뢰도: {best_coin['confidence']:.1f}%")

                # 거래 실행
                logger.info(f"  [2-2단계] 매수 주문 실행...")
                await self._execute_trade(session, best_coin["ticker"])
                logger.info(f"  [2-2단계] 매수 주문 완료")
            else:
                reason = "일일 거래 한도 초과" if session.daily_trades >= session.config.max_daily_trades else "일일 손실 한도 초과"
                logger.warning(f"  [2단계] 거래 불가능 ({reason})")

        except Exception as e:
            logger.error(f"  [ERROR] 거래 분석 중 에러 발생: {str(e)}", exc_info=True)
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": str(e)
            })

    async def _monitor_and_close_positions(self, session: AutoTradingSession) -> None:
        """활성 포지션 모니터링 및 익절/손절 실행

        Args:
            session: 세션
        """
        import logging
        logger = logging.getLogger(__name__)

        if not self.trading_service or not self.upbit_client:
            logger.warning("  [모니터링] TradingService 또는 UpbitClient 미초기화")
            return

        try:
            # 활성 포지션 조회
            open_positions = self.trading_service.get_open_positions()
            logger.info(f"  [모니터링] 활성 포지션 조회: {len(open_positions)}개")

            if not open_positions:
                logger.debug("  [모니터링] 보유 중인 포지션 없음")
                return

            # 현재가를 조회하고 수익률을 계산해서 정렬
            positions_with_profit = []

            for position in open_positions:
                try:
                    current_price = self.upbit_client.get_current_price(position.ticker)
                    if current_price:
                        profit_pct = ((current_price - position.avg_buy_price) / position.avg_buy_price) * 100
                        positions_with_profit.append({
                            'position': position,
                            'current_price': current_price,
                            'profit_pct': profit_pct
                        })
                except Exception as e:
                    logger.debug(f"  [모니터링] {position.ticker} 현재가 조회 실패: {str(e)}")

            # 수익률 높은 순으로 정렬 (수익 많이 나는 코인부터 확인)
            positions_with_profit.sort(key=lambda x: x['profit_pct'], reverse=True)

            logger.info(f"  [모니터링] 수익률 순위:")
            for idx, item in enumerate(positions_with_profit, 1):
                logger.info(f"             {idx}. {item['position'].ticker}: {item['profit_pct']:+.2f}%")

            for item in positions_with_profit:
                position = item['position']
                current_price = item['current_price']
                try:
                    # 포지션의 현재가는 이미 업데이트됨 (위에서 fetching함)
                    profit_pct = position.get_profit_percent()

                    # 평단가와 현재가의 차이 계산
                    price_diff = current_price - position.avg_buy_price
                    price_diff_pct = (price_diff / position.avg_buy_price) * 100 if position.avg_buy_price > 0 else 0

                    logger.info(f"  [모니터링] {position.ticker}")
                    logger.info(f"             평단가: {position.avg_buy_price:,.0f} KRW")
                    logger.info(f"             현재가: {current_price:,.0f} KRW")
                    logger.info(f"             차이: {price_diff:+,.0f} KRW ({price_diff_pct:+.2f}%)")
                    logger.info(f"             수익률: {profit_pct:+.2f}%")
                    logger.info(f"             익절가: {position.target_take_profit_price:,.0f} KRW")
                    logger.info(f"             손절가: {position.target_stop_loss_price:,.0f} KRW")

                    # 익절/손절 여부 확인
                    sell_reason = self._check_sell_triggers(
                        position,
                        session.config.auto_take_profit,
                        session.config.auto_stop_loss
                    )

                    if sell_reason:
                        logger.warning(f"  [매도신호] {position.ticker} - {sell_reason.upper()}")
                        logger.warning(f"             평단가 대비: {price_diff_pct:+.2f}%")
                        logger.warning(f"             예상 수익: {price_diff * position.quantity:+,.0f} KRW")
                        # 매도 주문 실행
                        await self._execute_sell_order(
                            session=session,
                            position=position,
                            current_price=current_price,
                            reason=sell_reason
                        )
                    else:
                        logger.debug(f"  [모니터링] {position.ticker} - 계속 보유 (평단가 대비: {price_diff_pct:+.2f}%)")

                except Exception as e:
                    logger.error(f"  [모니터링] {position.ticker} 모니터링 실패: {str(e)}", exc_info=True)
                    self._emit_event("on_error", {
                        "session_id": session.id,
                        "error": f"Failed to monitor position {position.ticker}: {str(e)}"
                    })

        except Exception as e:
            logger.error(f"  [모니터링] 포지션 모니터링 실패: {str(e)}", exc_info=True)
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": f"Failed to monitor positions: {str(e)}"
            })

    def _check_sell_triggers(
        self,
        position,
        take_profit_percent: float,
        stop_loss_percent: float
    ) -> Optional[str]:
        """익절/손절 트리거 확인

        Args:
            position: 포지션
            take_profit_percent: 익절 목표 수익률 (%)
            stop_loss_percent: 손절 목표 손실률 (%)

        Returns:
            "take_profit", "stop_loss", 또는 None
        """
        # 손절 체크 (먼저 확인, 우선순위 높음)
        if position.should_stop_loss(stop_loss_percent):
            return "stop_loss"

        # 익절 체크
        if position.should_take_profit(take_profit_percent):
            return "take_profit"

        return None

    async def _analyze_all_coins(self, session: AutoTradingSession) -> None:
        """시장의 모든 코인 분석

        Args:
            session: 세션
        """
        import logging
        logger = logging.getLogger(__name__)

        if not self.upbit_client or not self.market_analyzer:
            logger.warning("  [2-0단계] UpbitClient 또는 MarketAnalyzer 미초기화")
            return

        try:
            # 활성화된 코인 목록 결정
            if session.config.enabled_coins:
                coins_to_analyze = session.config.enabled_coins
            else:
                # 활성화된 코인이 없으면 인기 코인 상위 50개 분석
                coins_to_analyze = self._get_popular_coins(limit=50)

            if not coins_to_analyze:
                logger.warning("  [2-0단계] 분석할 코인이 없음")
                return

            logger.debug(f"  [2-0단계] 분석 대상 코인: {len(coins_to_analyze)}개")

            # 비활성화된 코인 제외
            if session.config.disabled_coins:
                coins_to_analyze = [
                    c for c in coins_to_analyze
                    if c not in session.config.disabled_coins
                ]

            # 각 코인 분석
            analyzed_count = 0
            failed_count = 0

            for ticker in coins_to_analyze:
                try:
                    # 현재가 조회
                    current_price = self.upbit_client.get_current_price(ticker)
                    if not current_price:
                        failed_count += 1
                        continue

                    # 가격 이력 조회 (임시: 더미 데이터 - 실제로는 캔들 데이터 필요)
                    price_history = await self._get_price_history(ticker)
                    if not price_history:
                        failed_count += 1
                        continue

                    # 거래 데이터 조회
                    trading_data = await self._get_trading_data(ticker)

                    # 코인 분석
                    try:
                        self.market_analyzer.analyze_coin(
                            ticker=ticker,
                            current_price=current_price,
                            price_history=price_history,
                            trading_data=trading_data
                        )
                        analyzed_count += 1
                    except ValueError as e:
                        logger.debug(f"  [2-0단계] {ticker} 분석 실패: {str(e)}")
                        failed_count += 1

                except Exception as e:
                    logger.debug(f"  [2-0단계] {ticker} 데이터 조회 실패: {str(e)}")
                    failed_count += 1

            logger.info(f"  [2-0단계] 분석 완료: {analyzed_count}개 성공, {failed_count}개 실패")

        except Exception as e:
            logger.error(f"  [2-0단계] 코인 분석 중 에러: {str(e)}", exc_info=True)

    def _get_popular_coins(self, limit: int = 50) -> List[str]:
        """인기 코인 목록 조회 (Upbit API에서 동적으로 조회)

        Args:
            limit: 반환할 코인 수

        Returns:
            코인 심볼 리스트
        """
        import logging
        logger = logging.getLogger(__name__)

        try:
            if not self.upbit_client:
                logger.warning("UpbitClient가 없어서 기본 코인 목록 사용")
                # Fallback: 기본 인기 코인
                return [
                    "KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL",
                    "KRW-LTC", "KRW-DOGE", "KRW-BCH", "KRW-EOS",
                    "KRW-TRX", "KRW-AAVE", "KRW-ETC", "KRW-ALGO"
                ][:limit]

            # Upbit API에서 KRW 마켓 모든 코인 조회
            all_tickers = self.upbit_client.get_tickers(fiat="KRW")

            if not all_tickers:
                logger.warning("Upbit API에서 코인 목록을 가져올 수 없음")
                return []

            logger.debug("Upbit에서 조회한 코인 수: {}".format(len(all_tickers)))

            # 상위 인기 코인을 우선순위로 정렬
            popular_order = [
                "KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL",
                "KRW-LTC", "KRW-DOGE", "KRW-BCH", "KRW-EOS",
                "KRW-TRX", "KRW-AAVE", "KRW-ETC", "KRW-ALGO",
                "KRW-STETH", "KRW-USDT"
            ]

            # 우선순위 코인 먼저, 나머지는 목록 순서대로
            sorted_coins = []
            for coin in popular_order:
                if coin in all_tickers:
                    sorted_coins.append(coin)

            # 우선순위 외의 코인들 추가
            for coin in all_tickers:
                if coin not in sorted_coins:
                    sorted_coins.append(coin)

            return sorted_coins[:limit]

        except Exception as e:
            logger.error("인기 코인 조회 실패: {}".format(str(e)))
            return []

    async def _get_price_history(self, ticker: str, period: int = 200) -> List[Dict]:
        """코인 가격 이력 조회 (실제 캔들 데이터)

        Args:
            ticker: 코인 심볼
            period: 조회 기간 (캔들 수)

        Returns:
            가격 이력 (open, high, low, close, volume)
        """
        import logging
        logger = logging.getLogger(__name__)

        try:
            if not self.upbit_client:
                return []

            # Upbit API에서 실제 캔들 데이터 조회 (일봉, 최대 200개)
            df = self.upbit_client.get_ohlcv(ticker, interval="day", count=min(period, 200))

            if df is None or df.empty:
                logger.debug(f"  [2-0단계] {ticker} 캔들 데이터 없음")
                return []

            # DataFrame을 리스트로 변환
            price_history = []
            for _, row in df.iterrows():
                price_history.append({
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"])
                })

            return price_history

        except Exception as e:
            logger.debug(f"  [2-0단계] 가격 이력 조회 실패 ({ticker}): {str(e)}")
            return []

    async def _get_trading_data(self, ticker: str) -> Dict[str, Any]:
        """코인 거래 데이터 조회

        Args:
            ticker: 코인 심볼

        Returns:
            거래 데이터 (volume, volume_average, market_cap_rank)
        """
        import logging
        logger = logging.getLogger(__name__)

        try:
            # 실제로는 Upbit API나 외부 API에서 데이터를 조회해야 함
            # 임시: 더미 데이터
            import random

            return {
                "volume": random.uniform(10000000, 100000000),
                "volume_average": random.uniform(5000000, 50000000),
                "market_cap_rank": random.randint(1, 200)
            }

        except Exception as e:
            logger.debug(f"거래 데이터 조회 실패 ({ticker}): {str(e)}")
            return {
                "volume": 0,
                "volume_average": 0,
                "market_cap_rank": None
            }

    async def _get_best_coin(self, session: AutoTradingSession) -> Optional[Dict]:
        """최고 신뢰도 코인 조회

        Args:
            session: 세션

        Returns:
            최고 신뢰도 코인 정보 또는 None
        """
        if not self.market_analyzer:
            return None

        try:
            # 전략에 따라 최고 코인 조회
            if session.config.strategy_type == "scalping" or session.config.strategy_type == "ultra_fast_scalping":
                coins = self.market_analyzer.get_best_coins_for_scalping(limit=1)
            elif session.config.strategy_type == "swing":
                coins = self.market_analyzer.get_best_coins_for_swing(limit=1)
            else:  # safe
                coins = self.market_analyzer.get_best_coins_for_safe_trading(limit=1)

            if not coins:
                return None

            best = coins[0]

            # 신뢰도 확인
            if best.confidence < session.config.min_confidence:
                return None

            # 활성화/비활성화 코인 확인
            if session.config.enabled_coins:
                if best.ticker not in session.config.enabled_coins:
                    return None

            if session.config.disabled_coins:
                if best.ticker in session.config.disabled_coins:
                    return None

            return {
                "ticker": best.ticker,
                "confidence": best.confidence,
                "price": best.metrics.current_price
            }

        except Exception as e:
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": f"Failed to analyze coins: {str(e)}"
            })
            return None

    async def _execute_trade(self, session: AutoTradingSession, ticker: str) -> None:
        """거래 실행 (잔고 확인 후 매수)

        Args:
            session: 세션
            ticker: 코인 티커
        """
        import logging
        logger = logging.getLogger(__name__)

        if not self.trading_service or not self.upbit_client:
            logger.error(f"  [거래실행] TradingService 또는 UpbitClient 미초기화")
            return

        try:
            # 1. 현재 현금 잔고 조회
            logger.info(f"  [거래실행] 현금 잔고 조회 중...")
            available_balance = self.upbit_client.get_balance("KRW")

            if available_balance is None:
                logger.warning(f"  [거래실행] 현금 잔고 조회 실패")
                available_balance = 0

            logger.info(f"  [거래실행] 현재 현금 잔고: {available_balance:,.0f} KRW")
            logger.info(f"  [거래실행] 요청 매수액: {session.config.amount_per_trade:,.0f} KRW")

            # 2. 현금 부족 시 최대 가능액으로 조정
            trade_amount = session.config.amount_per_trade

            if available_balance < session.config.amount_per_trade:
                # 최소 거래액 확인 (100,000 KRW 이상이어야 거래 가능)
                minimum_trade_amount = 100000

                if available_balance >= minimum_trade_amount:
                    shortage = session.config.amount_per_trade - available_balance
                    trade_amount = available_balance
                    logger.warning(f"  [거래실행] 현금 부족 ({shortage:,.0f} KRW 부족)")
                    logger.warning(f"  [거래실행] 가능한 최대액으로 조정: {trade_amount:,.0f} KRW → {available_balance:,.0f} KRW")
                else:
                    logger.error(f"  [거래실행] 최소 거래액 미만 (최소: {minimum_trade_amount:,.0f} KRW, 보유: {available_balance:,.0f} KRW)")
                    self._emit_event("on_error", {
                        "session_id": session.id,
                        "error": f"Insufficient balance for {ticker}: minimum {minimum_trade_amount:,.0f}, have {available_balance:,.0f}"
                    })
                    return
            else:
                logger.info(f"  [거래실행] 잔고 충분함 - 요청액으로 진행")

            # 3. 현재가 조회 (Upbit API에서 실시간 조회)
            logger.info(f"  [거래실행] {ticker} 현재가 조회 중...")
            current_price = self.upbit_client.get_current_price(ticker)

            if not current_price:
                raise Exception(f"Failed to get current price for {ticker}")

            logger.info(f"  [거래실행] {ticker} 현재가: {current_price:,.0f} KRW")

            # 4. 매수 주문 실행 (조정된 금액으로)
            logger.info(f"  [거래실행] {ticker} 매수 주문 실행 중...")
            # 세션의 거래액을 임시로 조정
            original_amount = session.config.amount_per_trade
            session.config.amount_per_trade = trade_amount

            order = await self._execute_buy_order(ticker, current_price, session)

            if order:
                logger.info(f"  [거래실행] {ticker} 매수 완료")
                logger.info(f"             주문 UUID: {order.get('uuid', 'N/A')}")
                logger.info(f"             거래액: {trade_amount:,.0f} KRW")
                logger.info(f"             익절가: {order.get('target_take_profit_price', 'N/A')}")
                logger.info(f"             손절가: {order.get('target_stop_loss_price', 'N/A')}")

                # 거래 기록
                profit = 0  # 매수는 손익 0
                self.record_trade(session.id, ticker, profit)
            else:
                logger.warning(f"  [거래실행] {ticker} 매수 실패")

            # 세션의 거래액 복원
            session.config.amount_per_trade = original_amount

        except Exception as e:
            logger.error(f"  [거래실행] {ticker} 거래 실행 실패: {str(e)}", exc_info=True)
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": f"Failed to execute trade: {str(e)}"
            })

    async def _execute_buy_order(self, ticker: str, price: float, session: AutoTradingSession):
        """매수 주문 실행 (.env의 TRADING_MODE에 따라 자동으로 구분)

        Args:
            ticker: 코인 티커
            price: 현재가
            session: 세션

        Returns:
            주문 객체 또는 None
        """
        import logging
        logger = logging.getLogger(__name__)

        if not self.upbit_client or not self.trading_service:
            logger.error(f"      [주문] TradingService 또는 UpbitClient 미초기화")
            return None

        try:
            from backend.utils.config import get_settings
            settings = get_settings()

            logger.info(f"      [주문] 거래 모드: {settings.trading_mode.upper()}")

            order_uuid = None
            order_obj = None

            # TRADING_MODE에 따라 자동으로 구분 (설정에서 결정)
            if settings.trading_mode != "simulation":
                # 실제 거래 모드 (TRADING_MODE=real)
                # Upbit에 시장가 매수 주문
                logger.info(f"      [주문] Upbit API 시장가 매수 주문 전송 중...")
                order_result = self.upbit_client.buy_market_order(
                    ticker=ticker,
                    price=session.config.amount_per_trade
                )

                if not order_result:
                    raise Exception(f"Upbit buy_market_order failed for {ticker}")

                order_uuid = order_result.get("uuid")
                logger.info(f"      [주문] 주문 완료 - UUID: {order_uuid}")

                # TradingService에 거래 기록
                logger.info(f"      [주문] 거래 기록 저장 중...")
                order_obj = self.trading_service.execute_buy_order(
                    ticker=ticker,
                    amount=session.config.amount_per_trade,
                    price=price,
                    strategy_name=f"auto_{session.config.strategy_type}"
                )
                logger.info(f"      [주문] 거래 기록 저장 완료")
            else:
                logger.info(f"      [주문] 시뮬레이션 모드 - 실제 거래 수행 안함")

            # 포지션에 익절/손절 목표가 설정
            logger.info(f"      [주문] 익절/손절 목표가 설정 중...")
            position = self.trading_service.get_position(ticker)
            if position:
                position.set_profit_targets(
                    entry_price=price,
                    take_profit_percent=session.config.auto_take_profit,
                    stop_loss_percent=session.config.auto_stop_loss
                )
                logger.info(f"      [주문] 익절가: {position.target_take_profit_price:,.0f} KRW")
                logger.info(f"      [주문] 손절가: {position.target_stop_loss_price:,.0f} KRW")
            else:
                logger.warning(f"      [주문] 포지션을 찾을 수 없음")

            # 포지션 추가
            if ticker not in session.active_positions:
                session.active_positions.append(ticker)
                logger.info(f"      [주문] 세션에 포지션 추가: {ticker}")
                self._emit_event("on_position_change", {
                    "session_id": session.id,
                    "action": "add",
                    "ticker": ticker,
                    "price": price,
                    "amount": session.config.amount_per_trade,
                    "order_uuid": order_uuid,
                    "target_take_profit_price": position.target_take_profit_price if position else 0,
                    "target_stop_loss_price": position.target_stop_loss_price if position else 0,
                    "mode": "simulation" if settings.trading_mode == "simulation" else "real"
                })

            return {
                "ticker": ticker,
                "price": price,
                "amount": session.config.amount_per_trade,
                "uuid": order_uuid,
                "order": order_obj,
                "target_take_profit_price": position.target_take_profit_price if position else 0,
                "target_stop_loss_price": position.target_stop_loss_price if position else 0,
                "mode": "simulation" if settings.trading_mode == "simulation" else "real"
            }

        except Exception as e:
            logger.error(f"      [주문] 매수 주문 실패: {str(e)}", exc_info=True)
            raise Exception(f"Buy order failed for {ticker}: {str(e)}")

    async def _execute_sell_order(
        self,
        session: AutoTradingSession,
        position,
        current_price: float,
        reason: str
    ) -> bool:
        """매도 주문 실행 (익절/손절)

        Args:
            session: 세션
            position: 포지션 객체
            current_price: 현재가
            reason: 매도 사유 ("take_profit" 또는 "stop_loss")

        Returns:
            매도 성공 여부
        """
        if not self.upbit_client or not self.trading_service:
            return False

        try:
            from backend.utils.config import get_settings
            settings = get_settings()

            ticker = position.ticker
            quantity = position.quantity

            # TRADING_MODE에 따라 실거래/시뮬레이션 구분
            order_uuid = None
            if settings.trading_mode != "simulation":
                # 실제 거래 모드: Upbit API로 매도 주문
                order_result = self.upbit_client.sell_market_order(
                    ticker=ticker,
                    volume=quantity
                )

                if not order_result:
                    raise Exception(f"Upbit sell_market_order failed for {ticker}")

                order_uuid = order_result.get("uuid")

            # TradingService에 매도 주문 기록
            sell_order = self.trading_service.execute_sell_order(
                ticker=ticker,
                price=current_price,
                quantity=quantity,
                strategy_name=f"auto_{session.config.strategy_type}_{reason}"
            )

            # 수익/손실 계산
            profit = (current_price - position.avg_buy_price) * quantity
            profit_percent = position.get_profit_percent()

            # 거래 기록
            self.record_trade(session.id, ticker, profit)

            # 포지션에서 제거
            self.remove_position(session.id, ticker)

            # 이벤트 발생 (UI 업데이트)
            self._emit_event("on_position_change", {
                "session_id": session.id,
                "action": "remove",
                "ticker": ticker,
                "sell_price": current_price,
                "buy_price": position.avg_buy_price,
                "quantity": quantity,
                "profit": profit,
                "profit_percent": profit_percent,
                "reason": reason,
                "order_uuid": order_uuid,
                "mode": "simulation" if settings.trading_mode == "simulation" else "real"
            })

            return True

        except Exception as e:
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": f"Sell order failed for {position.ticker}: {str(e)}"
            })
            return False

    @staticmethod
    def _frequency_to_seconds(frequency: 'TradingFrequency') -> int:
        """거래 빈도를 초 단위로 변환

        Args:
            frequency: 거래 빈도

        Returns:
            초 단위 시간
        """
        frequency_map = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "30m": 1800,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400
        }

        if hasattr(frequency, 'value'):
            freq_str = frequency.value
        else:
            freq_str = str(frequency)

        return frequency_map.get(freq_str, 1800)  # 기본값: 30분

    def _emit_event(self, event: str, data: Dict[str, Any]) -> None:
        """이벤트 발생

        Args:
            event: 이벤트 이름
            data: 이벤트 데이터
        """
        if event in self._callbacks:
            for callback in self._callbacks[event]:
                try:
                    callback(data)
                except Exception as e:
                    print(f"Error in callback: {e}")

    @staticmethod
    def _validate_config(config: AutoTradingConfig) -> None:
        """설정 검증

        Args:
            config: 설정

        Raises:
            ValueError: 유효하지 않은 설정
        """
        if not config.name:
            raise ValueError("Session name is required")

        if config.strategy_type not in ["scalping", "swing", "safe", "ultra_fast_scalping"]:
            raise ValueError("Invalid strategy type")

        if config.amount_per_trade <= 0:
            raise ValueError("Amount per trade must be positive")

        if config.amount_per_trade < 5000:
            raise ValueError("Amount per trade must be at least 5,000 KRW")

        if config.amount_per_trade > 1000000:
            raise ValueError("Amount per trade must not exceed 1,000,000 KRW")

        if config.max_daily_trades <= 0:
            raise ValueError("Max daily trades must be positive")

        if config.min_confidence < 0 or config.min_confidence > 100:
            raise ValueError("Min confidence must be between 0 and 100")

        if config.diversification_limit <= 0 or config.diversification_limit > 1:
            raise ValueError("Diversification limit must be between 0 and 1")


# 글로벌 매니저 인스턴스
_manager: Optional[AutoTradingManager] = None


def get_auto_trading_manager() -> AutoTradingManager:
    """글로벌 자동 매매 매니저 조회"""
    global _manager
    if _manager is None:
        _manager = AutoTradingManager()
    return _manager
