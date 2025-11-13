"""Moving Average Crossover Strategy"""
from typing import Tuple, Dict, Any
import pandas as pd
from backend.strategies.base_strategy import BaseStrategy


class MACrossoverStrategy(BaseStrategy):
    """
    Moving Average Crossover Strategy

    Buy when: Fast MA crosses above Slow MA (Golden Cross)
    Sell when: Fast MA crosses below Slow MA (Death Cross)

    Default parameters:
    - fast_period: 20 (fast moving average period)
    - slow_period: 50 (slow moving average period)
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "fast_period": 20,
            "slow_period": 50
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="MA Crossover",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Calculate moving averages"""
        fast_period = self.params.get('fast_period', 20)
        slow_period = self.params.get('slow_period', 50)

        if len(data) < slow_period:
            return {}

        # Calculate moving averages
        data['fast_ma'] = data['close'].rolling(window=fast_period).mean()
        data['slow_ma'] = data['close'].rolling(window=slow_period).mean()

        # Get latest values
        latest = data.iloc[-1]
        previous = data.iloc[-2] if len(data) > 1 else None

        indicators = {
            "fast_ma": float(latest['fast_ma']) if pd.notna(latest['fast_ma']) else None,
            "slow_ma": float(latest['slow_ma']) if pd.notna(latest['slow_ma']) else None,
            "current_price": float(latest['close']),
            "fast_period": fast_period,
            "slow_period": slow_period
        }

        # Check for crossover
        if previous is not None and pd.notna(previous['fast_ma']) and pd.notna(previous['slow_ma']):
            indicators['prev_fast_ma'] = float(previous['fast_ma'])
            indicators['prev_slow_ma'] = float(previous['slow_ma'])

            # Golden cross (fast crosses above slow)
            if (previous['fast_ma'] <= previous['slow_ma'] and
                latest['fast_ma'] > latest['slow_ma']):
                indicators['crossover'] = 'golden'
            # Death cross (fast crosses below slow)
            elif (previous['fast_ma'] >= previous['slow_ma'] and
                  latest['fast_ma'] < latest['slow_ma']):
                indicators['crossover'] = 'death'
            else:
                indicators['crossover'] = 'none'

        return indicators

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Buy on golden cross (fast MA crosses above slow MA)
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for indicators"

        fast_ma = indicators.get('fast_ma')
        slow_ma = indicators.get('slow_ma')
        crossover = indicators.get('crossover')

        if fast_ma is None or slow_ma is None:
            return False, "MA values not available"

        # Buy on golden cross
        if crossover == 'golden':
            return True, f"Golden Cross detected: Fast MA {fast_ma:,.0f} > Slow MA {slow_ma:,.0f}"

        # Also buy if fast MA is above slow MA (trending up)
        if fast_ma > slow_ma:
            return False, f"Uptrend confirmed but no new cross (Fast: {fast_ma:,.0f}, Slow: {slow_ma:,.0f})"

        return False, f"No buy signal (Fast: {fast_ma:,.0f}, Slow: {slow_ma:,.0f})"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Sell on death cross (fast MA crosses below slow MA)
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data for indicators"

        fast_ma = indicators.get('fast_ma')
        slow_ma = indicators.get('slow_ma')
        crossover = indicators.get('crossover')

        if fast_ma is None or slow_ma is None:
            return False, "MA values not available"

        # Sell on death cross
        if crossover == 'death':
            return True, f"Death Cross detected: Fast MA {fast_ma:,.0f} < Slow MA {slow_ma:,.0f}"

        # Optional: Add stop-loss
        if avg_buy_price and avg_buy_price > 0:
            profit_loss_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100
            stop_loss_pct = self.params.get('stop_loss_percent', -5.0)

            if profit_loss_pct <= stop_loss_pct:
                return True, f"Stop loss triggered at {profit_loss_pct:.2f}%"

        return False, f"Hold position (Fast: {fast_ma:,.0f}, Slow: {slow_ma:,.0f})"
