"""Trading Domain Model

주문과 거래에 대한 핵심 도메인 로직
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, List
from uuid import uuid4


class OrderSide(Enum):
    """주문 방향"""
    BUY = "buy"
    SELL = "sell"


class OrderType(Enum):
    """주문 타입"""
    MARKET = "market"
    LIMIT = "limit"


class OrderStatus(Enum):
    """주문 상태"""
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Order:
    """주문 엔티티"""
    id: str = field(default_factory=lambda: str(uuid4()))
    ticker: str = ""
    side: OrderSide = OrderSide.BUY
    order_type: OrderType = OrderType.MARKET
    price: float = 0.0
    quantity: float = 0.0
    amount: float = 0.0
    status: OrderStatus = OrderStatus.PENDING
    strategy_name: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    executed_at: Optional[datetime] = None

    def __post_init__(self):
        """검증"""
        if self.price <= 0:
            raise ValueError("Price must be positive")
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.amount <= 0:
            raise ValueError("Amount must be positive")

    def is_completed(self) -> bool:
        """완료 여부"""
        return self.status == OrderStatus.COMPLETED

    def is_buy(self) -> bool:
        """매수 주문인지 확인"""
        return self.side == OrderSide.BUY

    def is_sell(self) -> bool:
        """매도 주문인지 확인"""
        return self.side == OrderSide.SELL

    def mark_completed(self):
        """완료로 표시"""
        self.status = OrderStatus.COMPLETED
        self.executed_at = datetime.utcnow()

    def mark_failed(self):
        """실패로 표시"""
        self.status = OrderStatus.FAILED

    def mark_cancelled(self):
        """취소로 표시"""
        self.status = OrderStatus.CANCELLED


@dataclass
class Trade:
    """거래 엔티티 (매수+매도)"""
    id: str = field(default_factory=lambda: str(uuid4()))
    ticker: str = ""
    buy_order: Optional[Order] = None
    sell_order: Optional[Order] = None
    strategy_name: Optional[str] = None
    status: str = "open"  # open, closed
    entry_price: float = 0.0
    exit_price: Optional[float] = None
    quantity: float = 0.0
    profit: float = 0.0
    profit_percent: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    closed_at: Optional[datetime] = None

    def open_trade(self, buy_order: Order):
        """포지션 진입"""
        if buy_order.side != OrderSide.BUY:
            raise ValueError("Buy order required to open trade")
        if not buy_order.is_completed():
            raise ValueError("Order must be completed")

        self.buy_order = buy_order
        self.entry_price = buy_order.price
        self.quantity = buy_order.quantity
        self.status = "open"

    def close_trade(self, sell_order: Order) -> dict:
        """포지션 청산"""
        if sell_order.side != OrderSide.SELL:
            raise ValueError("Sell order required to close trade")
        if not sell_order.is_completed():
            raise ValueError("Order must be completed")
        if self.status != "open":
            raise ValueError("Trade must be open")

        self.sell_order = sell_order
        self.exit_price = sell_order.price
        self.status = "closed"
        self.closed_at = datetime.utcnow()

        # 수익 계산
        self._calculate_profit()

        return {
            "profit": self.profit,
            "profit_percent": self.profit_percent,
        }

    def _calculate_profit(self):
        """수익 계산"""
        if not self.entry_price or not self.exit_price:
            return

        gross_profit = (self.exit_price - self.entry_price) * self.quantity
        # 수수료 0.05% (업비트)
        commission = (self.entry_price * self.quantity * 0.0005) + \
                     (self.exit_price * self.quantity * 0.0005)

        self.profit = gross_profit - commission
        self.profit_percent = (self.profit / (self.entry_price * self.quantity)) * 100

    def is_profitable(self) -> bool:
        """수익성 확인"""
        return self.profit > 0

    def get_roi(self) -> float:
        """ROI 계산"""
        if not self.entry_price:
            return 0.0
        return (self.exit_price - self.entry_price) / self.entry_price * 100 if self.exit_price else 0.0


@dataclass
class Position:
    """포지션 (현재 보유 중인 자산)"""
    ticker: str = ""
    quantity: float = 0.0
    avg_buy_price: float = 0.0
    current_price: float = 0.0
    target_take_profit_price: float = 0.0    # 익절 목표가
    target_stop_loss_price: float = 0.0      # 손절 목표가
    entry_time: datetime = field(default_factory=datetime.utcnow)  # 진입 시간
    trades: List[Trade] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def current_value(self) -> float:
        """현재 자산 가치"""
        return self.quantity * self.current_price

    @property
    def unrealized_profit(self) -> float:
        """미실현 손익"""
        return (self.current_price - self.avg_buy_price) * self.quantity

    @property
    def unrealized_profit_percent(self) -> float:
        """미실현 손익률"""
        if self.avg_buy_price == 0:
            return 0.0
        return (self.unrealized_profit / (self.avg_buy_price * self.quantity)) * 100

    def add_quantity(self, quantity: float, price: float):
        """수량 추가 (평단가 계산)"""
        total_cost = (self.avg_buy_price * self.quantity) + (price * quantity)
        total_quantity = self.quantity + quantity

        if total_quantity > 0:
            self.avg_buy_price = total_cost / total_quantity
            self.quantity = total_quantity

    def reduce_quantity(self, quantity: float):
        """수량 감소"""
        if quantity > self.quantity:
            raise ValueError(f"Cannot sell {quantity}, only have {self.quantity}")
        self.quantity -= quantity

    def is_active(self) -> bool:
        """활성 포지션 여부"""
        return self.quantity > 0

    def close_position(self):
        """포지션 청산"""
        self.quantity = 0
        self.avg_buy_price = 0

    def get_profit_percent(self) -> float:
        """현재 수익률 계산 (%)"""
        if self.avg_buy_price == 0:
            return 0.0
        return ((self.current_price - self.avg_buy_price) / self.avg_buy_price) * 100

    def should_take_profit(self, target_profit_percent: float) -> bool:
        """익절 여부 확인

        Args:
            target_profit_percent: 목표 수익률 (%)

        Returns:
            True if current price >= target take profit price
        """
        if self.target_take_profit_price <= 0:
            return False
        return self.current_price >= self.target_take_profit_price

    def should_stop_loss(self, stop_loss_percent: float) -> bool:
        """손절 여부 확인

        Args:
            stop_loss_percent: 손절 비율 (%)

        Returns:
            True if current price <= target stop loss price
        """
        if self.target_stop_loss_price <= 0:
            return False
        return self.current_price <= self.target_stop_loss_price

    def set_profit_targets(self, entry_price: float, take_profit_percent: float, stop_loss_percent: float):
        """익절/손절 목표가 설정

        Args:
            entry_price: 진입가
            take_profit_percent: 익절 목표 수익률 (%)
            stop_loss_percent: 손절 목표 손실률 (%)
        """
        if entry_price <= 0:
            return

        # 익절 목표가 계산: 진입가 * (1 + 수익률/100)
        self.target_take_profit_price = entry_price * (1 + take_profit_percent / 100)

        # 손절 목표가 계산: 진입가 * (1 + 손실률/100)
        # stop_loss_percent는 음수 (예: -1.0)이므로 그대로 계산하면 됨
        self.target_stop_loss_price = entry_price * (1 + stop_loss_percent / 100)
