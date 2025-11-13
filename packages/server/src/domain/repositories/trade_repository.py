"""Trade Repository Interface

거래 저장소의 추상화된 인터페이스
외부 의존성 없음 (Domain 계층)
"""

from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from src.domain.models.trading import Order, Trade, Position


class TradeRepository(ABC):
    """거래 저장소 인터페이스"""

    @abstractmethod
    def save_order(self, order: Order) -> Order:
        """주문 저장"""
        pass

    @abstractmethod
    def find_order_by_id(self, order_id: str) -> Optional[Order]:
        """ID로 주문 조회"""
        pass

    @abstractmethod
    def find_orders_by_ticker(self, ticker: str, limit: int = 50) -> List[Order]:
        """코인으로 주문 목록 조회"""
        pass

    @abstractmethod
    def find_orders_by_strategy(self, strategy_name: str, limit: int = 50) -> List[Order]:
        """전략으로 주문 목록 조회"""
        pass

    @abstractmethod
    def find_orders_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 50
    ) -> List[Order]:
        """날짜 범위로 주문 조회"""
        pass

    @abstractmethod
    def save_trade(self, trade: Trade) -> Trade:
        """거래 저장"""
        pass

    @abstractmethod
    def find_trade_by_id(self, trade_id: str) -> Optional[Trade]:
        """ID로 거래 조회"""
        pass

    @abstractmethod
    def find_trades_by_ticker(self, ticker: str, limit: int = 50) -> List[Trade]:
        """코인으로 거래 목록 조회"""
        pass

    @abstractmethod
    def find_trades_by_strategy(self, strategy_name: str, limit: int = 50) -> List[Trade]:
        """전략으로 거래 목록 조회"""
        pass

    @abstractmethod
    def find_trades_by_status(self, status: str, limit: int = 50) -> List[Trade]:
        """상태로 거래 조회"""
        pass

    @abstractmethod
    def find_open_trades(self) -> List[Trade]:
        """미청산 거래 조회"""
        pass

    @abstractmethod
    def find_closed_trades(self, limit: int = 50) -> List[Trade]:
        """청산된 거래 조회"""
        pass

    @abstractmethod
    def count_trades(self, ticker: Optional[str] = None) -> int:
        """거래 수 조회"""
        pass

    @abstractmethod
    def get_all_trades(self, limit: int = 100) -> List[Trade]:
        """모든 거래 조회"""
        pass


class PositionRepository(ABC):
    """포지션 저장소 인터페이스"""

    @abstractmethod
    def save_position(self, position: Position) -> Position:
        """포지션 저장"""
        pass

    @abstractmethod
    def find_position_by_ticker(self, ticker: str) -> Optional[Position]:
        """코인으로 포지션 조회"""
        pass

    @abstractmethod
    def find_all_positions(self) -> List[Position]:
        """모든 포지션 조회"""
        pass

    @abstractmethod
    def find_active_positions(self) -> List[Position]:
        """활성 포지션 조회"""
        pass

    @abstractmethod
    def delete_position(self, ticker: str) -> bool:
        """포지션 삭제"""
        pass

    @abstractmethod
    def update_position_price(self, ticker: str, current_price: float):
        """포지션 현재가 업데이트"""
        pass
