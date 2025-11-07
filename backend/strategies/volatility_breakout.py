"""Volatility Breakout Strategy (Larry Williams)"""
from typing import Tuple, Dict, Any
import pandas as pd
from backend.strategies.base_strategy import BaseStrategy


class VolatilityBreakoutStrategy(BaseStrategy):
    """
    Volatility Breakout Strategy

    Buy when: Current price > (Today's Open + k * Yesterday's Range)
    Sell at: Next day's open or market close

    Default parameters:
    - k: 0.5 (volatility multiplier)
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "k": 0.5  # Volatility multiplier
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Volatility Breakout",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate volatility breakout indicators"""
        if len(data) < 2:
            return {}

        # Get yesterday's and today's data
        yesterday = data.iloc[-2]
        today = data.iloc[-1]

        # Calculate range (high - low)
        yesterday_range = yesterday['high'] - yesterday['low']

        # Calculate target price (buy trigger)
        k = self.params.get('k', 0.5)
        target_price = today['open'] + (k * yesterday_range)

        return {
            "yesterday_high": float(yesterday['high']),
            "yesterday_low": float(yesterday['low']),
            "yesterday_range": float(yesterday_range),
            "today_open": float(today['open']),
            "target_price": float(target_price),
            "k": k
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Buy when current price breaks above target price
        """
        if len(data) < 2:
            return False, "Insufficient data"

        indicators = self.calculate_indicators(data)
        target_price = indicators.get('target_price', 0)

        # Buy if current price is above target price
        if current_price > target_price:
            return True, f"Price {current_price:,.0f} broke above target {target_price:,.0f}"

        return False, f"Price {current_price:,.0f} below target {target_price:,.0f}"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Sell at end of day or when stop-loss is triggered
        """
        if avg_buy_price is None or avg_buy_price == 0:
            return False, "No position held"

        # Calculate profit/loss percentage
        profit_loss_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        # Optional: Add stop-loss
        stop_loss_pct = self.params.get('stop_loss_percent', -5.0)
        if profit_loss_pct <= stop_loss_pct:
            return True, f"Stop loss triggered at {profit_loss_pct:.2f}%"

        # Optional: Add take-profit
        take_profit_pct = self.params.get('take_profit_percent', 10.0)
        if profit_loss_pct >= take_profit_pct:
            return True, f"Take profit triggered at {profit_loss_pct:.2f}%"

        # Typically sell at next day's open or before market close
        # This would require time-based logic which can be added
        return False, f"Holding position (P/L: {profit_loss_pct:.2f}%)"
