"""RSI (Relative Strength Index) Strategy"""
from typing import Tuple, Dict, Any
import pandas as pd
from backend.strategies.base_strategy import BaseStrategy


class RSIStrategy(BaseStrategy):
    """
    RSI Strategy

    Buy when: RSI < oversold threshold (e.g., 30)
    Sell when: RSI > overbought threshold (e.g., 70)

    Default parameters:
    - period: 14 (RSI calculation period)
    - oversold: 30 (oversold threshold)
    - overbought: 70 (overbought threshold)
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "period": 14,
            "oversold": 30,
            "overbought": 70
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="RSI Strategy",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate RSI indicator"""
        delta = data['close'].diff()

        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate RSI and related indicators"""
        period = self.params.get('period', 14)

        if len(data) < period + 1:
            return {}

        # Calculate RSI
        data['rsi'] = self.calculate_rsi(data, period)

        # Get latest values
        latest = data.iloc[-1]
        rsi_value = latest['rsi']

        if pd.isna(rsi_value):
            return {}

        return {
            "rsi": float(rsi_value),
            "period": period,
            "oversold": self.params.get('oversold', 30),
            "overbought": self.params.get('overbought', 70),
            "current_price": float(latest['close'])
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Buy when RSI is oversold
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for RSI calculation"

        rsi = indicators.get('rsi')
        oversold = indicators.get('oversold', 30)

        if rsi is None:
            return False, "RSI value not available"

        # Buy when oversold
        if rsi < oversold:
            return True, f"RSI oversold: {rsi:.2f} < {oversold}"

        return False, f"RSI not oversold: {rsi:.2f}"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Sell when RSI is overbought
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for RSI calculation"

        rsi = indicators.get('rsi')
        overbought = indicators.get('overbought', 70)

        if rsi is None:
            return False, "RSI value not available"

        # Sell when overbought
        if rsi > overbought:
            return True, f"RSI overbought: {rsi:.2f} > {overbought}"

        # Optional: Add stop-loss
        if avg_buy_price and avg_buy_price > 0:
            profit_loss_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100
            stop_loss_pct = self.params.get('stop_loss_percent', -5.0)

            if profit_loss_pct <= stop_loss_pct:
                return True, f"Stop loss triggered at {profit_loss_pct:.2f}%"

        return False, f"RSI in normal range: {rsi:.2f}"
