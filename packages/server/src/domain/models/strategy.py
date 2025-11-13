"""Strategy Domain Model

거래 전략에 대한 핵심 도메인 로직
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod
from uuid import uuid4


class SignalType(Enum):
    """거래 신호 타입"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class StrategyStatus(Enum):
    """전략 상태"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


@dataclass
class Signal:
    """거래 신호"""
    type: SignalType
    reason: str
    confidence: float = 1.0
    indicators: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def is_strong(self, threshold: float = 0.7) -> bool:
        """강한 신호인지 확인"""
        return self.confidence >= threshold

    def is_buy(self) -> bool:
        """매수 신호인지 확인"""
        return self.type == SignalType.BUY

    def is_sell(self) -> bool:
        """매도 신호인지 확인"""
        return self.type == SignalType.SELL

    def is_hold(self) -> bool:
        """보류 신호인지 확인"""
        return self.type == SignalType.HOLD


@dataclass
class StrategyParameter:
    """전략 파라미터"""
    name: str
    value: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    description: str = ""

    def is_valid(self) -> bool:
        """유효성 검증"""
        if self.min_value is not None and self.value < self.min_value:
            return False
        if self.max_value is not None and self.value > self.max_value:
            return False
        return True

    def validate_or_raise(self):
        """유효성 검증 (예외 발생)"""
        if not self.is_valid():
            raise ValueError(
                f"Parameter {self.name} value {self.value} is out of range "
                f"[{self.min_value}, {self.max_value}]"
            )


@dataclass
class StrategyConfig:
    """전략 설정"""
    name: str
    ticker: str
    parameters: Dict[str, StrategyParameter] = field(default_factory=dict)
    enabled: bool = True
    description: str = ""
    tags: list[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def update_parameter(self, param_name: str, value: Any):
        """파라미터 업데이트"""
        if param_name not in self.parameters:
            raise ValueError(f"Parameter {param_name} not found")

        param = self.parameters[param_name]
        param.value = value
        param.validate_or_raise()
        self.updated_at = datetime.utcnow()

    def get_parameter_value(self, param_name: str) -> Any:
        """파라미터 값 조회"""
        if param_name not in self.parameters:
            raise ValueError(f"Parameter {param_name} not found")
        return self.parameters[param_name].value

    def enable(self):
        """전략 활성화"""
        self.enabled = True
        self.updated_at = datetime.utcnow()

    def disable(self):
        """전략 비활성화"""
        self.enabled = False
        self.updated_at = datetime.utcnow()


@dataclass
class StrategyExecution:
    """전략 실행 기록"""
    id: str = field(default_factory=lambda: str(uuid4()))
    strategy_name: str = ""
    ticker: str = ""
    signal: Optional[Signal] = None
    executed_at: datetime = field(default_factory=datetime.utcnow)
    status: str = "pending"  # pending, success, failed
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def mark_success(self):
        """성공으로 표시"""
        self.status = "success"

    def mark_failed(self, error: str):
        """실패로 표시"""
        self.status = "failed"
        self.error_message = error

    def is_successful(self) -> bool:
        """성공 여부"""
        return self.status == "success"


@dataclass
class StrategyPerformance:
    """전략 성과"""
    strategy_name: str = ""
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    total_profit: float = 0.0
    total_loss: float = 0.0
    win_rate: float = 0.0
    loss_rate: float = 0.0
    profit_factor: float = 0.0
    max_drawdown: float = 0.0
    sharpe_ratio: float = 0.0
    roi: float = 0.0
    evaluated_at: datetime = field(default_factory=datetime.utcnow)

    def update_from_trades(self, trades: list['Trade']):
        """거래 내역으로부터 성과 업데이트"""
        if not trades:
            return

        self.total_trades = len(trades)
        winning = [t for t in trades if t.is_profitable()]
        losing = [t for t in trades if not t.is_profitable()]

        self.winning_trades = len(winning)
        self.losing_trades = len(losing)

        if self.total_trades > 0:
            self.win_rate = (self.winning_trades / self.total_trades) * 100
            self.loss_rate = (self.losing_trades / self.total_trades) * 100

        self.total_profit = sum(t.profit for t in winning)
        self.total_loss = sum(t.profit for t in losing)

        if self.total_loss != 0:
            self.profit_factor = self.total_profit / abs(self.total_loss)

        self.roi = self.total_profit

        self.evaluated_at = datetime.utcnow()

    def is_profitable(self) -> bool:
        """수익성 여부"""
        return self.total_profit > 0

    def get_summary(self) -> dict:
        """성과 요약"""
        return {
            "total_trades": self.total_trades,
            "win_rate": self.win_rate,
            "total_profit": self.total_profit,
            "roi": self.roi,
            "max_drawdown": self.max_drawdown,
            "sharpe_ratio": self.sharpe_ratio,
        }


class StrategyBase(ABC):
    """전략 추상 기본 클래스"""

    def __init__(self, config: StrategyConfig):
        self.config = config
        self.last_signal: Optional[Signal] = None
        self.last_check_at: Optional[datetime] = None

    @abstractmethod
    def analyze(self, current_price: float, market_data: Dict) -> Signal:
        """시장 데이터 분석 후 신호 생성"""
        pass

    def validate_parameters(self) -> bool:
        """파라미터 유효성 검증"""
        for param in self.config.parameters.values():
            if not param.is_valid():
                return False
        return True

    def get_parameter(self, name: str) -> Any:
        """파라미터 값 조회"""
        return self.config.get_parameter_value(name)

    def update_signal(self, signal: Signal):
        """신호 업데이트"""
        self.last_signal = signal
        self.last_check_at = datetime.utcnow()

    def is_active(self) -> bool:
        """활성 상태 확인"""
        return self.config.enabled
