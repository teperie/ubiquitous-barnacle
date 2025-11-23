"""Upbit API client wrapper"""
from typing import List, Dict, Optional, Any
import pyupbit
from datetime import datetime, timedelta
import pandas as pd
import os
import time
import jwt
import uuid
from backend.utils.logger import get_logger
from backend.utils.config import get_config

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
        # Try to get from parameters, then environment variables (.env file)
        self.access_key = access_key or os.getenv("UPBIT_ACCESS_KEY", "")
        self.secret_key = secret_key or os.getenv("UPBIT_SECRET_KEY", "")

        if self.access_key and self.secret_key:
            try:
                self.upbit = pyupbit.Upbit(self.access_key, self.secret_key)
                logger.info("[UpbitClient] Initialized with credentials")
            except Exception as e:
                logger.error(f"[UpbitClient] Failed to initialize: {e}", exc_info=True)
                self.upbit = None
        else:
            self.upbit = None
            logger.error(f"[UpbitClient] Missing credentials - access_key: {bool(self.access_key)}, secret_key: {bool(self.secret_key)}")

    def get_jwt_token(self) -> Optional[str]:
        """
        Generate JWT token for private WebSocket connection

        Returns:
            JWT token string for WebSocket authentication, or None if credentials missing
        """
        if not self.access_key or not self.secret_key:
            logger.error("[UpbitClient] Cannot generate JWT: Missing API credentials")
            return None

        try:
            payload = {
                "access_key": self.access_key,
                "nonce": str(uuid.uuid4()),
            }
            token = jwt.encode(payload, self.secret_key, algorithm="HS256")
            return token
        except Exception as e:
            logger.error(f"[UpbitClient] JWT generation error: {str(e)}")
            return None

    # Market Data Methods

    def get_current_price(self, ticker: str) -> Optional[float]:
        """Get current price for a ticker"""
        try:
            price = pyupbit.get_current_price(ticker)
            if price and price > 0:
                return float(price)
            return None
        except Exception as e:
            # Suppress individual error logs for unsupported coins
            return None

    def get_current_prices(self, tickers: List[str]) -> Dict[str, float]:
        """
        Get current prices for multiple tickers in a single API call

        Args:
            tickers: List of ticker symbols (e.g., ['KRW-BTC', 'KRW-ETH'])

        Returns:
            Dictionary mapping ticker to price (filters out None/0 prices)
        """
        try:
            prices = pyupbit.get_current_price(tickers)
            if isinstance(prices, dict):
                return {k: float(v) for k, v in prices.items() if v is not None and v > 0}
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

    def get_tickers(self, fiat: str = "KRW", use_cache: bool = True) -> List[str]:
        """
        Get all available tickers for a fiat currency (filtered for active trading)

        Uses caching to avoid repeated filtering on subsequent calls.
        Only filters on first call, then returns cached list.

        Args:
            fiat: Fiat currency (default: KRW)
            use_cache: Use cached tickers if available (default: True)

        Returns:
            List of tradeable ticker symbols
        """
        # Use cached tickers if available
        if use_cache and hasattr(self, '_cached_tickers'):
            return self._cached_tickers

        try:
            tickers = pyupbit.get_tickers(fiat=fiat)
            if not tickers:
                return []

            # Batch get all prices and filter only tradeable coins
            prices = self.get_current_prices(tickers)
            valid_tickers = list(prices.keys())

            # Cache the result
            self._cached_tickers = valid_tickers

            if len(valid_tickers) < len(tickers):
                logger.info(f"Loaded {len(valid_tickers)} tradeable coins (filtered {len(tickers) - len(valid_tickers)} inactive)")

            return valid_tickers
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
            logger.error("[UpbitClient] Cannot get balance - client not initialized with credentials")
            return 0.0

        try:
            balance = self.upbit.get_balance(ticker)
            balance_float = float(balance) if balance else 0.0
            logger.info(f"[UpbitClient] Balance for {ticker}: {balance_float:,.2f}")
            return balance_float
        except Exception as e:
            logger.error(f"[UpbitClient] Error getting balance for {ticker}: {e}")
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
            logger.error(f"[BUY] Cannot place order for {ticker}: Upbit client not initialized (missing credentials)")
            return None

        try:
            logger.info(f"[BUY] Placing market buy order: {ticker}, {price:,.0f} KRW")
            result = self.upbit.buy_market_order(ticker, price)

            if result:
                # Extract actual filled amount from response
                trades = result.get("trades", [])
                filled_amount = sum([float(t.get("funds", 0)) for t in trades])
                filled_volume = sum([float(t.get("amount", 0)) for t in trades])

                logger.info(
                    f"[BUY] Order placed successfully: {ticker} | "
                    f"Requested={price:,.0f} KRW | Filled={filled_amount:,.0f} KRW | "
                    f"Volume={filled_volume:.6f} | Trades={len(trades)}"
                )
                return result
            else:
                logger.error(f"[BUY] Order failed for {ticker}: API returned None")
                return None

        except Exception as e:
            error_msg = str(e)
            logger.error(
                f"[BUY] Exception for {ticker}: {error_msg} | Requested: {price:,.0f} KRW",
                exc_info=True
            )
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
            logger.error(f"[SELL] Cannot place order for {ticker}: Upbit client not initialized (missing credentials)")
            return None

        try:
            logger.info(f"[SELL] Placing market sell order: {ticker}, {volume:.6f} units")
            result = self.upbit.sell_market_order(ticker, volume)

            if result:
                # Ensure uuid is always present (some API responses may not include it)
                if not result.get('uuid'):
                    result['uuid'] = f"sell-{ticker}-{int(time.time() * 1000)}"
                    logger.info(f"[SELL] UUID missing from response, assigned placeholder: {result['uuid']}")

                logger.info(f"[SELL] Order placed successfully: {ticker} | UUID: {result.get('uuid')}")
                return result
            else:
                logger.error(f"[SELL] Order failed for {ticker}: API returned None | Volume: {volume:.6f}")
                return None

        except Exception as e:
            logger.error(f"[SELL] Exception for {ticker}: {str(e)} | Volume: {volume:.6f}", exc_info=True)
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
