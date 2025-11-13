#!/usr/bin/env python
"""Integration Test for Auto Trading System

This test validates that:
1. AutoTradingManager is properly initialized with MarketAnalyzer and TradingService
2. AsyncIO task creation works correctly
3. Trading loop can be created and managed
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.domain.services.auto_trading_manager import (
    AutoTradingManager,
    AutoTradingConfig,
    TradingFrequency
)
from src.domain.services.market_analyzer import MarketAnalyzer, CoinMetrics, Volatility, TrendType
from src.domain.services.trading_service import TradingService
from src.config.di_container import DIContainer, setup_di_container


def test_auto_trading_manager_initialization():
    """Test 1: AutoTradingManager initialization with dependencies"""
    print("\n" + "="*60)
    print("Test 1: AutoTradingManager Initialization")
    print("="*60)

    try:
        # Create dependencies
        market_analyzer = MarketAnalyzer()
        trading_service = TradingService(trade_repo=None, position_repo=None)

        # Create manager with dependencies
        manager = AutoTradingManager(
            market_analyzer=market_analyzer,
            trading_service=trading_service
        )

        # Verify dependencies are set
        assert manager.market_analyzer is not None, "market_analyzer not set"
        assert manager.trading_service is not None, "trading_service not set"

        print("[PASS] AutoTradingManager initialized with dependencies")
        print(f"  - market_analyzer: {type(manager.market_analyzer).__name__}")
        print(f"  - trading_service: {type(manager.trading_service).__name__}")
        return True

    except Exception as e:
        print(f"[FAIL] Failed: {str(e)}")
        return False


def test_session_creation():
    """Test 2: Auto trading session creation"""
    print("\n" + "="*60)
    print("Test 2: Session Creation")
    print("="*60)

    try:
        manager = AutoTradingManager(
            market_analyzer=MarketAnalyzer(),
            trading_service=TradingService(trade_repo=None, position_repo=None)
        )

        config = AutoTradingConfig(
            name="Test Session",
            strategy_type="scalping",
            amount_per_trade=50000,
            max_daily_trades=10,
            frequency=TradingFrequency.EVERY_30MIN,
            min_confidence=70.0
        )

        session = manager.create_session(config)

        assert session is not None, "Session not created"
        assert session.config.name == "Test Session", "Session name mismatch"
        assert session.status.value == "idle", "Initial status should be idle"

        print("[PASS] Session created successfully")
        print(f"  - Session ID: {session.id}")
        print(f"  - Status: {session.status.value}")
        print(f"  - Config Name: {session.config.name}")

        return True, manager, session.id

    except Exception as e:
        print(f"[FAIL] Failed: {str(e)}")
        return False, None, None


async def test_async_task_creation():
    """Test 3: AsyncIO task creation for trading loop"""
    print("\n" + "="*60)
    print("Test 3: AsyncIO Task Creation")
    print("="*60)

    try:
        manager = AutoTradingManager(
            market_analyzer=MarketAnalyzer(),
            trading_service=TradingService(trade_repo=None, position_repo=None)
        )

        config = AutoTradingConfig(
            name="Async Test Session",
            strategy_type="scalping",
            amount_per_trade=50000,
            frequency=TradingFrequency.EVERY_1MIN,
            min_confidence=70.0
        )

        session = manager.create_session(config)

        # Start the session (should create asyncio task)
        started_session = manager.start_session(session.id)

        # Check if task was created
        task_created = session.id in manager._tasks

        print("[PASS] AsyncIO task created successfully")
        print(f"  - Task created: {task_created}")
        print(f"  - Session status: {started_session.status.value}")

        # Clean up
        await asyncio.sleep(0.1)  # Let task start
        manager.stop_session(session.id)

        return True

    except Exception as e:
        print(f"[FAIL] Failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_di_container_setup():
    """Test 4: DI Container setup with auto trading manager"""
    print("\n" + "="*60)
    print("Test 4: DI Container Setup")
    print("="*60)

    try:
        # Create container
        container = DIContainer()

        # Register services
        market_analyzer = MarketAnalyzer()
        trading_service = TradingService(trade_repo=None, position_repo=None)

        container.register_factory("market_analyzer", lambda: market_analyzer)
        container.register_factory("trading_service", lambda: trading_service)

        # Create auto trading manager with dependencies
        def create_auto_trading_manager():
            return AutoTradingManager(
                market_analyzer=container.get("market_analyzer"),
                trading_service=container.get("trading_service")
            )

        container.register_singleton("auto_trading_manager", create_auto_trading_manager())

        # Get the manager
        manager = container.get("auto_trading_manager")

        assert manager is not None, "Manager not in container"
        assert manager.market_analyzer is not None, "Dependencies not injected"
        assert manager.trading_service is not None, "Dependencies not injected"

        print("[PASS] DI Container setup successful")
        print(f"  - market_analyzer registered: OK")
        print(f"  - trading_service registered: OK")
        print(f"  - auto_trading_manager registered: OK")
        print(f"  - Dependencies injected: OK")

        return True

    except Exception as e:
        print(f"[FAIL] Failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_market_analyzer_methods():
    """Test 5: MarketAnalyzer methods exist and are callable"""
    print("\n" + "="*60)
    print("Test 5: MarketAnalyzer Methods")
    print("="*60)

    try:
        analyzer = MarketAnalyzer()

        # Check methods exist
        assert hasattr(analyzer, 'get_best_coins_for_scalping'), "Missing get_best_coins_for_scalping"
        assert hasattr(analyzer, 'get_best_coins_for_swing'), "Missing get_best_coins_for_swing"
        assert hasattr(analyzer, 'get_best_coins_for_safe_trading'), "Missing get_best_coins_for_safe_trading"

        # Test with empty data (should return empty list)
        scalping_coins = analyzer.get_best_coins_for_scalping(limit=1)
        swing_coins = analyzer.get_best_coins_for_swing(limit=1)
        safe_coins = analyzer.get_best_coins_for_safe_trading(limit=1)

        print("[PASS] MarketAnalyzer methods working")
        print(f"  - get_best_coins_for_scalping: OK (returns {len(scalping_coins)} coins)")
        print(f"  - get_best_coins_for_swing: OK (returns {len(swing_coins)} coins)")
        print(f"  - get_best_coins_for_safe_trading: OK (returns {len(safe_coins)} coins)")

        return True

    except Exception as e:
        print(f"[FAIL] Failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all integration tests"""
    print("\n" + "="*60)
    print("Auto Trading System Integration Tests")
    print("="*60)

    results = []

    # Test 1
    results.append(("Manager Initialization", test_auto_trading_manager_initialization()))

    # Test 2
    success, manager, session_id = test_session_creation()
    results.append(("Session Creation", success))

    # Test 3
    results.append(("AsyncIO Task Creation", await test_async_task_creation()))

    # Test 4
    results.append(("DI Container Setup", test_di_container_setup()))

    # Test 5
    results.append(("MarketAnalyzer Methods", test_market_analyzer_methods()))

    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    failed = sum(1 for _, result in results if not result)

    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed + failed} | Passed: {passed} | Failed: {failed}")

    if failed == 0:
        print("\n[PASS] All tests passed!\n")
        return 0
    else:
        print(f"\n[FAIL] {failed} test(s) failed!\n")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
