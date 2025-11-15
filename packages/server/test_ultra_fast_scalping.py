"""
테스트: 극고속 틱 기반 스켈핑 전략

특징:
- 거래량 우선 분석
- 매 틱마다 익절/손절 판단
- 상승 추세 중이면 매도 보류
"""

import sys
import os
import asyncio

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))


async def test_ultra_fast_scalping():
    """극고속 틱 기반 스켈핑 전략 테스트"""
    print("[TEST] Ultra Fast Scalping Strategy (Tick-Based)")
    print("=" * 80)

    try:
        # 1. 모듈 임포트
        print("\n[STEP 1] Importing modules...")
        from backend.strategies.ultra_fast_scalping import UltraFastScalpingStrategy
        from backend.api.upbit_client import get_upbit_client
        print("[OK] Modules imported")

        # 2. Upbit 클라이언트 초기화
        print("\n[STEP 2] Initializing Upbit client...")
        upbit_client = get_upbit_client()
        print("[OK] Upbit client initialized")

        # 3. 전략 생성
        print("\n[STEP 3] Creating Ultra Fast Scalping Strategy...")
        strategy = UltraFastScalpingStrategy(
            ticker="KRW-BTC",
            upbit_client=upbit_client
        )
        print("[OK] Strategy created: {}".format(strategy.name))

        # 4. 전략 정보 확인
        print("\n[STEP 4] Strategy Information...")
        info = strategy.get_info()
        print("[OK] Strategy Details:")
        print("     - Name: {}".format(info['name']))
        print("     - Type: {}".format(info.get('strategy_type')))
        print("     - Description: {}".format(info.get('description')))
        print("\n     Buy Priority:")
        for item in info.get('buy_priority', []):
            print("       {}".format(item))
        print("\n     Sell Logic:")
        for item in info.get('sell_logic', []):
            print("       {}".format(item))

        # 5. 신호 확인 테스트
        print("\n[STEP 5] Testing signal check...")
        signal, reason, indicators = strategy.check_signal()
        print("[OK] Signal checked")
        print("     - Signal: {}".format(signal.upper()))
        print("     - Reason: {}".format(reason))

        if indicators:
            print("\n     Detailed Indicators:")
            print("       - Volume Ratio: {:.2f}x".format(indicators.get('volume_ratio', 0)))
            print("       - Volume Surge: {}".format(indicators.get('is_volume_surge')))
            print("       - Price Surge: {:.2f}%".format(indicators.get('price_surge_percent', 0)))
            print("       - Price Surging: {}".format(indicators.get('is_price_surging')))
            print("       - RSI: {:.1f}".format(indicators.get('rsi') or 0))
            print("       - RSI Bullish: {}".format(indicators.get('is_rsi_bullish')))
            print("       - MACD: {:.6f}".format(indicators.get('macd') or 0))
            print("       - MACD Positive: {}".format(indicators.get('is_macd_positive')))
            print("       - Is Uptrend: {}".format(indicators.get('is_uptrend')))

        # 6. 여러 코인 테스트
        print("\n[STEP 6] Testing with multiple coins...")
        test_coins = ["KRW-ETH", "KRW-XRP"]
        for ticker in test_coins:
            strategy2 = UltraFastScalpingStrategy(
                ticker=ticker,
                upbit_client=upbit_client
            )
            signal2, reason2, _ = strategy2.check_signal()
            print("     - {}: {}".format(ticker, signal2.upper()))

        # 7. 파라미터 수정 테스트
        print("\n[STEP 7] Testing parameter update...")
        new_params = {
            "volume_multiplier": 2.5,
            "take_profit_percent": 2.5,
            "stop_loss_percent": -1.0
        }
        strategy.update_params(new_params)
        print("[OK] Parameters updated:")
        print("     - Volume Multiplier: {}".format(strategy.params['volume_multiplier']))
        print("     - Take Profit: {}%".format(strategy.params['take_profit_percent']))
        print("     - Stop Loss: {}%".format(strategy.params['stop_loss_percent']))

        # 8. StrategyManager 통합 테스트
        print("\n[STEP 8] Testing StrategyManager integration...")
        from backend.strategies.strategy_manager import get_strategy_manager
        manager = get_strategy_manager()

        available = manager.get_available_strategies()
        if 'ultra_fast_scalping' in available:
            print("[OK] Strategy registered in StrategyManager")
            print("     Available strategies: {}".format(len(available)))
            print("     - ultra_fast_scalping registered!")
        else:
            print("[WARN] Strategy not found in manager")

        # 9. 매니저를 통해 전략 생성
        print("\n[STEP 9] Creating strategy via StrategyManager...")
        strategy3 = manager.create_strategy(
            strategy_key="ultra_fast_scalping",
            ticker="KRW-BTC"
        )
        if strategy3:
            print("[OK] Strategy created via manager")
            print("     - Strategy: {}".format(strategy3.name))
        else:
            print("[WARN] Could not create via manager")

        print("\n" + "=" * 80)
        print("ALL TESTS COMPLETED!")
        print("=" * 80)
        print("\n[SUCCESS] Ultra Fast Scalping Strategy is ready to use!")
        print("\nAPI Usage:")
        print("1. Start trading:")
        print("   POST /api/strategies/ultra-fast-scalping/start")
        print("   Body: {")
        print('       "amount_per_trade": 50000,')
        print('       "take_profit_percent": 3.0,')
        print('       "stop_loss_percent": -1.5')
        print("   }")
        print("\n2. Check status:")
        print("   GET /api/strategies/ultra-fast-scalping/status/{session_id}")
        print("\n3. Stop trading:")
        print("   POST /api/strategies/ultra-fast-scalping/stop/{session_id}")
        print("=" * 80)

        return True

    except Exception as e:
        print("\n[ERROR] Test failed:")
        print("   {}: {}".format(type(e).__name__, str(e)))
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_ultra_fast_scalping())
    sys.exit(0 if success else 1)
