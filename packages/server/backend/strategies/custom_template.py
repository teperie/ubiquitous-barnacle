"""Custom Strategy Template - Easy to modify for your own strategy"""
from typing import Tuple, Dict, Any
import pandas as pd
from backend.strategies.base_strategy import BaseStrategy


class CustomTemplateStrategy(BaseStrategy):
    """
    Custom Strategy Template

    This is a simple template you can copy and modify for your own strategies.

    Steps to create your own strategy:
    1. Copy this file and rename it
    2. Rename the class
    3. Implement your logic in should_buy() and should_sell()
    4. Optionally calculate your own indicators in calculate_indicators()
    5. Add your strategy to the config/strategies.yaml file

    Example: Simple price-based strategy
    Buy when: Price drops below a certain threshold
    Sell when: Price rises above a certain threshold or stop-loss/take-profit

    Default parameters:
    - buy_threshold: 5.0 (buy when price drops 5% from peak)
    - sell_threshold: 3.0 (sell when price rises 3% from buy price)
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "buy_threshold": 5.0,   # percentage
            "sell_threshold": 3.0,  # percentage
            # Add your own parameters here
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Custom Template",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate any indicators you need

        Examples:
        - Moving averages
        - Price changes
        - Volume indicators
        - Custom calculations
        """
        if len(data) < 2:
            return {}

        latest = data.iloc[-1]

        # Example: Calculate recent high
        recent_high = data['high'].tail(20).max()
        recent_low = data['low'].tail(20).min()

        # Example: Calculate price change percentage
        prev_close = data.iloc[-2]['close']
        price_change = ((latest['close'] - prev_close) / prev_close) * 100

        return {
            "current_price": float(latest['close']),
            "recent_high": float(recent_high),
            "recent_low": float(recent_low),
            "price_change": float(price_change),
            # Add your own indicators here
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        Implement your buy logic here

        Args:
            current_price: Current market price
            data: Historical OHLCV data

        Returns:
            Tuple of (should_buy: bool, reason: str)
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "Insufficient data"

        # Example logic: Buy when price drops below threshold from recent high
        recent_high = indicators.get('recent_high', 0)
        buy_threshold = self.params.get('buy_threshold', 5.0)

        if recent_high > 0:
            drop_percent = ((recent_high - current_price) / recent_high) * 100

            if drop_percent >= buy_threshold:
                return True, f"Price dropped {drop_percent:.2f}% from high {recent_high:,.0f}"

        return False, f"No buy signal (current: {current_price:,.0f})"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        Implement your sell logic here

        Args:
            current_price: Current market price
            data: Historical OHLCV data
            avg_buy_price: Average buy price of held position

        Returns:
            Tuple of (should_sell: bool, reason: str)
        """
        if not avg_buy_price or avg_buy_price == 0:
            return False, "No position held"

        # Calculate current profit/loss
        profit_loss_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        # Example logic: Sell when price rises above threshold
        sell_threshold = self.params.get('sell_threshold', 3.0)

        if profit_loss_pct >= sell_threshold:
            return True, f"Take profit: {profit_loss_pct:.2f}% gain"

        # Stop-loss
        stop_loss_pct = self.params.get('stop_loss_percent', -5.0)
        if profit_loss_pct <= stop_loss_pct:
            return True, f"Stop loss: {profit_loss_pct:.2f}% loss"

        return False, f"Holding (P/L: {profit_loss_pct:.2f}%)"


# Tips for creating your own strategy:
#
# 1. Use technical indicators from pandas_ta or ta library:
#    import ta
#    rsi = ta.momentum.RSIIndicator(data['close'], window=14).rsi()
#
# 2. Access Upbit API through self.client:
#    current_price = self.client.get_current_price(self.ticker)
#    balance = self.client.get_balance("KRW")
#
# 3. Test your strategy with backtesting before using real money
#
# 4. Always implement proper risk management (stop-loss, position sizing)
#
# 5. Log important decisions for debugging:
#    from backend.utils.logger import get_logger
#    logger = get_logger(__name__)
#    logger.info(f"Custom signal: {reason}")
