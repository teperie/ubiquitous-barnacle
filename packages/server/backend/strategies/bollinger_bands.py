"""Bollinger Bands Strategy"""
from typing import Tuple, Dict, Any
import pandas as pd
from backend.strategies.base_strategy import BaseStrategy


class BollingerBandsStrategy(BaseStrategy):
    """
    Bollinger Bands Strategy

    Buy when: Price touches or crosses below lower band
    Sell when: Price touches or crosses above upper band

    Default parameters:
    - period: 20 (moving average period)
    - std_dev: 2 (standard deviation multiplier)
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "period": 20,
            "std_dev": 2
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Bollinger Bands",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate Bollinger Bands"""
        period = self.params.get('period', 20)
        std_dev = self.params.get('std_dev', 2)

        if len(data) < period:
            return {}

        # Calculate middle band (SMA)
        data['bb_middle'] = data['close'].rolling(window=period).mean()

        # Calculate standard deviation
        data['bb_std'] = data['close'].rolling(window=period).std()

        # Calculate upper and lower bands
        data['bb_upper'] = data['bb_middle'] + (std_dev * data['bb_std'])
        data['bb_lower'] = data['bb_middle'] - (std_dev * data['bb_std'])

        # Get latest values
        latest = data.iloc[-1]

        if pd.isna(latest['bb_middle']):
            return {}

        # Calculate band width (volatility indicator)
        band_width = ((latest['bb_upper'] - latest['bb_lower']) / latest['bb_middle']) * 100

        # Calculate %B (position within bands)
        # %B = (Price - Lower Band) / (Upper Band - Lower Band)
        percent_b = ((latest['close'] - latest['bb_lower']) /
                    (latest['bb_upper'] - latest['bb_lower'])) * 100

        return {
            "bb_upper": float(latest['bb_upper']),
            "bb_middle": float(latest['bb_middle']),
            "bb_lower": float(latest['bb_lower']),
            "current_price": float(latest['close']),
            "band_width": float(band_width),
            "percent_b": float(percent_b),
            "period": period,
            "std_dev": std_dev
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Buy when price touches or crosses below lower band
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for Bollinger Bands"

        bb_lower = indicators.get('bb_lower')
        percent_b = indicators.get('percent_b')

        if bb_lower is None or percent_b is None:
            return False, "Bollinger Bands values not available"

        # Buy when price is at or below lower band (%B < 0 or close to 0)
        if percent_b <= 10:  # Price within 10% of lower band
            return True, f"Price near lower band (%B: {percent_b:.1f}%, Price: {current_price:,.0f}, Lower: {bb_lower:,.0f})"

        return False, f"Price not near lower band (%B: {percent_b:.1f}%)"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Sell when price touches or crosses above upper band
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for Bollinger Bands"

        bb_upper = indicators.get('bb_upper')
        percent_b = indicators.get('percent_b')

        if bb_upper is None or percent_b is None:
            return False, "Bollinger Bands values not available"

        # Sell when price is at or above upper band (%B > 100 or close to 100)
        if percent_b >= 90:  # Price within 10% of upper band
            return True, f"Price near upper band (%B: {percent_b:.1f}%, Price: {current_price:,.0f}, Upper: {bb_upper:,.0f})"

        # Optional: Add stop-loss
        if avg_buy_price and avg_buy_price > 0:
            profit_loss_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100
            stop_loss_pct = self.params.get('stop_loss_percent', -5.0)

            if profit_loss_pct <= stop_loss_pct:
                return True, f"Stop loss triggered at {profit_loss_pct:.2f}%"

        return False, f"Price in middle range (%B: {percent_b:.1f}%)"
