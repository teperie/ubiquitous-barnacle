"""
스캘핑 전략 자동 매매 스크립트

이 스크립트는 스캘핑 전략을 사용하여 자동으로 매매를 실행합니다.
- 30초마다 시그널 체크
- 매수/매도 신호 시 자동 실행
- 로그 기록
"""

import requests
import time
from datetime import datetime
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# 설정
API_URL = "http://localhost:8000"
STRATEGY_NAME = "scalping_KRW-BTC"
TICKER = "KRW-BTC"
TRADE_AMOUNT = 10000  # 매수 금액 (KRW) - 10,000원으로 설정 (테스트용)
CHECK_INTERVAL = 30  # 시그널 체크 간격 (초)

# 포지션 상태 추적
position_held = False
buy_price = 0


def check_signal():
    """전략 시그널 확인"""
    try:
        response = requests.get(f"{API_URL}/api/strategies/{STRATEGY_NAME}/signal")
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            logger.error(f"시그널 확인 실패: {response.status_code}")
            return None
    except Exception as e:
        logger.error(f"시그널 확인 오류: {e}")
        return None


def execute_buy():
    """매수 실행"""
    global position_held, buy_price
    try:
        response = requests.post(f"{API_URL}/api/trading/buy", json={
            "ticker": TICKER,
            "amount": TRADE_AMOUNT,
            "strategy_name": STRATEGY_NAME
        })

        if response.status_code == 200:
            data = response.json()
            position_held = True
            buy_price = data.get('price', 0)
            logger.info(f"✅ 매수 성공: {data}")
            print(f"\n{'='*60}")
            print(f"✅ 매수 체결!")
            print(f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"가격: {buy_price:,.0f} KRW")
            print(f"금액: {TRADE_AMOUNT:,.0f} KRW")
            print(f"{'='*60}\n")
            return True
        else:
            logger.error(f"매수 실패: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        logger.error(f"매수 오류: {e}")
        return False


def execute_sell():
    """매도 실행"""
    global position_held, buy_price
    try:
        response = requests.post(f"{API_URL}/api/trading/sell", json={
            "ticker": TICKER,
            "strategy_name": STRATEGY_NAME
        })

        if response.status_code == 200:
            data = response.json()
            sell_price = data.get('price', 0)
            profit = sell_price - buy_price if buy_price > 0 else 0
            profit_percent = (profit / buy_price * 100) if buy_price > 0 else 0

            position_held = False
            logger.info(f"✅ 매도 성공: {data}")
            print(f"\n{'='*60}")
            print(f"✅ 매도 체결!")
            print(f"시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"매수가: {buy_price:,.0f} KRW")
            print(f"매도가: {sell_price:,.0f} KRW")
            print(f"수익: {profit:+,.0f} KRW ({profit_percent:+.2f}%)")
            print(f"{'='*60}\n")
            buy_price = 0
            return True
        else:
            logger.error(f"매도 실패: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        logger.error(f"매도 오류: {e}")
        return False


def get_balance():
    """잔고 조회"""
    try:
        response = requests.get(f"{API_URL}/api/trading/balance")
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        logger.error(f"잔고 조회 오류: {e}")
        return None


def main():
    """메인 자동 매매 루프"""
    print(f"""
{'='*60}
🤖 스캘핑 전략 자동 매매 시작
{'='*60}
전략: {STRATEGY_NAME}
코인: {TICKER}
매수 금액: {TRADE_AMOUNT:,} KRW
체크 간격: {CHECK_INTERVAL}초

⚠️  주의사항:
- 현재 모의 거래 모드로 실행됩니다
- 실제 거래를 원하시면 .env에서 TRADING_MODE=real로 변경하세요
- Ctrl+C로 중지할 수 있습니다

시작 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
{'='*60}
""")

    logger.info("자동 매매 시작")

    iteration = 0
    try:
        while True:
            iteration += 1
            current_time = datetime.now().strftime('%H:%M:%S')

            # 시그널 확인
            signal_data = check_signal()

            if signal_data:
                signal = signal_data.get('signal')
                reason = signal_data.get('reason')
                indicators = signal_data.get('indicators', {})

                # 현재 상태 출력
                print(f"[{current_time}] #{iteration} | 시그널: {signal:5s} | RSI: {indicators.get('rsi', 0):.1f} | "
                      f"가격: {indicators.get('current_price', 0):,.0f} | 이유: {reason}")

                # 매수 신호 처리
                if signal == 'buy' and not position_held:
                    logger.info(f"매수 시그널 발생: {reason}")
                    execute_buy()

                # 매도 신호 처리
                elif signal == 'sell' and position_held:
                    logger.info(f"매도 시그널 발생: {reason}")
                    execute_sell()

                # 포지션 보유 중일 때 수익률 표시
                if position_held and buy_price > 0:
                    current_price = indicators.get('current_price', 0)
                    if current_price > 0:
                        profit_percent = (current_price - buy_price) / buy_price * 100
                        profit_status = "🟢" if profit_percent > 0 else "🔴"
                        print(f"         포지션 보유 중 {profit_status} | 매수가: {buy_price:,.0f} | "
                              f"현재가: {current_price:,.0f} | 수익률: {profit_percent:+.2f}%")

            # 10번마다 잔고 확인
            if iteration % 10 == 0:
                balance = get_balance()
                if balance:
                    print(f"\n{'─'*60}")
                    print(f"💰 현재 잔고")
                    print(f"KRW: {balance.get('krw', 0):,.0f}")
                    if TICKER.replace('KRW-', '') in balance:
                        coin = TICKER.replace('KRW-', '')
                        print(f"{coin}: {balance.get(coin, 0)}")
                    print(f"{'─'*60}\n")

            # 대기
            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print(f"\n\n{'='*60}")
        print("⏹️  사용자가 중지했습니다")
        print(f"종료 시간: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"총 실행 횟수: {iteration}회")

        # 최종 잔고 확인
        balance = get_balance()
        if balance:
            print(f"\n💰 최종 잔고:")
            print(f"KRW: {balance.get('krw', 0):,.0f}")
            if TICKER.replace('KRW-', '') in balance:
                coin = TICKER.replace('KRW-', '')
                print(f"{coin}: {balance.get(coin, 0)}")

        print(f"{'='*60}\n")
        logger.info("자동 매매 종료")

    except Exception as e:
        logger.error(f"예상치 못한 오류: {e}")
        print(f"\n❌ 오류 발생: {e}")


if __name__ == "__main__":
    main()
