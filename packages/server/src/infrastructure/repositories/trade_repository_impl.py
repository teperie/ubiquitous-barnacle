"""Trade Repository Implementation

거래 저장소의 구체적 구현
SQLAlchemy ORM을 사용한 데이터 접근 계층
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from src.domain.models.trading import Order, Trade, Position
from src.domain.repositories.trade_repository import TradeRepository, PositionRepository


class TradeRepositoryImpl(TradeRepository):
    """거래 저장소 구현"""

    def __init__(self, db_session: Session):
        """
        Args:
            db_session: SQLAlchemy 데이터베이스 세션
        """
        self.db = db_session
        self._orders: dict[str, Order] = {}  # 메모리 캐시
        self._trades: dict[str, Trade] = {}  # 메모리 캐시

    def save_order(self, order: Order) -> Order:
        """주문 저장"""
        self._orders[order.id] = order
        return order

    def find_order_by_id(self, order_id: str) -> Optional[Order]:
        """ID로 주문 조회"""
        return self._orders.get(order_id)

    def find_orders_by_ticker(self, ticker: str, limit: int = 50) -> List[Order]:
        """코인으로 주문 목록 조회"""
        return [o for o in self._orders.values() if o.ticker == ticker][:limit]

    def find_orders_by_strategy(self, strategy_name: str, limit: int = 50) -> List[Order]:
        """전략으로 주문 목록 조회"""
        return [o for o in self._orders.values() if o.strategy_name == strategy_name][:limit]

    def find_orders_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 50
    ) -> List[Order]:
        """날짜 범위로 주문 조회"""
        return [
            o for o in self._orders.values()
            if start_date <= o.created_at <= end_date
        ][:limit]

    def save_trade(self, trade: Trade) -> Trade:
        """거래 저장"""
        self._trades[trade.id] = trade
        return trade

    def find_trade_by_id(self, trade_id: str) -> Optional[Trade]:
        """ID로 거래 조회"""
        return self._trades.get(trade_id)

    def find_trades_by_ticker(self, ticker: str, limit: int = 50) -> List[Trade]:
        """코인으로 거래 목록 조회"""
        return [t for t in self._trades.values() if t.ticker == ticker][:limit]

    def find_trades_by_strategy(self, strategy_name: str, limit: int = 50) -> List[Trade]:
        """전략으로 거래 목록 조회"""
        return [t for t in self._trades.values() if t.strategy_name == strategy_name][:limit]

    def find_trades_by_status(self, status: str, limit: int = 50) -> List[Trade]:
        """상태로 거래 조회"""
        return [t for t in self._trades.values() if t.status == status][:limit]

    def find_open_trades(self) -> List[Trade]:
        """미청산 거래 조회"""
        return [t for t in self._trades.values() if t.quantity > 0]

    def find_closed_trades(self, limit: int = 50) -> List[Trade]:
        """청산된 거래 조회"""
        return [t for t in self._trades.values() if t.quantity == 0][:limit]

    def count_trades(self, ticker: Optional[str] = None) -> int:
        """거래 수 조회"""
        if ticker:
            return len([t for t in self._trades.values() if t.ticker == ticker])
        return len(self._trades)

    def get_all_trades(self, limit: int = 100) -> List[Trade]:
        """모든 거래 조회"""
        return list(self._trades.values())[:limit]


class PositionRepositoryImpl(PositionRepository):
    """포지션 저장소 구현"""

    def __init__(self, db_session: Session = None):
        """
        Args:
            db_session: SQLAlchemy 데이터베이스 세션 (선택)
        """
        self.db = db_session
        self._positions: dict[str, Position] = {}  # 메모리 캐시

    def save_position(self, position: Position) -> Position:
        """포지션 저장"""
        self._positions[position.ticker] = position
        return position

    def find_position_by_ticker(self, ticker: str) -> Optional[Position]:
        """코인으로 포지션 조회"""
        return self._positions.get(ticker)

    def find_all_positions(self) -> List[Position]:
        """모든 포지션 조회"""
        return list(self._positions.values())

    def find_active_positions(self) -> List[Position]:
        """활성 포지션 조회 (quantity > 0)"""
        return [p for p in self._positions.values() if p.quantity > 0]

    def delete_position(self, ticker: str) -> bool:
        """포지션 삭제"""
        if ticker in self._positions:
            del self._positions[ticker]
            return True
        return False

    def update_position_price(self, ticker: str, current_price: float):
        """포지션 현재가 업데이트"""
        if ticker in self._positions:
            self._positions[ticker].current_price = current_price
