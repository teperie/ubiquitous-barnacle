"""
Quick strategy testing script

Usage:
    python test_strategy.py
"""

from backend.strategies.volatility_breakout import VolatilityBreakoutStrategy
from backend.strategies.ma_crossover import MACrossoverStrategy
from backend.strategies.rsi_strategy import RSIStrategy
from backend.api.upbit_client import UpbitClient
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def test_strategy(strategy, ticker="KRW-BTC"):
    """Test a strategy and print results"""
    print(f"\n{'='*60}")
    print(f"Testing: {strategy.name}")
    print(f"Ticker: {ticker}")
    print(f"{'='*60}")

    # Check signal
    signal, reason, indicators = strategy.check_signal()

    print(f"\nSignal: {signal.upper()}")
    print(f"Reason: {reason}")
    print(f"\nIndicators:")
    for key, value in indicators.items():
        if isinstance(value, float):
            print(f"  {key}: {value:,.2f}")
        else:
            print(f"  {key}: {value}")


def main():
    """Run strategy tests"""
    print("\n" + "="*60)
    print("UPBIT TRADING BOT - Strategy Test")
    print("="*60)

    # Initialize client
    client = UpbitClient()

    # Test different strategies
    strategies = [
        VolatilityBreakoutStrategy("KRW-BTC", upbit_client=client),
        MACrossoverStrategy("KRW-ETH", upbit_client=client),
        RSIStrategy("KRW-XRP", upbit_client=client)
    ]

    for strategy in strategies:
        try:
            test_strategy(strategy)
        except Exception as e:
            logger.error(f"Error testing {strategy.name}: {e}")
            print(f"\nError: {e}")

    print(f"\n{'='*60}")
    print("Test completed!")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
