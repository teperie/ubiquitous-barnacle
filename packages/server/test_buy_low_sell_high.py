#!/usr/bin/env python
"""Test Buy-Low-Sell-High Implementation

Validates the complete trading workflow:
1. Position model with profit target tracking
2. TradingService sell logic
3. AutoTradingManager position monitoring and sell execution
4. Full buy-low-sell-high cycle
"""

import asyncio
import sys
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.domain.services.auto_trading_manager import (
    AutoTradingManager,
    AutoTradingConfig,
    AutoTradingSession,
    AutoTradingStatus,
    TradingFrequency
)
from src.domain.services.trading_service import TradingService
from src.domain.models.trading import Position, Order, OrderSide, OrderStatus


def test_position_profit_targets():
    """Test 1: Position profit target calculation"""
    print("\n" + "="*60)
    print("Test 1: Position Profit Target Calculation")
    print("="*60)

    try:
        # Create position
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=50000000
        )

        # Set profit targets: 2% take profit, -1% stop loss
        position.set_profit_targets(
            entry_price=50000000,
            take_profit_percent=2.0,
            stop_loss_percent=-1.0
        )

        # Verify targets
        expected_take_profit = 50000000 * 1.02  # 51,000,000
        expected_stop_loss = 50000000 * 0.99    # 49,500,000

        assert position.target_take_profit_price == expected_take_profit, \
            f"Take profit price mismatch: {position.target_take_profit_price} != {expected_take_profit}"
        assert position.target_stop_loss_price == expected_stop_loss, \
            f"Stop loss price mismatch: {position.target_stop_loss_price} != {expected_stop_loss}"

        print("[PASS] Profit target calculation correct")
        print(f"  - Entry price: {position.avg_buy_price:,.0f} KRW")
        print(f"  - Take profit target: {position.target_take_profit_price:,.0f} KRW (2%)")
        print(f"  - Stop loss target: {position.target_stop_loss_price:,.0f} KRW (-1%)")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


def test_position_profit_percent():
    """Test 2: Position profit percentage calculation"""
    print("\n" + "="*60)
    print("Test 2: Position Profit Percentage Calculation")
    print("="*60)

    try:
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=51000000  # 2% profit
        )

        profit_percent = position.get_profit_percent()
        expected_profit = 2.0

        assert abs(profit_percent - expected_profit) < 0.01, \
            f"Profit percent mismatch: {profit_percent}% != {expected_profit}%"

        print("[PASS] Profit percentage calculated correctly")
        print(f"  - Entry price: {position.avg_buy_price:,.0f} KRW")
        print(f"  - Current price: {position.current_price:,.0f} KRW")
        print(f"  - Profit: {profit_percent:.2f}%")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


def test_position_take_profit_check():
    """Test 3: Position take profit trigger"""
    print("\n" + "="*60)
    print("Test 3: Position Take Profit Trigger Check")
    print("="*60)

    try:
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=50000000
        )

        # Set targets
        position.set_profit_targets(50000000, 2.0, -1.0)

        # Should NOT trigger at current price
        assert not position.should_take_profit(2.0), "Should not trigger take profit yet"

        # Move price to target
        position.current_price = 51000000
        assert position.should_take_profit(2.0), "Should trigger take profit at target"

        # Move price above target
        position.current_price = 52000000
        assert position.should_take_profit(2.0), "Should trigger take profit above target"

        print("[PASS] Take profit trigger works correctly")
        print(f"  - Entry: 50,000,000 KRW")
        print(f"  - Target: 51,000,000 KRW (2%)")
        print(f"  - Current (no trigger): 50,000,000 KRW → No")
        print(f"  - Current (at target): 51,000,000 KRW → Yes")
        print(f"  - Current (above target): 52,000,000 KRW → Yes")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


def test_position_stop_loss_check():
    """Test 4: Position stop loss trigger"""
    print("\n" + "="*60)
    print("Test 4: Position Stop Loss Trigger Check")
    print("="*60)

    try:
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=50000000
        )

        # Set targets
        position.set_profit_targets(50000000, 2.0, -1.0)

        # Should NOT trigger at current price
        assert not position.should_stop_loss(-1.0), "Should not trigger stop loss yet"

        # Move price to stop loss target
        position.current_price = 49500000
        assert position.should_stop_loss(-1.0), "Should trigger stop loss at target"

        # Move price below stop loss target
        position.current_price = 48500000
        assert position.should_stop_loss(-1.0), "Should trigger stop loss below target"

        print("[PASS] Stop loss trigger works correctly")
        print(f"  - Entry: 50,000,000 KRW")
        print(f"  - Target: 49,500,000 KRW (-1%)")
        print(f"  - Current (no trigger): 50,000,000 KRW → No")
        print(f"  - Current (at target): 49,500,000 KRW → Yes")
        print(f"  - Current (below target): 48,500,000 KRW → Yes")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


def test_trading_service_position_profit_info():
    """Test 5: TradingService position profit info"""
    print("\n" + "="*60)
    print("Test 5: TradingService Position Profit Info")
    print("="*60)

    try:
        # Mock repositories
        mock_trade_repo = Mock()
        mock_position_repo = Mock()

        # Create service
        service = TradingService(mock_trade_repo, mock_position_repo)

        # Mock position
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=51000000
        )
        mock_position_repo.find_position_by_ticker.return_value = position

        # Get profit info
        profit_info = service.get_position_profit_info("KRW-BTC", 51000000)

        assert profit_info is not None, "Should return profit info"
        assert profit_info["profit_percent"] == 2.0, "Profit percent should be 2%"
        assert profit_info["profit_amount"] == 1000, "Profit amount should be 1000 KRW"

        print("[PASS] Position profit info retrieved correctly")
        print(f"  - Ticker: {profit_info['ticker']}")
        print(f"  - Quantity: {profit_info['quantity']}")
        print(f"  - Avg Buy Price: {profit_info['avg_buy_price']:,.0f} KRW")
        print(f"  - Current Price: {profit_info['current_price']:,.0f} KRW")
        print(f"  - Profit: {profit_info['profit_amount']:,.0f} KRW ({profit_info['profit_percent']:.2f}%)")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


def test_auto_trading_manager_check_sell_triggers():
    """Test 6: AutoTradingManager sell trigger check"""
    print("\n" + "="*60)
    print("Test 6: AutoTradingManager Sell Trigger Check")
    print("="*60)

    try:
        manager = AutoTradingManager()

        # Test take profit trigger
        position = Position(
            ticker="KRW-BTC",
            quantity=0.001,
            avg_buy_price=50000000,
            current_price=51000000
        )
        position.set_profit_targets(50000000, 2.0, -1.0)

        trigger = manager._check_sell_triggers(position, 2.0, -1.0)
        assert trigger == "take_profit", f"Expected 'take_profit', got '{trigger}'"

        # Test stop loss trigger
        position.current_price = 49400000
        trigger = manager._check_sell_triggers(position, 2.0, -1.0)
        assert trigger == "stop_loss", f"Expected 'stop_loss', got '{trigger}'"

        # Test no trigger
        position.current_price = 50500000
        trigger = manager._check_sell_triggers(position, 2.0, -1.0)
        assert trigger is None, f"Expected None, got '{trigger}'"

        print("[PASS] Sell trigger check works correctly")
        print(f"  - Take profit at 51,000,000 → trigger: 'take_profit'")
        print(f"  - Stop loss at 49,400,000 → trigger: 'stop_loss'")
        print(f"  - No trigger at 50,500,000 → trigger: None")

    except Exception as e:
        print(f"[FAIL] {e}")
        return False

    return True


async def test_auto_trading_manager_complete_workflow():
    """Test 7: Complete buy-low-sell-high workflow"""
    print("\n" + "="*60)
    print("Test 7: Complete Buy-Low-Sell-High Workflow")
    print("="*60)

    try:
        # Mock upbit_client
        mock_upbit = Mock()
        mock_upbit.get_current_price.return_value = 50000000
        mock_upbit.buy_market_order.return_value = {"uuid": "buy-order-123"}
        mock_upbit.sell_market_order.return_value = {"uuid": "sell-order-456"}

        # Mock repositories
        mock_trade_repo = Mock()
        mock_position_repo = Mock()

        # Track created orders
        created_orders = []
        def save_order(order):
            order.status = OrderStatus.COMPLETED
            order.executed_at = None  # Mock datetime
            created_orders.append(order)
            return order

        mock_trade_repo.save_order.side_effect = save_order

        # Create trading service with mocked repos
        trading_service = TradingService(mock_trade_repo, mock_position_repo)

        # Create manager
        manager = AutoTradingManager(
            trading_service=trading_service,
            upbit_client=mock_upbit
        )

        # Create config and session
        config = AutoTradingConfig(
            name="Test Session",
            strategy_type="scalping",
            amount_per_trade=50000,
            max_daily_trades=5,
            auto_take_profit=2.0,
            auto_stop_loss=-1.0
        )
        session = manager.create_session(config)
        session.status = AutoTradingStatus.RUNNING

        # Test buy order
        print("\n  Step 1: Execute Buy Order")
        position = Position(
            ticker="KRW-BTC",
            quantity=1.0,  # 1 BTC
            avg_buy_price=50000000,
            current_price=50000000
        )
        mock_position_repo.find_position_by_ticker.return_value = position

        # Simulate buy
        buy_result = await manager._execute_buy_order("KRW-BTC", 50000000, session)

        assert buy_result is not None, "Buy order should return result"
        assert buy_result["ticker"] == "KRW-BTC", "Buy result should have correct ticker"
        print(f"    [OK] Buy order executed at {buy_result['price']:,.0f} KRW")

        # Verify profit targets were set
        assert position.target_take_profit_price > 0, "Take profit target should be set"
        assert position.target_stop_loss_price > 0, "Stop loss target should be set"
        print(f"    [OK] Take profit target: {position.target_take_profit_price:,.0f} KRW")
        print(f"    [OK] Stop loss target: {position.target_stop_loss_price:,.0f} KRW")

        # Test sell on take profit
        print("\n  Step 2: Monitor Position (Take Profit)")
        position.current_price = position.target_take_profit_price  # Hit take profit
        mock_upbit.get_current_price.return_value = position.current_price

        # Mock open positions
        mock_position_repo.find_active_positions.return_value = [position]

        # Simulate sell
        sell_result = await manager._execute_sell_order(
            session=session,
            position=position,
            current_price=position.current_price,
            reason="take_profit"
        )

        assert sell_result, "Sell order should succeed"
        print(f"    [OK] Sell order executed at {position.current_price:,.0f} KRW")
        print(f"    [OK] Profit reason: 'take_profit'")

        print("\n[PASS] Complete workflow executed successfully")

    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("Buy-Low-Sell-High Implementation Tests")
    print("="*60)

    tests = [
        test_position_profit_targets,
        test_position_profit_percent,
        test_position_take_profit_check,
        test_position_stop_loss_check,
        test_trading_service_position_profit_info,
        test_auto_trading_manager_check_sell_triggers,
    ]

    results = []
    for test in tests:
        result = test()
        results.append(result)

    # Run async test
    try:
        result = asyncio.run(test_auto_trading_manager_complete_workflow())
        results.append(result)
    except Exception as e:
        print(f"\n[FAIL] Async test failed: {e}")
        import traceback
        traceback.print_exc()
        results.append(False)

    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    passed = sum(results)
    total = len(results)
    print(f"Total: {total} | Passed: {passed} | Failed: {total - passed}")

    if passed == total:
        print("\n[PASS] All tests passed!")
        return True
    else:
        print(f"\n[FAIL] {total - passed} test(s) failed!")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
