"""Trading execution engine"""
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.api.upbit_client import UpbitClient
from backend.database.models import Trade, OrderSide, OrderType, OrderStatus, TradingMode
from backend.database.repository import TradeRepository, NotificationRepository
from backend.utils.logger import get_logger
from backend.utils.config import get_settings, get_config

logger = get_logger(__name__)


class TradingEngine:
    """Executes trades based on strategy signals"""

    def __init__(self, db_session: Session, upbit_client: UpbitClient = None):
        """
        Initialize trading engine

        Args:
            db_session: Database session
            upbit_client: Upbit API client
        """
        self.db = db_session
        self.client = upbit_client
        self.settings = get_settings()

        # Trading mode
        self.mode = TradingMode(get_config("trading.mode", "simulation"))

        # Risk management settings
        self.max_trade_amount = get_config("trading.max_trade_amount", 50000)
        self.stop_loss_percent = get_config("trading.stop_loss_percent", 5.0)
        self.take_profit_percent = get_config("trading.take_profit_percent", 10.0)
        self.trading_fee = get_config("trading.trading_fee", 0.0005)
        self.min_order_amount = get_config("trading.min_order_amount", 5000)

        logger.info(f"Trading engine initialized in {self.mode} mode")

    def execute_buy(
        self,
        ticker: str,
        amount: float,
        strategy_name: str = None,
        order_type: OrderType = OrderType.MARKET
    ) -> Optional[Trade]:
        """
        Execute buy order

        Args:
            ticker: Market ticker
            amount: Amount in KRW to spend
            strategy_name: Name of strategy that generated signal
            order_type: Market or limit order

        Returns:
            Trade record or None if failed
        """
        try:
            # Validate amount
            if amount < self.min_order_amount:
                logger.warning(f"Order amount {amount} below minimum {self.min_order_amount}")
                return None

            if amount > self.max_trade_amount:
                logger.warning(f"Order amount {amount} exceeds maximum {self.max_trade_amount}")
                amount = self.max_trade_amount

            # Get current price
            current_price = self.client.get_current_price(ticker)
            if not current_price:
                logger.error(f"Failed to get current price for {ticker}")
                return None

            # Calculate volume
            volume = amount / current_price

            # Execute order based on mode
            if self.mode == TradingMode.REAL:
                # Real trading
                if not self.client.is_authenticated():
                    logger.error("Cannot execute real trade: client not authenticated")
                    return None

                result = self.client.buy_market_order(ticker, amount)
                if not result:
                    logger.error(f"Buy order failed for {ticker}")
                    return None

                uuid = result.get('uuid')
                status = OrderStatus.FILLED  # Assume filled for market orders
            else:
                # Simulation mode
                uuid = None
                status = OrderStatus.FILLED
                logger.info(f"[SIMULATION] Buy order: {ticker}, {amount} KRW @ {current_price:,.0f}")

            # Calculate fee
            fee = amount * self.trading_fee

            # Create trade record
            trade_data = {
                "uuid": uuid,
                "ticker": ticker,
                "side": OrderSide.BUY,
                "order_type": order_type,
                "status": status,
                "price": current_price,
                "volume": volume,
                "total_amount": amount,
                "fee": fee,
                "strategy_name": strategy_name,
                "trading_mode": self.mode,
                "executed_at": datetime.utcnow()
            }

            trade = TradeRepository.create(self.db, trade_data)

            # Create notification
            self._create_notification(
                event_type="order_filled",
                title=f"Buy Order Filled: {ticker}",
                message=f"Bought {volume:.8f} {ticker} @ {current_price:,.0f} KRW",
                severity="success",
                ticker=ticker,
                data={"trade_id": trade.id}
            )

            logger.info(f"Buy order executed: {ticker}, {volume:.8f} @ {current_price:,.0f}")
            return trade

        except Exception as e:
            logger.error(f"Error executing buy order: {e}")
            self._create_notification(
                event_type="error",
                title="Buy Order Failed",
                message=f"Failed to execute buy order for {ticker}: {str(e)}",
                severity="error",
                ticker=ticker
            )
            return None

    def execute_sell(
        self,
        ticker: str,
        volume: float = None,
        strategy_name: str = None,
        order_type: OrderType = OrderType.MARKET
    ) -> Optional[Trade]:
        """
        Execute sell order

        Args:
            ticker: Market ticker
            volume: Amount to sell (None = sell all)
            strategy_name: Name of strategy that generated signal
            order_type: Market or limit order

        Returns:
            Trade record or None if failed
        """
        try:
            # Get current holdings
            if volume is None:
                if self.mode == TradingMode.REAL and self.client.is_authenticated():
                    volume = self.client.get_amount(ticker)
                else:
                    # In simulation, calculate from buy trades
                    volume = self._get_simulation_holdings(ticker)

            if volume <= 0:
                logger.warning(f"No holdings to sell for {ticker}")
                return None

            # Get current price
            current_price = self.client.get_current_price(ticker)
            if not current_price:
                logger.error(f"Failed to get current price for {ticker}")
                return None

            # Calculate total amount
            total_amount = volume * current_price

            # Execute order based on mode
            if self.mode == TradingMode.REAL:
                # Real trading
                if not self.client.is_authenticated():
                    logger.error("Cannot execute real trade: client not authenticated")
                    return None

                result = self.client.sell_market_order(ticker, volume)
                if not result:
                    logger.error(f"Sell order failed for {ticker}")
                    return None

                uuid = result.get('uuid')
                status = OrderStatus.FILLED
            else:
                # Simulation mode
                uuid = None
                status = OrderStatus.FILLED
                logger.info(f"[SIMULATION] Sell order: {ticker}, {volume:.8f} @ {current_price:,.0f}")

            # Calculate fee
            fee = total_amount * self.trading_fee

            # Calculate profit/loss
            avg_buy_price = self._get_avg_buy_price(ticker)
            profit_loss = None
            profit_loss_percent = None

            if avg_buy_price and avg_buy_price > 0:
                profit_loss = (current_price - avg_buy_price) * volume - fee
                profit_loss_percent = ((current_price - avg_buy_price) / avg_buy_price) * 100

            # Create trade record
            trade_data = {
                "uuid": uuid,
                "ticker": ticker,
                "side": OrderSide.SELL,
                "order_type": order_type,
                "status": status,
                "price": current_price,
                "volume": volume,
                "total_amount": total_amount,
                "fee": fee,
                "strategy_name": strategy_name,
                "trading_mode": self.mode,
                "profit_loss": profit_loss,
                "profit_loss_percent": profit_loss_percent,
                "executed_at": datetime.utcnow()
            }

            trade = TradeRepository.create(self.db, trade_data)

            # Create notification
            pl_msg = f" (P/L: {profit_loss_percent:+.2f}%)" if profit_loss_percent else ""
            self._create_notification(
                event_type="order_filled",
                title=f"Sell Order Filled: {ticker}",
                message=f"Sold {volume:.8f} {ticker} @ {current_price:,.0f} KRW{pl_msg}",
                severity="success",
                ticker=ticker,
                data={"trade_id": trade.id}
            )

            logger.info(f"Sell order executed: {ticker}, {volume:.8f} @ {current_price:,.0f}{pl_msg}")
            return trade

        except Exception as e:
            logger.error(f"Error executing sell order: {e}")
            self._create_notification(
                event_type="error",
                title="Sell Order Failed",
                message=f"Failed to execute sell order for {ticker}: {str(e)}",
                severity="error",
                ticker=ticker
            )
            return None

    def _get_avg_buy_price(self, ticker: str) -> float:
        """Get average buy price for a ticker"""
        if self.mode == TradingMode.REAL and self.client.is_authenticated():
            return self.client.get_avg_buy_price(ticker)
        else:
            # Calculate from simulation trades
            buy_trades = TradeRepository.get_all(
                self.db,
                ticker=ticker,
                status=OrderStatus.FILLED
            )
            buy_trades = [t for t in buy_trades if t.side == OrderSide.BUY]

            if not buy_trades:
                return 0.0

            total_volume = sum(t.volume for t in buy_trades)
            total_cost = sum(t.total_amount for t in buy_trades)

            return total_cost / total_volume if total_volume > 0 else 0.0

    def _get_simulation_holdings(self, ticker: str) -> float:
        """Get simulated holdings for a ticker"""
        trades = TradeRepository.get_all(
            self.db,
            ticker=ticker,
            status=OrderStatus.FILLED
        )

        volume = 0.0
        for trade in trades:
            if trade.side == OrderSide.BUY:
                volume += trade.volume
            elif trade.side == OrderSide.SELL:
                volume -= trade.volume

        return max(0, volume)

    def _create_notification(
        self,
        event_type: str,
        title: str,
        message: str,
        severity: str = "info",
        ticker: str = None,
        data: Dict = None
    ):
        """Create a notification"""
        try:
            import json
            notification_data = {
                "event_type": event_type,
                "title": title,
                "message": message,
                "severity": severity,
                "ticker": ticker,
                "data": json.dumps(data) if data else None
            }
            NotificationRepository.create(self.db, notification_data)
        except Exception as e:
            logger.error(f"Failed to create notification: {e}")

    def check_stop_loss_take_profit(self, ticker: str) -> Optional[Trade]:
        """
        Check and execute stop-loss or take-profit

        Args:
            ticker: Market ticker

        Returns:
            Trade if order was executed, None otherwise
        """
        try:
            # Get current holdings
            if self.mode == TradingMode.REAL and self.client.is_authenticated():
                volume = self.client.get_amount(ticker)
                avg_buy_price = self.client.get_avg_buy_price(ticker)
            else:
                volume = self._get_simulation_holdings(ticker)
                avg_buy_price = self._get_avg_buy_price(ticker)

            if volume <= 0 or not avg_buy_price:
                return None

            # Get current price
            current_price = self.client.get_current_price(ticker)
            if not current_price:
                return None

            # Calculate profit/loss percentage
            pl_percent = ((current_price - avg_buy_price) / avg_buy_price) * 100

            # Check stop-loss
            if pl_percent <= -self.stop_loss_percent:
                logger.warning(f"Stop-loss triggered for {ticker}: {pl_percent:.2f}%")
                self._create_notification(
                    event_type="stop_loss_triggered",
                    title=f"Stop-Loss Triggered: {ticker}",
                    message=f"Loss of {pl_percent:.2f}% detected. Selling {volume:.8f} {ticker}",
                    severity="warning",
                    ticker=ticker
                )
                return self.execute_sell(ticker, volume, strategy_name="stop_loss")

            # Check take-profit
            if pl_percent >= self.take_profit_percent:
                logger.info(f"Take-profit triggered for {ticker}: {pl_percent:.2f}%")
                self._create_notification(
                    event_type="take_profit_triggered",
                    title=f"Take-Profit Triggered: {ticker}",
                    message=f"Profit of {pl_percent:.2f}% reached. Selling {volume:.8f} {ticker}",
                    severity="success",
                    ticker=ticker
                )
                return self.execute_sell(ticker, volume, strategy_name="take_profit")

            return None

        except Exception as e:
            logger.error(f"Error checking stop-loss/take-profit for {ticker}: {e}")
            return None
