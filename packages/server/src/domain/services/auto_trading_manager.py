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
    max_daily_trades: int = 10               # 일일 최대 거래 수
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
        session = self.sessions.get(session_id)
        if not session:
            return

        try:
            # frequency를 초 단위로 변환
            frequency_seconds = self._frequency_to_seconds(session.config.frequency)

            while session.status == AutoTradingStatus.RUNNING:
                try:
                    # frequency 간격으로 대기
                    await asyncio.sleep(frequency_seconds)

                    # 거래 실행
                    if session.status == AutoTradingStatus.RUNNING:
                        await self._analyze_and_trade(session)

                except asyncio.CancelledError:
                    break
                except Exception as e:
                    self._emit_event("on_error", {
                        "session_id": session_id,
                        "error": str(e)
                    })
                    await asyncio.sleep(5)  # 에러 후 5초 대기

        except Exception as e:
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
        try:
            # 1단계: 활성 포지션 모니터링 및 매도 실행
            await self._monitor_and_close_positions(session)

            # 2단계: 새로운 매수 기회 탐색
            if session.can_trade():
                best_coin = await self._get_best_coin(session)

                if not best_coin:
                    return

                # 거래 실행
                await self._execute_trade(session, best_coin["ticker"])

        except Exception as e:
            self._emit_event("on_error", {
                "session_id": session.id,
                "error": str(e)
            })

    async def _monitor_and_close_positions(self, session: AutoTradingSession) -> None:
        """활성 포지션 모니터링 및 익절/손절 실행

        Args:
            session: 세션
        """
        if not self.trading_service or not self.upbit_client:
            return

        try:
            # 활성 포지션 조회
            open_positions = self.trading_service.get_open_positions()

            for position in open_positions:
                try:
                    # 현재가 조회
                    current_price = self.upbit_client.get_current_price(position.ticker)

                    if not current_price:
                        continue

                    # 포지션의 현재가 업데이트
                    position.current_price = current_price

                    # 익절/손절 여부 확인
                    sell_reason = self._check_sell_triggers(
                        position,
                        session.config.auto_take_profit,
                        session.config.auto_stop_loss
                    )

                    if sell_reason:
                        # 매도 주문 실행
                        await self._execute_sell_order(
                            session=session,
                            position=position,
                            current_price=current_price,
                            reason=sell_reason
                        )

                except Exception as e:
                    self._emit_event("on_error", {
                        "session_id": session.id,
                        "error": f"Failed to monitor position {position.ticker}: {str(e)}"
                    })

        except Exception as e:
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
            if session.config.strategy_type == "scalping":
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
        """거래 실행

        Args:
            session: 세션
            ticker: 코인 티커
        """
        if not self.trading_service or not self.upbit_client:
            return

        try:
            # 현재가 조회 (Upbit API에서 실시간 조회)
            current_price = self.upbit_client.get_current_price(ticker)

            if not current_price:
                raise Exception(f"Failed to get current price for {ticker}")

            # 매수 주문 실행
            order = await self._execute_buy_order(ticker, current_price, session)

            if order:
                # 거래 기록
                profit = 0  # 매수는 손익 0
                self.record_trade(session.id, ticker, profit)

        except Exception as e:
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
        if not self.upbit_client or not self.trading_service:
            return None

        try:
            from backend.utils.config import get_settings
            settings = get_settings()

            order_uuid = None
            order_obj = None

            # TRADING_MODE에 따라 자동으로 구분 (설정에서 결정)
            if settings.trading_mode != "simulation":
                # 실제 거래 모드 (TRADING_MODE=real)
                # Upbit에 시장가 매수 주문
                order_result = self.upbit_client.buy_market_order(
                    ticker=ticker,
                    price=session.config.amount_per_trade
                )

                if not order_result:
                    raise Exception(f"Upbit buy_market_order failed for {ticker}")

                order_uuid = order_result.get("uuid")

                # TradingService에 거래 기록
                order_obj = self.trading_service.execute_buy_order(
                    ticker=ticker,
                    amount=session.config.amount_per_trade,
                    price=price,
                    strategy_name=f"auto_{session.config.strategy_type}"
                )

            # 포지션에 익절/손절 목표가 설정
            position = self.trading_service.get_position(ticker)
            if position:
                position.set_profit_targets(
                    entry_price=price,
                    take_profit_percent=session.config.auto_take_profit,
                    stop_loss_percent=session.config.auto_stop_loss
                )
                # 포지션 저장
                from src.domain.repositories.trade_repository import PositionRepository
                # Note: PositionRepository는 DI 컨테이너에서 주입되어야 함
                # 현재는 trading_service를 통해 접근

            # 포지션 추가
            if ticker not in session.active_positions:
                session.active_positions.append(ticker)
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
                "mode": "simulation" if settings.trading_mode == "simulation" else "real"
            }

        except Exception as e:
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

        if config.strategy_type not in ["scalping", "swing", "safe"]:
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
