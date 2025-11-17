"""
최근 n시간 내 매수 기회 진단

극고속 스켈핑 전략이 최근 몇 시간 내에 매수할 수 있었던 기회가 있는지
실시간 데이터로 분석하는 진단 도구
"""

import sys
import os
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from backend.api.upbit_client import get_upbit_client
from backend.strategies.ultra_fast_scalping import UltraFastScalpingStrategy
from backend.utils.logger import get_logger

logger = get_logger(__name__)


async def diagnose_recent_opportunities(hours: int = 9):
    """
    최근 n시간 내의 매수 기회 진단

    Args:
        hours: 진단할 시간 범위 (기본: 9시간)
    """
    print("\n" + "=" * 100)
    print(f"[DIAGNOSIS] Ultra Fast Scalping - Recent {hours} Hours Buy Opportunities")
    print("=" * 100)
    import sys
    import io
    if sys.stdout.encoding != 'utf-8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    try:
        # 1. Upbit 클라이언트 초기화
        print("\n[1] Upbit 클라이언트 초기화...")
        upbit_client = get_upbit_client()
        if not upbit_client:
            print("[ERROR] Upbit client 초기화 실패")
            return
        print("[OK] Upbit 클라이언트 초기화 완료")

        # 2. 전체 코인 목록 조회
        print("\n[2] 전체 코인 조회...")
        all_tickers = upbit_client.get_tickers()
        if not all_tickers:
            print("[ERROR] 코인 목록 조회 실패")
            return
        print(f"[OK] 총 {len(all_tickers)}개 코인 조회됨")

        # 3. 기본 설정 (2.5x 최적화 버전)
        amount_per_trade = 50000  # 기본 거래 금액
        strategy_params = {
            "volume_multiplier": 2.5,
            "take_profit_percent": 3.0,
            "stop_loss_percent": -1.5,
        }

        # 현재 잔고 확인
        current_balance = upbit_client.get_balance("KRW")
        min_required_balance = amount_per_trade * 0.5

        print(f"\n[3] 진단 파라미터 설정")
        print(f"   - Volume Multiplier: {strategy_params['volume_multiplier']}x")
        print(f"   - Take Profit: {strategy_params['take_profit_percent']}%")
        print(f"   - Stop Loss: {strategy_params['stop_loss_percent']}%")
        print(f"   - Amount Per Trade: {amount_per_trade:,.0f} KRW")
        print(f"   - 분석 범위: 최근 {hours}시간")
        print(f"\n   [BALANCE CHECK]")
        print(f"   - 현재 잔고: {current_balance:,.0f} KRW")
        print(f"   - 최소 필요: {min_required_balance:,.0f} KRW")
        if current_balance < min_required_balance:
            print(f"   - 상태: WARNING - 자금 부족 ({current_balance - min_required_balance:,.0f} KRW 부족)")
        else:
            print(f"   - 상태: OK - 거래 가능")

        # 4. 각 코인 분석
        print(f"\n[4] {len(all_tickers)}개 코인 분석 시작...")

        buy_opportunities = []
        analyzed = 0
        errors = 0

        for idx, ticker in enumerate(all_tickers):
            if (idx + 1) % 50 == 0:
                print(f"   진행: {idx + 1}/{len(all_tickers)} ({100 * (idx + 1) // len(all_tickers)}%)")

            try:
                # OHLCV 데이터 조회 (최근 시간 단위)
                # 1분 단위 + hours*60 개 = n시간 데이터
                count = hours * 60 + 10  # 여유 있게
                df = upbit_client.get_ohlcv(ticker, interval="minute1", count=count)

                if df is None or df.empty or len(df) < 20:
                    continue

                # 전략 생성
                strategy = UltraFastScalpingStrategy(
                    ticker=ticker,
                    upbit_client=upbit_client,
                    params=strategy_params
                )

                # 현재가 조회
                current_price = upbit_client.get_current_price(ticker)
                if not current_price:
                    continue

                # 신호 확인
                signal, reason, indicators = strategy.check_signal(df=df)

                if signal == "buy":
                    buy_opportunities.append({
                        "ticker": ticker,
                        "current_price": current_price,
                        "reason": reason,
                        "indicators": indicators,
                        "checked_at": datetime.now()
                    })

                analyzed += 1

            except Exception as e:
                errors += 1
                logger.debug(f"[SKIP] {ticker}: {str(e)}")
                continue

        # 5. 결과 출력
        print("\n" + "=" * 100)
        print(f"[RESULTS] Diagnosis Complete")
        print("=" * 100)
        print(f"Analyzed coins: {analyzed}")
        print(f"Errors: {errors}")
        print(f"Buy signals: {len(buy_opportunities)}\n")

        if buy_opportunities:
            print("[OK] Buy opportunities found!\n")
            for opp in buy_opportunities:
                print(f"[{opp['ticker']}]")
                print(f"  Current Price: {opp['current_price']:,.0f} KRW")
                print(f"  Signal: {opp['reason']}")

                indicators = opp['indicators']
                if indicators:
                    print(f"  Indicators:")
                    vol_ratio = indicators.get('volume_ratio', 0)
                    price_surge = indicators.get('price_surge_percent', 0)
                    rsi = indicators.get('rsi')
                    macd = indicators.get('macd')

                    print(f"    - Volume: {vol_ratio:.2f}x (required: 2.5x+)")
                    print(f"    - Price: +{price_surge:.2f}% (required: 1%+)")
                    rsi_str = f"{rsi:.1f}" if rsi else "N/A"
                    macd_str = f"{macd:.6f}" if macd else "N/A"
                    print(f"    - RSI: {rsi_str} (required: >40)")
                    print(f"    - MACD: {macd_str} (required: >0)")
                print()
        else:
            print("[RESULT] No buy opportunities in recent {} hours\n".format(hours))
            print("[Analysis]")
            print("   1. No coins with 2.5x volume surge")
            print("   2. Or no coins with 1%+ price surge")
            print("   3. Or no coins meeting RSI/MACD conditions")
            print("\n[Recommendations]")
            print("   - Try lowering volume_multiplier to 2.0")
            print("   - Run diagnosis again with longer time range")
            print("   - Market may have been quiet during this period")

        # 6. 조건별 통계
        print("\n" + "=" * 100)
        print("[STATISTICS] Condition-Based Analysis")
        print("=" * 100)

        # 각 조건을 만족하는 코인 수 계산
        volume_surge_count = 0
        price_surge_count = 0
        rsi_bullish_count = 0
        macd_positive_count = 0
        all_three_count = 0  # 3개 조건 모두 만족

        print(f"\n[INFO] Collecting detailed statistics...")

        for idx, ticker in enumerate(all_tickers):
            if (idx + 1) % 50 == 0:
                print(f"   Progress: {idx + 1}/{len(all_tickers)}")

            try:
                count = hours * 60 + 10
                df = upbit_client.get_ohlcv(ticker, interval="minute1", count=count)

                if df is None or df.empty or len(df) < 20:
                    continue

                strategy = UltraFastScalpingStrategy(
                    ticker=ticker,
                    upbit_client=upbit_client,
                    params=strategy_params
                )

                current_price = upbit_client.get_current_price(ticker)
                if not current_price:
                    continue

                indicators = strategy.calculate_indicators(df)

                if indicators.get('is_volume_surge'):
                    volume_surge_count += 1

                if indicators.get('is_price_surging'):
                    price_surge_count += 1

                if indicators.get('is_rsi_bullish'):
                    rsi_bullish_count += 1

                if indicators.get('is_macd_positive'):
                    macd_positive_count += 1

                # 3개 조건 (거래량 + 가격 + (RSI or MACD))
                vol_ok = indicators.get('is_volume_surge', False)
                price_ok = indicators.get('is_price_surging', False)
                momentum_ok = indicators.get('is_rsi_bullish') or indicators.get('is_macd_positive')

                if vol_ok and price_ok and momentum_ok:
                    all_three_count += 1

            except Exception as e:
                continue

        print(f"\nCondition fulfillment status:")
        print(f"  Volume 2.5x+: {volume_surge_count}/{analyzed} ({100*volume_surge_count//analyzed if analyzed else 0}%)")
        print(f"  Price 1%+: {price_surge_count}/{analyzed} ({100*price_surge_count//analyzed if analyzed else 0}%)")
        print(f"  RSI > 40: {rsi_bullish_count}/{analyzed} ({100*rsi_bullish_count//analyzed if analyzed else 0}%)")
        print(f"  MACD > 0: {macd_positive_count}/{analyzed} ({100*macd_positive_count//analyzed if analyzed else 0}%)")
        print(f"  All 3 conditions met: {all_three_count}/{analyzed} ({100*all_three_count//analyzed if analyzed else 0}%)")

        print("\n" + "=" * 100)

        return buy_opportunities

    except Exception as e:
        print(f"\n[ERROR] 진단 실패: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


async def main():
    """메인 함수"""
    # 사용자 입력으로 시간 설정
    try:
        hours_input = input("\n진단할 시간 범위를 입력하세요 (기본: 9시간): ").strip()
        hours = int(hours_input) if hours_input else 9
    except ValueError:
        hours = 9

    opportunities = await diagnose_recent_opportunities(hours)

    if opportunities:
        print(f"\n✅ 총 {len(opportunities)}개의 매수 기회를 찾았습니다!")
    else:
        print("\n❌ 매수 기회를 찾지 못했습니다.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[CANCELLED] Diagnosis cancelled by user")
    except Exception as e:
        print(f"\n[ERROR] {str(e)}")
