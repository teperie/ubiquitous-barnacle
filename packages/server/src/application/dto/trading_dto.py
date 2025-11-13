"""Trading Data Transfer Objects

API와 Domain 계층 사이의 데이터 전달 객체
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Any
from enum import Enum


class OrderSideDTO(str, Enum):
    """주문 방향 DTO"""
    BUY = "buy"
    SELL = "sell"


class OrderStatusDTO(str, Enum):
    """주문 상태 DTO"""
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class OrderDTO:
    """주문 DTO"""
    id: str
    ticker: str
    side: OrderSideDTO
    price: float
    quantity: float
    amount: float
    status: OrderStatusDTO
    strategy_name: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    executed_at: Optional[datetime] = None


@dataclass
class TradeDTO:
    """거래 DTO"""
    id: str
    ticker: str
    buy_order: Optional[OrderDTO] = None
    sell_order: Optional[OrderDTO] = None
    strategy_name: Optional[str] = None
    status: str = "open"
    entry_price: float = 0.0
    exit_price: Optional[float] = None
    quantity: float = 0.0
    profit: float = 0.0
    profit_percent: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None


@dataclass
class PositionDTO:
    """포지션 DTO"""
    ticker: str
    quantity: float
    avg_buy_price: float
    current_price: float
    current_value: float = 0.0
    unrealized_profit: float = 0.0
    unrealized_profit_percent: float = 0.0


@dataclass
class CreateBuyOrderDTO:
    """매수 주문 생성 DTO"""
    ticker: str
    amount: float
    strategy_name: Optional[str] = None


@dataclass
class CreateSellOrderDTO:
    """매도 주문 생성 DTO"""
    ticker: str
    quantity: Optional[float] = None
    strategy_name: Optional[str] = None


@dataclass
class PortfolioDTO:
    """포트폴리오 DTO"""
    total_asset: float
    krw_balance: float
    positions: list[PositionDTO] = field(default_factory=list)
    total_unrealized_profit: float = 0.0
    total_unrealized_profit_percent: float = 0.0


@dataclass
class BalanceDTO:
    """잔고 DTO"""
    krw: float
    holdings: dict[str, float] = field(default_factory=dict)
    total_asset: float = 0.0


@dataclass
class PerformanceDTO:
    """성과 DTO"""
    total_return: float
    total_return_percent: float
    win_rate: float
    loss_rate: float
    max_drawdown: float
    sharpe_ratio: float
    num_trades: int
    num_wins: int
    num_losses: int


@dataclass
class CoinMetricsDTO:
    """코인 메트릭 DTO"""
    ticker: str
    current_price: float
    change_rate_24h: float
    change_rate_1h: float
    volatility: str
    trend: str
    rsi: float
    macd: float
    momentum_score: float
    safety_score: float
    opportunity_score: float
    overall_score: float


@dataclass
class CoinRankingDTO:
    """코인 순위 DTO"""
    rank: int
    ticker: str
    metrics: CoinMetricsDTO
    reason: str
    strategy_type: str
    confidence: float


@dataclass
class AutoSelectRequestDTO:
    """자동 선택 요청 DTO"""
    strategy: str  # scalping, swing, safe
    amount: float
    limit: int = 5
    min_confidence: float = 60.0
    execute: bool = False  # 매매까지 실행할지 여부


@dataclass
class AutoSelectResultDTO:
    """자동 선택 결과 DTO"""
    selected_coin: str
    rank: int
    confidence: float
    strategy_type: str
    metrics: CoinMetricsDTO
    reason: str
    order: Optional[OrderDTO] = None


@dataclass
class AutoTradingConfigDTO:
    """자동 매매 설정 DTO"""
    name: str
    strategy_type: str  # scalping, swing, safe
    amount_per_trade: float
    max_daily_trades: int = 10
    max_daily_loss: float = -200000
    frequency: str = "30m"  # 1m, 5m, 15m, 30m, 1h, 4h, 1d
    min_confidence: float = 70.0
    auto_stop_loss: float = -1.0
    auto_take_profit: float = 2.0
    enabled_coins: Optional[list] = None
    disabled_coins: Optional[list] = None
    diversification_limit: float = 0.3


@dataclass
class AutoTradingSessionDTO:
    """자동 매매 세션 DTO"""
    session_id: str
    name: str
    status: str  # idle, running, paused, stopped, error, completed
    config: AutoTradingConfigDTO
    statistics: dict
    total_trades: int = 0
    total_profit: float = 0.0
    total_loss: float = 0.0
    daily_trades: int = 0
    daily_profit: float = 0.0
    daily_loss: float = 0.0
    roi: float = 0.0
    active_positions: list = field(default_factory=list)
    message: str = ""


@dataclass
class StartAutoTradingDTO:
    """자동 매매 시작 DTO"""
    session_id: str
    status: str
    config: AutoTradingConfigDTO
    message: str
