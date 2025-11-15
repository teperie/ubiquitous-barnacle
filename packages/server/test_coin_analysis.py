"""Test Coin Analysis in Auto Trading

코인 분석이 자동 매매 루프에서 제대로 작동하는지 테스트
"""

import sys
import os
import asyncio

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))


async def test_coin_analysis():
    """Test coin analysis workflow"""
    print("[TEST] Coin Analysis in Auto Trading Loop")
    print("=" * 60)

    try:
        # 1. Import required modules
        print("\n[STEP 1] Importing modules...")
        from src.config.di_container import setup_di_container
        from src.domain.services.auto_trading_manager import (
            AutoTradingManager,
            AutoTradingConfig,
            TradingFrequency
        )
        from src.domain.services.market_analyzer import MarketAnalyzer
        print("[OK] Modules imported")

        # 2. Setup DI container
        print("\n[STEP 2] Setting up DI container...")
        container = setup_di_container(db_session=None)
        print("[OK] DI container setup")

        # 3. Create AutoTradingManager
        print("\n[STEP 3] Creating AutoTradingManager...")
        auto_trading_manager = container.get("auto_trading_manager")
        print("[OK] AutoTradingManager created")
        print("     - Trading Service: {}".format(
            auto_trading_manager.trading_service is not None
        ))
        print("     - Market Analyzer: {}".format(
            auto_trading_manager.market_analyzer is not None
        ))
        print("     - Upbit Client: {}".format(
            auto_trading_manager.upbit_client is not None
        ))

        # 4. Create a test session
        print("\n[STEP 4] Creating test trading session...")
        config = AutoTradingConfig(
            name="Test Session",
            strategy_type="scalping",
            amount_per_trade=50000,
            max_daily_trades=5,
            frequency=TradingFrequency.EVERY_30MIN,
            min_confidence=70.0,
            enabled_coins=["KRW-BTC", "KRW-ETH", "KRW-XRP"]  # 테스트용 제한
        )
        session = auto_trading_manager.create_session(config)
        print("[OK] Test session created: {}".format(session.id))

        # 5. Start session
        print("\n[STEP 5] Starting trading session...")
        session = auto_trading_manager.start_session(session.id)
        print("[OK] Session started")
        print("     - Status: {}".format(session.status.value))

        # 6. Test _analyze_all_coins
        print("\n[STEP 6] Testing _analyze_all_coins()...")
        await auto_trading_manager._analyze_all_coins(session)
        print("[OK] Coin analysis completed")

        # 7. Check analyzed coins
        print("\n[STEP 7] Checking analyzed coins...")
        analyzed_coins = auto_trading_manager.market_analyzer.analyzed_coins
        print("[OK] Analyzed coins: {}".format(len(analyzed_coins)))
        for ticker, metrics in list(analyzed_coins.items())[:3]:
            print("     - {}: confidence={}".format(
                ticker,
                metrics.get_overall_score()
            ))

        # 8. Test _get_best_coin
        print("\n[STEP 8] Testing _get_best_coin()...")
        best_coin = await auto_trading_manager._get_best_coin(session)
        if best_coin:
            print("[OK] Best coin found: {}".format(best_coin['ticker']))
            print("     - Price: {} KRW".format(best_coin['price']))
            print("     - Confidence: {:.1f}%".format(best_coin['confidence']))
        else:
            print("[WARN] No best coin found (may be normal for random test data)")

        # 9. Stop session
        print("\n[STEP 9] Stopping session...")
        auto_trading_manager.stop_session(session.id)
        print("[OK] Session stopped")

        print("\n" + "=" * 60)
        print("ALL TESTS PASSED!")
        print("=" * 60)
        return True

    except Exception as e:
        print("\n[ERROR] Test failed:")
        print("   {}: {}".format(type(e).__name__, str(e)))
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_coin_analysis())
    sys.exit(0 if success else 1)
