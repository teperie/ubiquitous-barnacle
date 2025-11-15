"""Start Auto Trading Use Case

자동 매매를 한 번의 호출로 시작하는 유스케이스
"""

from typing import Optional
from src.application.dto.trading_dto import AutoSelectRequestDTO
from src.domain.services.auto_trading_manager import (
    AutoTradingManager,
    AutoTradingConfig,
    AutoTradingSession,
    TradingFrequency
)


class StartAutoTradingRequest:
    """자동 매매 시작 요청"""

    def __init__(
        self,
        name: str,
        strategy_type: str = "scalping",
        amount_per_trade: float = 50000,
        max_daily_trades: int = 10,
        max_daily_loss: float = -200000,
        frequency: str = "30m",
        min_confidence: float = 70.0,
        auto_stop_loss: float = -1.0,
        auto_take_profit: float = 2.0,
        enabled_coins: Optional[list] = None,
        disabled_coins: Optional[list] = None,
        diversification_limit: float = 0.3
    ):
        self.name = name
        self.strategy_type = strategy_type
        self.amount_per_trade = amount_per_trade
        self.max_daily_trades = max_daily_trades
        self.max_daily_loss = max_daily_loss
        self.frequency = frequency
        self.min_confidence = min_confidence
        self.auto_stop_loss = auto_stop_loss
        self.auto_take_profit = auto_take_profit
        self.enabled_coins = enabled_coins
        self.disabled_coins = disabled_coins
        self.diversification_limit = diversification_limit


class StartAutoTradingResult:
    """자동 매매 시작 결과"""

    def __init__(self, session: AutoTradingSession, message: str = ""):
        self.session_id = session.id
        self.status = session.status.value
        self.config = {
            "name": session.config.name,
            "strategy_type": session.config.strategy_type,
            "amount_per_trade": session.config.amount_per_trade,
            "frequency": session.config.frequency.value,
            "min_confidence": session.config.min_confidence,
            "max_daily_trades": session.config.max_daily_trades,
            "max_daily_loss": session.config.max_daily_loss,
        }
        self.message = message

    def to_dict(self):
        return {
            "session_id": self.session_id,
            "status": self.status,
            "config": self.config,
            "message": self.message
        }


class StartAutoTradingUseCase:
    """자동 매매 시작 유스케이스"""

    def __init__(self, manager: AutoTradingManager):
        """
        Args:
            manager: 자동 매매 매니저
        """
        self.manager = manager

    def execute(self, request: StartAutoTradingRequest) -> StartAutoTradingResult:
        """자동 매매 시작 실행

        Args:
            request: 요청

        Returns:
            StartAutoTradingResult: 결과

        Raises:
            ValueError: 유효하지 않은 요청
        """
        # 1. 입력 검증
        self._validate_request(request)

        # 2. 설정 생성
        frequency_enum = self._parse_frequency(request.frequency)
        config = AutoTradingConfig(
            name=request.name,
            strategy_type=request.strategy_type,
            amount_per_trade=request.amount_per_trade,
            max_daily_trades=request.max_daily_trades,
            max_daily_loss=request.max_daily_loss,
            frequency=frequency_enum,
            min_confidence=request.min_confidence,
            enabled_coins=request.enabled_coins,
            disabled_coins=request.disabled_coins,
            auto_stop_loss=request.auto_stop_loss,
            auto_take_profit=request.auto_take_profit,
            diversification_limit=request.diversification_limit
        )

        # 3. 세션 생성
        session = self.manager.create_session(config)

        # 4. 세션 시작
        started_session = self.manager.start_session(session.id)

        # 5. 결과 반환
        result = StartAutoTradingResult(
            session=started_session,
            message=f"자동 매매 '{request.name}' 시작됨 "
                   f"(전략: {request.strategy_type}, "
                   f"빈도: {request.frequency}, "
                   f"거래당: {request.amount_per_trade:,}원)"
        )

        return result

    @staticmethod
    def _validate_request(request: StartAutoTradingRequest):
        """요청 검증"""
        if not request.name or request.name.strip() == "":
            raise ValueError("Session name is required")

        if request.strategy_type not in ["scalping", "swing", "safe", "ultra_fast_scalping"]:
            raise ValueError(
                "Invalid strategy type. Must be one of: scalping, swing, safe, ultra_fast_scalping"
            )

        if request.amount_per_trade <= 0:
            raise ValueError("Amount per trade must be positive")

        if request.amount_per_trade < 5000:
            raise ValueError("Amount per trade must be at least 5,000 KRW")

        if request.amount_per_trade > 1000000:
            raise ValueError("Amount per trade must not exceed 1,000,000 KRW")

        if request.max_daily_trades <= 0:
            raise ValueError("Max daily trades must be positive")

        if request.min_confidence < 0 or request.min_confidence > 100:
            raise ValueError("Min confidence must be between 0 and 100")

        if request.frequency not in ["1m", "5m", "15m", "30m", "1h", "4h", "1d"]:
            raise ValueError(
                "Invalid frequency. Must be one of: 1m, 5m, 15m, 30m, 1h, 4h, 1d"
            )

    @staticmethod
    def _parse_frequency(freq_str: str) -> TradingFrequency:
        """빈도 문자열 파싱"""
        freq_map = {
            "1m": TradingFrequency.EVERY_1MIN,
            "5m": TradingFrequency.EVERY_5MIN,
            "15m": TradingFrequency.EVERY_15MIN,
            "30m": TradingFrequency.EVERY_30MIN,
            "1h": TradingFrequency.EVERY_1HOUR,
            "4h": TradingFrequency.EVERY_4HOUR,
            "1d": TradingFrequency.EVERY_1DAY,
        }
        return freq_map.get(freq_str, TradingFrequency.EVERY_30MIN)


class StopAutoTradingUseCase:
    """자동 매매 중지 유스케이스"""

    def __init__(self, manager: AutoTradingManager):
        self.manager = manager

    def execute(self, session_id: str) -> dict:
        """자동 매매 중지

        Args:
            session_id: 세션 ID

        Returns:
            결과 딕셔너리
        """
        session = self.manager.stop_session(session_id)

        return {
            "session_id": session.id,
            "status": session.status.value,
            "total_trades": session.total_trades,
            "total_profit": session.total_profit,
            "total_loss": session.total_loss,
            "roi": session.get_roi(),
            "message": "자동 매매 중지됨"
        }


class PauseAutoTradingUseCase:
    """자동 매매 일시중지 유스케이스"""

    def __init__(self, manager: AutoTradingManager):
        self.manager = manager

    def execute(self, session_id: str) -> dict:
        """자동 매매 일시중지

        Args:
            session_id: 세션 ID

        Returns:
            결과 딕셔너리
        """
        session = self.manager.pause_session(session_id)

        return {
            "session_id": session.id,
            "status": session.status.value,
            "message": "자동 매매 일시중지됨"
        }


class ResumeAutoTradingUseCase:
    """자동 매매 재개 유스케이스"""

    def __init__(self, manager: AutoTradingManager):
        self.manager = manager

    def execute(self, session_id: str) -> dict:
        """자동 매매 재개

        Args:
            session_id: 세션 ID

        Returns:
            결과 딕셔너리
        """
        session = self.manager.resume_session(session_id)

        return {
            "session_id": session.id,
            "status": session.status.value,
            "message": "자동 매매 재개됨"
        }


class GetAutoTradingStatusUseCase:
    """자동 매매 상태 조회 유스케이스"""

    def __init__(self, manager: AutoTradingManager):
        self.manager = manager

    def execute(self, session_id: str) -> dict:
        """자동 매매 상태 조회

        Args:
            session_id: 세션 ID

        Returns:
            상태 정보
        """
        session = self.manager.get_session(session_id)

        if not session:
            raise ValueError(f"Session {session_id} not found")

        return {
            "session_id": session.id,
            "name": session.config.name,
            "status": session.status.value,
            "statistics": session.get_statistics(),
            "config": {
                "strategy_type": session.config.strategy_type,
                "amount_per_trade": session.config.amount_per_trade,
                "frequency": session.config.frequency.value,
                "min_confidence": session.config.min_confidence,
                "max_daily_trades": session.config.max_daily_trades,
                "max_daily_loss": session.config.max_daily_loss,
            }
        }
