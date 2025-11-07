"""Upbit API client wrapper"""
from typing import List, Dict, Optional, Any
import pyupbit
from datetime import datetime, timedelta
import pandas as pd
from backend.utils.logger import get_logger
from backend.utils.config import get_settings

logger = get_logger(__name__)


class UpbitClient:
    """Wrapper for Upbit API with enhanced error handling and utilities"""

    def __init__(self, access_key: str = None, secret_key: str = None):
        """
        Initialize Upbit client

        Args:
            access_key: Upbit API access key
            secret_key: Upbit API secret key
        """
        settings = get_settings()
        self.access_key = access_key or settings.upbit_access_key
        self.secret_key = secret_key or settings.upbit_secret_key

        if self.access_key and self.secret_key:
            self.upbit = pyupbit.Upbit(self.access_key, self.secret_key)
            logger.info("Upbit client initialized with credentials")
        else:
            self.upbit = None
            logger.warning("Upbit client initialized without credentials (read-only mode)")

    # Market Data Methods

    def get_current_price(self, ticker: str) -> Optional[float]:
        """Get current price for a ticker"""
        try:
            price = pyupbit.get_current_price(ticker)
            return float(price) if price else None
        except Exception as e:
            logger.error(f"Error getting current price for {ticker}: {e}")
            return None

    def get_current_prices(self, tickers: List[str]) -> Dict[str, float]:
        """Get current prices for multiple tickers"""
        try:
            prices = pyupbit.get_current_price(tickers)
            if isinstance(prices, dict):
                return {k: float(v) for k, v in prices.items() if v is not None}
            return {}
        except Exception as e:
            logger.error(f"Error getting current prices: {e}")
            return {}

    def get_ohlcv(
        self,
        ticker: str,
        interval: str = "day",
        count: int = 200,
        to: str = None
    ) -> Optional[pd.DataFrame]:
        """
        Get OHLCV data

        Args:
            ticker: Market ticker (e.g., KRW-BTC)
            interval: Interval (minute1, minute3, minute5, minute10, minute15, minute30, minute60, minute240, day, week, month)
            count: Number of candles to retrieve
            to: End datetime in format 'YYYY-MM-DD HH:MM:SS'

        Returns:
            DataFrame with columns: open, high, low, close, volume
        """
        try:
            df = pyupbit.get_ohlcv(ticker, interval=interval, count=count, to=to)
            return df
        except Exception as e:
            logger.error(f"Error getting OHLCV for {ticker}: {e}")
            return None

    def get_orderbook(self, ticker: str) -> Optional[Dict[str, Any]]:
        """Get orderbook for a ticker"""
        try:
            orderbook = pyupbit.get_orderbook(ticker)
            return orderbook[0] if orderbook else None
        except Exception as e:
            logger.error(f"Error getting orderbook for {ticker}: {e}")
            return None

    def get_tickers(self, fiat: str = "KRW") -> List[str]:
        """Get all available tickers for a fiat currency"""
        try:
            tickers = pyupbit.get_tickers(fiat=fiat)
            return tickers or []
        except Exception as e:
            logger.error(f"Error getting tickers: {e}")
            return []

    # Account Methods

    def get_balances(self) -> List[Dict[str, Any]]:
        """Get account balances"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return []

        try:
            balances = self.upbit.get_balances()
            return balances or []
        except Exception as e:
            logger.error(f"Error getting balances: {e}")
            return []

    def get_balance(self, ticker: str = "KRW") -> float:
        """Get balance for a specific currency"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return 0.0

        try:
            balance = self.upbit.get_balance(ticker)
            return float(balance) if balance else 0.0
        except Exception as e:
            logger.error(f"Error getting balance for {ticker}: {e}")
            return 0.0

    def get_amount(self, ticker: str) -> float:
        """Get amount of cryptocurrency held"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return 0.0

        try:
            amount = self.upbit.get_amount(ticker)
            return float(amount) if amount else 0.0
        except Exception as e:
            logger.error(f"Error getting amount for {ticker}: {e}")
            return 0.0

    def get_avg_buy_price(self, ticker: str) -> float:
        """Get average buy price for a cryptocurrency"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return 0.0

        try:
            avg_price = self.upbit.get_avg_buy_price(ticker)
            return float(avg_price) if avg_price else 0.0
        except Exception as e:
            logger.error(f"Error getting average buy price for {ticker}: {e}")
            return 0.0

    # Trading Methods

    def buy_market_order(self, ticker: str, price: float) -> Optional[Dict[str, Any]]:
        """
        Place a market buy order

        Args:
            ticker: Market ticker (e.g., KRW-BTC)
            price: Amount in KRW to spend

        Returns:
            Order response or None
        """
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.buy_market_order(ticker, price)
            logger.info(f"Market buy order placed: {ticker}, {price} KRW")
            return result
        except Exception as e:
            logger.error(f"Error placing market buy order for {ticker}: {e}")
            return None

    def sell_market_order(self, ticker: str, volume: float) -> Optional[Dict[str, Any]]:
        """
        Place a market sell order

        Args:
            ticker: Market ticker (e.g., KRW-BTC)
            volume: Amount of cryptocurrency to sell

        Returns:
            Order response or None
        """
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.sell_market_order(ticker, volume)
            logger.info(f"Market sell order placed: {ticker}, {volume} volume")
            return result
        except Exception as e:
            logger.error(f"Error placing market sell order for {ticker}: {e}")
            return None

    def buy_limit_order(self, ticker: str, price: float, volume: float) -> Optional[Dict[str, Any]]:
        """
        Place a limit buy order

        Args:
            ticker: Market ticker (e.g., KRW-BTC)
            price: Price per unit in KRW
            volume: Amount of cryptocurrency to buy

        Returns:
            Order response or None
        """
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.buy_limit_order(ticker, price, volume)
            logger.info(f"Limit buy order placed: {ticker}, price={price}, volume={volume}")
            return result
        except Exception as e:
            logger.error(f"Error placing limit buy order for {ticker}: {e}")
            return None

    def sell_limit_order(self, ticker: str, price: float, volume: float) -> Optional[Dict[str, Any]]:
        """
        Place a limit sell order

        Args:
            ticker: Market ticker (e.g., KRW-BTC)
            price: Price per unit in KRW
            volume: Amount of cryptocurrency to sell

        Returns:
            Order response or None
        """
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.sell_limit_order(ticker, price, volume)
            logger.info(f"Limit sell order placed: {ticker}, price={price}, volume={volume}")
            return result
        except Exception as e:
            logger.error(f"Error placing limit sell order for {ticker}: {e}")
            return None

    def cancel_order(self, uuid: str) -> Optional[Dict[str, Any]]:
        """Cancel an order by UUID"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.cancel_order(uuid)
            logger.info(f"Order cancelled: {uuid}")
            return result
        except Exception as e:
            logger.error(f"Error cancelling order {uuid}: {e}")
            return None

    def get_order(self, uuid: str) -> Optional[Dict[str, Any]]:
        """Get order information by UUID"""
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return None

        try:
            result = self.upbit.get_order(uuid)
            return result
        except Exception as e:
            logger.error(f"Error getting order {uuid}: {e}")
            return None

    def get_orders(
        self,
        ticker: str = None,
        state: str = "wait",
        page: int = 1,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get list of orders

        Args:
            ticker: Filter by market ticker
            state: Order state (wait, done, cancel)
            page: Page number
            limit: Items per page

        Returns:
            List of orders
        """
        if not self.upbit:
            logger.error("Upbit client not initialized with credentials")
            return []

        try:
            orders = self.upbit.get_order(ticker, state, page, limit)
            return orders or []
        except Exception as e:
            logger.error(f"Error getting orders: {e}")
            return []

    # Utility Methods

    def is_authenticated(self) -> bool:
        """Check if client is authenticated"""
        return self.upbit is not None

    def get_market_info(self, ticker: str) -> Dict[str, Any]:
        """Get comprehensive market information"""
        try:
            current_price = self.get_current_price(ticker)
            orderbook = self.get_orderbook(ticker)
            ohlcv = self.get_ohlcv(ticker, interval="day", count=1)

            info = {
                "ticker": ticker,
                "current_price": current_price,
                "orderbook": orderbook,
                "timestamp": datetime.now().isoformat()
            }

            if ohlcv is not None and not ohlcv.empty:
                latest = ohlcv.iloc[-1]
                info.update({
                    "open": float(latest['open']),
                    "high": float(latest['high']),
                    "low": float(latest['low']),
                    "close": float(latest['close']),
                    "volume": float(latest['volume'])
                })

            return info
        except Exception as e:
            logger.error(f"Error getting market info for {ticker}: {e}")
            return {"ticker": ticker, "error": str(e)}


# Singleton instance
_upbit_client_instance: Optional[UpbitClient] = None


def get_upbit_client() -> UpbitClient:
    """Get or create singleton Upbit client instance"""
    global _upbit_client_instance
    if _upbit_client_instance is None:
        _upbit_client_instance = UpbitClient()
    return _upbit_client_instance
