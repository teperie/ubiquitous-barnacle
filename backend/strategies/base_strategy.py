"""Base strategy class for all trading strategies"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
import pandas as pd
from backend.api.upbit_client import UpbitClient
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class Signal:
    """Trading signal"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


class BaseStrategy(ABC):
    """
    Abstract base class for trading strategies

    To create a custom strategy, inherit from this class and implement:
    - should_buy(): Logic to determine if we should buy
    - should_sell(): Logic to determine if we should sell
    """

    def __init__(
        self,
        name: str,
        ticker: str,
        params: Dict[str, Any] = None,
        upbit_client: UpbitClient = None
    ):
        """
        Initialize strategy

        Args:
            name: Strategy name
            ticker: Market ticker (e.g., KRW-BTC)
            params: Strategy parameters
            upbit_client: Upbit API client
        """
        self.name = name
        self.ticker = ticker
        self.params = params or {}
        self.client = upbit_client
        self.indicators: Dict[str, Any] = {}
        self.last_signal = Signal.HOLD
        self.last_check_time: Optional[datetime] = None

        logger.info(f"Strategy initialized: {self.name} for {self.ticker}")

    @abstractmethod
    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Determine if we should buy

        Args:
            current_price: Current market price
            data: Historical OHLCV data

        Returns:
            Tuple of (should_buy: bool, reason: str)
        """
        pass

    @abstractmethod
    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Determine if we should sell

        Args:
            current_price: Current market price
            data: Historical OHLCV data
            avg_buy_price: Average buy price of held position

        Returns:
            Tuple of (should_sell: bool, reason: str)
        """
        pass

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate technical indicators
        Override this method to calculate custom indicators

        Args:
            data: Historical OHLCV data

        Returns:
            Dictionary of indicator values
        """
        return {}

    def get_data(self, interval: str = "day", count: int = 200) -> Optional[pd.DataFrame]:
        """
        Get historical data for the ticker

        Args:
            interval: Time interval
            count: Number of candles

        Returns:
            DataFrame with OHLCV data
        """
        if not self.client:
            logger.error("Upbit client not provided")
            return None

        try:
            data = self.client.get_ohlcv(self.ticker, interval=interval, count=count)
            return data
        except Exception as e:
            logger.error(f"Error getting data for {self.ticker}: {e}")
            return None

    def check_signal(self) -> Tuple[str, str, Dict[str, Any]]:
        """
        Check for trading signal

        Returns:
            Tuple of (signal: str, reason: str, indicators: dict)
        """
        try:
            # Get current price
            current_price = self.client.get_current_price(self.ticker)
            if current_price is None:
                return Signal.HOLD, "Failed to get current price", {}

            # Get historical data
            data = self.get_data()
            if data is None or data.empty:
                return Signal.HOLD, "No historical data available", {}

            # Calculate indicators
            self.indicators = self.calculate_indicators(data)

            # Check for buy signal
            should_buy, buy_reason = self.should_buy(current_price, data)
            if should_buy:
                self.last_signal = Signal.BUY
                self.last_check_time = datetime.now()
                return Signal.BUY, buy_reason, self.indicators

            # Check for sell signal
            avg_buy_price = None
            if self.client and self.client.is_authenticated():
                avg_buy_price = self.client.get_avg_buy_price(self.ticker)

            should_sell, sell_reason = self.should_sell(current_price, data, avg_buy_price)
            if should_sell:
                self.last_signal = Signal.SELL
                self.last_check_time = datetime.now()
                return Signal.SELL, sell_reason, self.indicators

            # Hold
            self.last_signal = Signal.HOLD
            self.last_check_time = datetime.now()
            return Signal.HOLD, "No action needed", self.indicators

        except Exception as e:
            logger.error(f"Error checking signal for {self.name}: {e}")
            return Signal.HOLD, f"Error: {str(e)}", {}

    def get_info(self) -> Dict[str, Any]:
        """Get strategy information"""
        return {
            "name": self.name,
            "ticker": self.ticker,
            "params": self.params,
            "last_signal": self.last_signal,
            "last_check_time": self.last_check_time.isoformat() if self.last_check_time else None,
            "indicators": self.indicators
        }

    def update_params(self, params: Dict[str, Any]):
        """Update strategy parameters"""
        self.params.update(params)
        logger.info(f"Strategy {self.name} parameters updated: {params}")

    def __str__(self):
        return f"{self.name} ({self.ticker})"

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.name} {self.ticker}>"
