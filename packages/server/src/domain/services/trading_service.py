"""Trading Domain Service

거래 도메인의 핵심 비즈니스 로직
"""

from typing import Optional, Dict, Any
from src.domain.models.trading import Order, Trade, Position, OrderSide, OrderStatus
from src.domain.repositories.trade_repository import TradeRepository, PositionRepository


class TradingService:
    """거래 서비스 (도메인 로직)"""

    def __init__(
        self,
        trade_repo: TradeRepository,
        position_repo: PositionRepository
    ):
        self.trade_repo = trade_repo
        self.position_repo = position_repo

    def execute_buy_order(
        self,
        ticker: str,
        amount: float,
        price: float,
        strategy_name: Optional[str] = None
    ) -> Order:
        """매수 주문 실행"""
        # 주문 생성
        quantity = amount / price
        order = Order(
            ticker=ticker,
            side=OrderSide.BUY,
            price=price,
            quantity=quantity,
            amount=amount,
            strategy_name=strategy_name
        )

        # 주문 저장
        order = self.trade_repo.save_order(order)

        # 포지션 업데이트
        self._update_position_on_buy(order)

        return order

    def execute_sell_order(
        self,
        ticker: str,
        price: float,
        strategy_name: Optional[str] = None,
        quantity: Optional[float] = None
    ) -> Order:
        """매도 주문 실행"""
        # 현재 포지션 확인
        position = self.position_repo.find_position_by_ticker(ticker)
        if not position or position.quantity == 0:
            raise ValueError(f"No position to sell for {ticker}")

        # 판매 수량 결정
        sell_quantity = quantity or position.quantity
        if sell_quantity > position.quantity:
            raise ValueError(
                f"Cannot sell {sell_quantity}, only have {position.quantity}"
            )

        # 판매 금액 계산
        sell_amount = sell_quantity * price

        # 주문 생성
        order = Order(
            ticker=ticker,
            side=OrderSide.SELL,
            price=price,
            quantity=sell_quantity,
            amount=sell_amount,
            strategy_name=strategy_name
        )

        # 주문 저장
        order = self.trade_repo.save_order(order)

        # 포지션 업데이트
        self._update_position_on_sell(order)

        return order

    def open_trade(
        self,
        ticker: str,
        buy_price: float,
        amount: float,
        strategy_name: Optional[str] = None
    ) -> Trade:
        """신규 거래 진입 (매수)"""
        # 매수 주문 실행
        buy_order = self.execute_buy_order(
            ticker=ticker,
            amount=amount,
            price=buy_price,
            strategy_name=strategy_name
        )

        # 거래 생성
        trade = Trade(
            ticker=ticker,
            strategy_name=strategy_name
        )
        trade.open_trade(buy_order)

        # 거래 저장
        trade = self.trade_repo.save_trade(trade)

        return trade

    def close_trade(
        self,
        trade_id: str,
        sell_price: float
    ) -> Dict[str, Any]:
        """거래 청산 (매도)"""
        # 거래 조회
        trade = self.trade_repo.find_trade_by_id(trade_id)
        if not trade:
            raise ValueError(f"Trade {trade_id} not found")

        if trade.status != "open":
            raise ValueError(f"Trade {trade_id} is already closed")

        # 매도 주문 실행
        sell_order = self.execute_sell_order(
            ticker=trade.ticker,
            price=sell_price,
            strategy_name=trade.strategy_name,
            quantity=trade.quantity
        )

        # 거래 청산
        result = trade.close_trade(sell_order)

        # 거래 저장
        self.trade_repo.save_trade(trade)

        return result

    def _update_position_on_buy(self, order: Order):
        """매수 주문에 따른 포지션 업데이트"""
        position = self.position_repo.find_position_by_ticker(order.ticker)

        if position is None:
            # 새로운 포지션 생성
            position = Position(
                ticker=order.ticker,
                quantity=order.quantity,
                avg_buy_price=order.price,
                current_price=order.price
            )
        else:
            # 기존 포지션 수량 추가
            position.add_quantity(order.quantity, order.price)

        self.position_repo.save_position(position)

    def _update_position_on_sell(self, order: Order):
        """매도 주문에 따른 포지션 업데이트"""
        position = self.position_repo.find_position_by_ticker(order.ticker)

        if position is None:
            raise ValueError(f"No position found for {order.ticker}")

        # 포지션 수량 감소
        position.reduce_quantity(order.quantity)
        position.current_price = order.price

        if position.quantity == 0:
            # 포지션 완전 청산
            self.position_repo.delete_position(order.ticker)
        else:
            self.position_repo.save_position(position)

    def get_current_positions(self) -> list[Position]:
        """현재 포지션 목록"""
        return self.position_repo.find_all_positions()

    def get_position(self, ticker: str) -> Optional[Position]:
        """특정 코인 포지션"""
        return self.position_repo.find_position_by_ticker(ticker)

    def calculate_total_asset_value(self, krw_balance: float) -> float:
        """총 자산 가치 계산"""
        positions = self.get_current_positions()
        crypto_value = sum(p.current_value for p in positions)
        return krw_balance + crypto_value

    def get_portfolio_value(self) -> Dict[str, Any]:
        """포트폴리오 가치"""
        positions = self.get_current_positions()

        return {
            "positions": positions,
            "total_quantity": sum(p.quantity for p in positions),
            "total_value": sum(p.current_value for p in positions),
            "total_unrealized_profit": sum(p.unrealized_profit for p in positions),
            "total_unrealized_profit_percent": self._calculate_avg_profit_percent(positions)
        }

    def get_open_positions(self) -> list[Position]:
        """활성 포지션 조회 (매도 대상)"""
        return self.position_repo.find_active_positions()

    def get_position_profit_info(self, ticker: str, current_price: float) -> Optional[Dict[str, Any]]:
        """포지션의 수익 정보 조회

        Args:
            ticker: 코인 티커
            current_price: 현재가

        Returns:
            수익 정보 dict 또는 None
        """
        position = self.position_repo.find_position_by_ticker(ticker)
        if not position or position.quantity == 0:
            return None

        profit_percent = position.get_profit_percent()
        profit_amount = (current_price - position.avg_buy_price) * position.quantity

        return {
            "ticker": ticker,
            "quantity": position.quantity,
            "avg_buy_price": position.avg_buy_price,
            "current_price": current_price,
            "profit_amount": profit_amount,
            "profit_percent": profit_percent,
            "current_value": current_price * position.quantity
        }

    @staticmethod
    def _calculate_avg_profit_percent(positions: list[Position]) -> float:
        """평균 수익률 계산"""
        if not positions:
            return 0.0

        total_cost = sum(p.avg_buy_price * p.quantity for p in positions)
        total_current = sum(p.current_value for p in positions)

        if total_cost == 0:
            return 0.0

        return ((total_current - total_cost) / total_cost) * 100
