"""
Order Executor - REST API Integration for Market Orders and Limit Orders
"""

import asyncio
import logging
from typing import Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class OrderExecutor:
    """
    Executes orders via Upbit REST API

    Responsibilities:
    - Market buy/sell orders
    - Limit buy/sell orders (for TP/SL)
    - Order status tracking
    - Error handling and retry logic
    """

    def __init__(self, upbit_api_client):
        """
        Initialize order executor

        Args:
            upbit_api_client: Upbit REST API client
        """
        self.api = upbit_api_client
        self.retry_count = 3
        self.retry_delay = 1.0  # seconds

        logger.info("[OrderExecutor] Initialized")

    async def market_buy(
        self,
        ticker: str,
        amount_krw: float,
        retry: int = 0
    ) -> Optional[Dict]:
        """
        Market buy order

        Args:
            ticker: Pair code (e.g., "KRW-BTC")
            amount_krw: Amount in KRW
            retry: Retry attempt number

        Returns:
            Order result dict or None if failed
        """
        try:
            logger.info(f"[OrderExecutor] Market BUY {ticker}: {amount_krw:.0f} KRW (attempt {retry + 1})")

            result = await self._call_api(
                self.api.orders.buy_market,
                market=ticker,
                ord_type='price',
                price=amount_krw
            )

            if result:
                logger.info(f"[OrderExecutor] BUY order placed: {result.get('uuid', 'unknown')}")
                return result
            else:
                logger.warning(f"[OrderExecutor] BUY order failed (empty result)")

        except Exception as e:
            logger.error(f"[OrderExecutor] BUY error: {str(e)}")

        # Retry logic
        if retry < self.retry_count:
            logger.info(f"[OrderExecutor] Retrying BUY in {self.retry_delay}s...")
            await asyncio.sleep(self.retry_delay)
            return await self.market_buy(ticker, amount_krw, retry + 1)

        logger.error(f"[OrderExecutor] BUY order failed after {self.retry_count} retries")
        return None

    async def market_sell(
        self,
        ticker: str,
        volume: float,
        retry: int = 0
    ) -> Optional[Dict]:
        """
        Market sell order

        Args:
            ticker: Pair code (e.g., "KRW-BTC")
            volume: Volume in coins (not KRW)
            retry: Retry attempt number

        Returns:
            Order result dict or None if failed
        """
        try:
            logger.info(f"[OrderExecutor] Market SELL {ticker}: {volume:.8f} coins (attempt {retry + 1})")

            result = await self._call_api(
                self.api.orders.sell_market,
                market=ticker,
                ord_type='market',
                volume=volume
            )

            if result:
                logger.info(f"[OrderExecutor] SELL order placed: {result.get('uuid', 'unknown')}")
                return result
            else:
                logger.warning(f"[OrderExecutor] SELL order failed (empty result)")

        except Exception as e:
            logger.error(f"[OrderExecutor] SELL error: {str(e)}")

        # Retry logic
        if retry < self.retry_count:
            logger.info(f"[OrderExecutor] Retrying SELL in {self.retry_delay}s...")
            await asyncio.sleep(self.retry_delay)
            return await self.market_sell(ticker, volume, retry + 1)

        logger.error(f"[OrderExecutor] SELL order failed after {self.retry_count} retries")
        return None

    async def limit_buy(
        self,
        ticker: str,
        price: float,
        volume: float,
        retry: int = 0
    ) -> Optional[Dict]:
        """
        Limit buy order

        Args:
            ticker: Pair code (e.g., "KRW-BTC")
            price: Limit price
            volume: Volume in coins
            retry: Retry attempt number

        Returns:
            Order result dict or None if failed
        """
        try:
            logger.info(f"[OrderExecutor] Limit BUY {ticker}: {volume:.8f} @ {price:.0f} (attempt {retry + 1})")

            result = await self._call_api(
                self.api.orders.buy_limit,
                market=ticker,
                ord_type='limit',
                price=price,
                volume=volume
            )

            if result:
                logger.info(f"[OrderExecutor] Limit BUY order placed: {result.get('uuid', 'unknown')}")
                return result
            else:
                logger.warning(f"[OrderExecutor] Limit BUY order failed (empty result)")

        except Exception as e:
            logger.error(f"[OrderExecutor] Limit BUY error: {str(e)}")

        # Retry logic
        if retry < self.retry_count:
            logger.info(f"[OrderExecutor] Retrying Limit BUY in {self.retry_delay}s...")
            await asyncio.sleep(self.retry_delay)
            return await self.limit_buy(ticker, price, volume, retry + 1)

        logger.error(f"[OrderExecutor] Limit BUY order failed after {self.retry_count} retries")
        return None

    async def limit_sell(
        self,
        ticker: str,
        price: float,
        volume: float,
        retry: int = 0
    ) -> Optional[Dict]:
        """
        Limit sell order (for take profit)

        Args:
            ticker: Pair code (e.g., "KRW-BTC")
            price: Limit price (take profit level)
            volume: Volume in coins
            retry: Retry attempt number

        Returns:
            Order result dict or None if failed
        """
        try:
            logger.info(f"[OrderExecutor] Limit SELL {ticker}: {volume:.8f} @ {price:.0f} (attempt {retry + 1})")

            result = await self._call_api(
                self.api.orders.sell_limit,
                market=ticker,
                ord_type='limit',
                price=price,
                volume=volume
            )

            if result:
                logger.info(f"[OrderExecutor] Limit SELL order placed: {result.get('uuid', 'unknown')}")
                return result
            else:
                logger.warning(f"[OrderExecutor] Limit SELL order failed (empty result)")

        except Exception as e:
            logger.error(f"[OrderExecutor] Limit SELL error: {str(e)}")

        # Retry logic
        if retry < self.retry_count:
            logger.info(f"[OrderExecutor] Retrying Limit SELL in {self.retry_delay}s...")
            await asyncio.sleep(self.retry_delay)
            return await self.limit_sell(ticker, price, volume, retry + 1)

        logger.error(f"[OrderExecutor] Limit SELL order failed after {self.retry_count} retries")
        return None

    async def cancel_order(self, order_uuid: str) -> bool:
        """
        Cancel pending order

        Args:
            order_uuid: Order UUID from Upbit

        Returns:
            True if successful
        """
        try:
            logger.info(f"[OrderExecutor] Cancelling order: {order_uuid}")

            result = await self._call_api(
                self.api.orders.cancel_order,
                uuid=order_uuid
            )

            if result:
                logger.info(f"[OrderExecutor] Order cancelled: {order_uuid}")
                return True
            else:
                logger.warning(f"[OrderExecutor] Cancel order failed (empty result)")
                return False

        except Exception as e:
            logger.error(f"[OrderExecutor] Cancel error: {str(e)}")
            return False

    async def get_order_status(self, order_uuid: str) -> Optional[Dict]:
        """
        Get order status from Upbit

        Args:
            order_uuid: Order UUID

        Returns:
            Order status dict or None
        """
        try:
            result = await self._call_api(
                self.api.orders.order_info,
                uuid=order_uuid
            )
            return result

        except Exception as e:
            logger.error(f"[OrderExecutor] Get order status error: {str(e)}")
            return None

    async def _call_api(self, api_method, **kwargs):
        """
        Call Upbit API method (handles both sync and async)

        Args:
            api_method: API method to call
            **kwargs: Arguments to pass to method

        Returns:
            API response
        """
        try:
            # Check if method is async
            import inspect
            if inspect.iscoroutinefunction(api_method):
                return await api_method(**kwargs)
            else:
                # Run sync method in thread pool
                loop = asyncio.get_event_loop()
                return await loop.run_in_executor(None, lambda: api_method(**kwargs))

        except Exception as e:
            logger.error(f"[OrderExecutor] API call error: {str(e)}")
            return None


# Global instance
_executor: Optional[OrderExecutor] = None


def get_order_executor(api_client) -> OrderExecutor:
    """Get or create global order executor instance"""
    global _executor
    if _executor is None:
        _executor = OrderExecutor(api_client)
    return _executor
