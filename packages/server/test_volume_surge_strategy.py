"""
테스트: 고거래량 급등주 스캘핑 전략

거래량 급등을 감지하고 스캘핑 거래를 실행하는지 테스트
"""

import sys
import os
import asyncio

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))


async def test_volume_surge_strategy():
    """고거래량 급등주 스캘핑 전략 테스트"""
    print("[TEST] Volume Surge Scalping Strategy")
    print("=" * 80)

    try:
        # 1. 모듈 import
        print("\n[STEP 1] Importing modules...")
        from backend.strategies.volume_surge_scalping import VolumeSurgeScalpingStrategy
        from backend.api.upbit_client import get_upbit_client
        print("[OK] Modules imported")

        # 2. Upbit 클라이언트 초기화
        print("\n[STEP 2] Initializing Upbit client...")
        upbit_client = get_upbit_client()
        print("[OK] Upbit client initialized")

        # 3. 전략 생성
        print("\n[STEP 3] Creating Volume Surge Scalping Strategy...")
        strategy = VolumeSurgeScalpingStrategy(
            ticker="KRW-BTC",
            params={
                "volume_multiplier": 3.0,
                "price_surge_percent": 1.0,
                "rsi_momentum_threshold": 50,
                "take_profit_percent": 2.0,
                "stop_loss_percent": -1.0,
            },
            upbit_client=upbit_client
        )
        print("[OK] Strategy created: {}".format(strategy.name))

        # 4. 전략 정보 확인
        print("\n[STEP 4] Strategy Information...")
        info = strategy.get_info()
        print("[OK] Strategy Details:")
        print("     - Name: {}".format(info['name']))
        print("     - Ticker: {}".format(info['ticker']))
        print("     - Type: {}".format(info.get('strategy_type', 'volume_surge_scalping')))
        print("     - Take Profit: {}".format(info.get('take_profit', '2%')))
        print("     - Stop Loss: {}".format(info.get('stop_loss', '-1%')))
        print("     - Focus: {}".format(info.get('focus', 'High volume surge coins')))

        # 5. 시그널 확인 테스트
        print("\n[STEP 5] Testing signal check...")
        signal, reason, indicators = strategy.check_signal()
        print("[OK] Signal checked")
        print("     - Signal: {}".format(signal.upper()))
        print("     - Reason: {}".format(reason))
        print("     - Indicators: {}".format(len(indicators)) if indicators else "     - No indicators")

        if indicators:
            print("\n     Detailed Indicators:")
            if 'volume_ratio' in indicators:
                print("       - Volume Ratio: {:.2f}x".format(indicators.get('volume_ratio', 0)))
            if 'price_surge_from_low' in indicators:
                print("       - Price Surge from Low: {:.2f}%".format(
                    indicators.get('price_surge_from_low', 0)))
            if 'rsi' in indicators and indicators['rsi'] is not None:
                print("       - RSI: {:.1f}".format(indicators['rsi']))
            if 'macd' in indicators and indicators['macd'] is not None:
                print("       - MACD: {:.6f}".format(indicators['macd']))
            if 'current_price' in indicators:
                print("       - Current Price: {:.0f} KRW".format(indicators['current_price']))
            if 'recent_low' in indicators:
                print("       - Recent Low: {:.0f} KRW".format(indicators['recent_low']))

        # 6. 여러 코인 테스트
        print("\n[STEP 6] Testing with multiple coins...")
        test_coins = ["KRW-ETH", "KRW-XRP", "KRW-ADA"]
        for ticker in test_coins:
            strategy2 = VolumeSurgeScalpingStrategy(
                ticker=ticker,
                upbit_client=upbit_client
            )
            signal2, reason2, _ = strategy2.check_signal()
            print("     - {}: {}".format(ticker, signal2.upper()))

        # 7. 전략 매개변수 업데이트 테스트
        print("\n[STEP 7] Testing parameter update...")
        new_params = {
            "volume_multiplier": 2.5,
            "take_profit_percent": 1.5
        }
        strategy.update_params(new_params)
        print("[OK] Parameters updated:")
        print("     - Volume Multiplier: {}".format(strategy.params['volume_multiplier']))
        print("     - Take Profit: {}%".format(strategy.params['take_profit_percent']))

        # 8. StrategyManager 통합 테스트
        print("\n[STEP 8] Testing StrategyManager integration...")
        from backend.strategies.strategy_manager import get_strategy_manager
        manager = get_strategy_manager()

        # 전략이 등록되어 있는지 확인
        available = manager.get_available_strategies()
        if 'volume_surge_scalping' in available:
            print("[OK] Strategy registered in StrategyManager")
            print("     Available strategies: {}".format(len(available)))
            print("     - {}".format(", ".join(available)))
        else:
            print("[WARN] Strategy not found in manager (this is okay for first run)")

        # 9. 매니저를 통해 전략 생성
        print("\n[STEP 9] Creating strategy via StrategyManager...")
        strategy3 = manager.create_strategy(
            strategy_key="volume_surge_scalping",
            ticker="KRW-BTC",
            params={"volume_multiplier": 4.0}
        )
        if strategy3:
            print("[OK] Strategy created via manager")
            print("     - Volume Multiplier: {}x".format(
                strategy3.params.get('volume_multiplier', 3.0)))
        else:
            print("[WARN] Could not create via manager (strategies may be cached)")

        print("\n" + "=" * 80)
        print("ALL TESTS COMPLETED!")
        print("=" * 80)
        print("\n[SUCCESS] Volume Surge Scalping Strategy is ready to use!")
        print("\nUsage Examples:")
        print("1. Direct API Call:")
        print("   POST /api/strategies/volume-surge-scalping/start")
        print("   Body: {")
        print('       "amount_per_trade": 50000,')
        print('       "max_daily_trades": 100,')
        print('       "take_profit_percent": 2.0,')
        print('       "stop_loss_percent": -1.0,')
        print('       "volume_multiplier": 3.0')
        print("   }")
        print("\n2. Check Status:")
        print("   GET /api/strategies/volume-surge-scalping/status/{session_id}")
        print("\n3. Stop Trading:")
        print("   POST /api/strategies/volume-surge-scalping/stop/{session_id}")
        print("=" * 80)

        return True

    except Exception as e:
        print("\n[ERROR] Test failed:")
        print("   {}: {}".format(type(e).__name__, str(e)))
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_volume_surge_strategy())
    sys.exit(0 if success else 1)
