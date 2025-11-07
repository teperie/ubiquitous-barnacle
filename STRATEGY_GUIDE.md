# 실전 매매 전략 가이드

업비트 자동 거래 프로그램의 실전 매매 전략 사용 가이드입니다.

## 🎯 구현된 실전 전략

### 1. 스캘핑 전략 (Scalping)
**특징**: 단기 매매, 빠른 진입/청산
**수익 목표**: 1-2%
**추천 코인**: 변동성 높은 코인 (BTC, ETH)

#### 매수 조건
- RSI < 30 (과매도)
- 거래량이 평균의 1.5배 이상
- 현재가가 5분봉 저점 근처

#### 매도 조건
- 익절: +1.5%
- 손절: -0.5%

#### 파라미터
```json
{
  "rsi_period": 14,
  "rsi_oversold": 30,
  "volume_multiplier": 1.5,
  "take_profit_percent": 1.5,
  "stop_loss_percent": -0.5
}
```

#### 사용 방법
```bash
# Python으로 직접 테스트
python -c "
from backend.strategies.real_strategies import ScalpingStrategy
from backend.api.upbit_client import get_upbit_client

client = get_upbit_client()
strategy = ScalpingStrategy('KRW-BTC', upbit_client=client)

signal, reason, indicators = strategy.check_signal()
print(f'시그널: {signal}')
print(f'이유: {reason}')
print(f'지표: {indicators}')
"
```

#### 웹 UI로 추가하기
1. 대시보드에서 "전략 관리" 탭
2. "➕ 전략 추가" 클릭
3. 설정:
   - 전략 유형: `scalping`
   - 코인: `KRW-BTC`
   - 파라미터: `{"take_profit_percent": 2.0, "stop_loss_percent": -0.5}`

---

### 2. 추세 추종 전략 (Trend Following)
**특징**: 중장기 추세 포착
**수익 목표**: 5-10%
**추천 코인**: 메이저 코인 (BTC, ETH)

#### 매수 조건
- 골든크로스 (10일선이 30일선 상향 돌파)
- MACD > 0 (상승 모멘텀)
- ADX > 25 (강한 추세)

#### 매도 조건
- 데드크로스 발생
- 익절: +5%
- 손절: -3%

#### 파라미터
```json
{
  "fast_ma": 10,
  "slow_ma": 30,
  "macd_fast": 12,
  "macd_slow": 26,
  "macd_signal": 9,
  "adx_period": 14,
  "adx_threshold": 25,
  "take_profit_percent": 5.0,
  "stop_loss_percent": -3.0
}
```

#### 사용 방법
```bash
# Python으로 직접 테스트
python -c "
from backend.strategies.real_strategies import TrendFollowingStrategy
from backend.api.upbit_client import get_upbit_client

client = get_upbit_client()
strategy = TrendFollowingStrategy('KRW-ETH', upbit_client=client)

signal, reason, indicators = strategy.check_signal()
print(f'시그널: {signal}')
print(f'이유: {reason}')
"
```

#### 웹 UI로 추가하기
1. 대시보드에서 "전략 관리" 탭
2. "➕ 전략 추가" 클릭
3. 설정:
   - 전략 유형: `trend_following`
   - 코인: `KRW-ETH`
   - 파라미터: `{"fast_ma": 10, "slow_ma": 30, "take_profit_percent": 7.0}`

---

### 3. 돌파 매매 전략 (Breakout)
**특징**: 저항선 돌파 시 진입
**수익 목표**: 7-15%
**추천 코인**: 모든 코인

#### 매수 조건
- 20일 최고가 돌파
- 거래량이 평균의 2배 이상
- RSI < 70 (과매수 아님)

#### 매도 조건
- 20일 최저가 하향 돌파
- 익절: +7%
- 손절: -3%

#### 파라미터
```json
{
  "breakout_period": 20,
  "volume_multiplier": 2.0,
  "rsi_period": 14,
  "rsi_overbought": 70,
  "take_profit_percent": 7.0,
  "stop_loss_percent": -3.0
}
```

#### 사용 방법
```bash
# Python으로 직접 테스트
python -c "
from backend.strategies.real_strategies import BreakoutStrategy
from backend.api.upbit_client import get_upbit_client

client = get_upbit_client()
strategy = BreakoutStrategy('KRW-XRP', upbit_client=client)

signal, reason, indicators = strategy.check_signal()
print(f'시그널: {signal}')
print(f'이유: {reason}')
"
```

#### 웹 UI로 추가하기
1. 대시보드에서 "전략 관리" 탭
2. "➕ 전략 추가" 클릭
3. 설정:
   - 전략 유형: `breakout`
   - 코인: `KRW-XRP`
   - 파라미터: `{"breakout_period": 20, "take_profit_percent": 10.0}`

---

## 📊 전략 비교

| 전략 | 수익률 | 리스크 | 거래빈도 | 추천 시장 |
|------|--------|--------|----------|-----------|
| 스캘핑 | 1-2% | 낮음 | 매우 높음 | 변동성 큰 시장 |
| 추세 추종 | 5-10% | 중간 | 낮음 | 트렌드 명확한 시장 |
| 돌파 매매 | 7-15% | 중간-높음 | 중간 | 박스권 돌파 시 |

---

## 🔧 전략 사용 방법

### 방법 1: 웹 UI 사용 (추천)

1. **서버 실행**
   ```bash
   python main.py
   ```

2. **브라우저에서 dashboard.html 열기**
   ```
   frontend/dashboard.html
   ```

3. **전략 추가**
   - "전략 관리" 탭 클릭
   - "➕ 전략 추가" 버튼
   - 전략 선택 및 파라미터 입력

4. **시그널 확인**
   - 각 전략의 "시그널 확인" 버튼 클릭
   - 매수/매도 신호 확인

5. **자동 거래 실행**
   - 전략이 매수 신호를 발생시키면
   - "수동 거래" 탭에서 매수 실행
   - 또는 자동 실행 설정

### 방법 2: API 사용

```bash
# 1. 전략 생성
curl -X POST http://localhost:8000/api/strategies/create \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_key": "scalping",
    "ticker": "KRW-BTC",
    "params": {"take_profit_percent": 2.0}
  }'

# 2. 시그널 확인
curl http://localhost:8000/api/strategies/scalping_KRW-BTC/signal

# 3. 매수 (시그널이 buy일 때)
curl -X POST http://localhost:8000/api/trading/buy \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "KRW-BTC",
    "amount": 10000,
    "strategy_name": "scalping"
  }'
```

### 방법 3: Python 스크립트

```python
import requests
import time

API_URL = "http://localhost:8000"

# 전략 생성
response = requests.post(f"{API_URL}/api/strategies/create", json={
    "strategy_key": "scalping",
    "ticker": "KRW-BTC",
    "params": {"take_profit_percent": 2.0}
})

strategy_name = "scalping_KRW-BTC"

# 무한 루프로 시그널 확인
while True:
    # 시그널 확인
    response = requests.get(f"{API_URL}/api/strategies/{strategy_name}/signal")
    data = response.json()

    signal = data.get('signal')
    reason = data.get('reason')

    print(f"시그널: {signal}, 이유: {reason}")

    # 매수 시그널
    if signal == 'buy':
        response = requests.post(f"{API_URL}/api/trading/buy", json={
            "ticker": "KRW-BTC",
            "amount": 10000,
            "strategy_name": "scalping"
        })
        print("매수 실행:", response.json())

    # 매도 시그널
    elif signal == 'sell':
        response = requests.post(f"{API_URL}/api/trading/sell", json={
            "ticker": "KRW-BTC",
            "strategy_name": "scalping"
        })
        print("매도 실행:", response.json())

    # 60초 대기
    time.sleep(60)
```

---

## 📈 백테스팅

전략을 실전에 사용하기 전에 반드시 백테스팅을 실행하세요!

### 웹 UI에서 백테스팅

1. "백테스팅" 탭 클릭
2. 전략 선택
3. 시작/종료 날짜 설정
4. "백테스트 실행" 클릭

### API로 백테스팅

```bash
curl -X POST http://localhost:8000/api/backtest/run \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_name": "scalping_KRW-BTC",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }'
```

---

## ⚠️ 주의사항

### 1. 모의 거래로 테스트
```bash
# .env 파일에서
TRADING_MODE=simulation
```

### 2. 소액으로 시작
실전 거래 시 처음에는 최소 금액으로 시작하세요.

### 3. 손절매 설정 필수
모든 전략에 손절매가 설정되어 있지만, 추가 안전장치를 권장합니다.

### 4. 거래소 수수료 고려
업비트 거래 수수료: 0.05%
전략 파라미터 설정 시 수수료를 고려하세요.

### 5. 시장 상황 확인
- 급등/급락장: 스캘핑 전략
- 상승 추세: 추세 추종 전략
- 박스권: 돌파 매매 전략

### 6. 여러 전략 동시 운영 가능
서로 다른 코인에 다른 전략을 적용할 수 있습니다.

---

## 🔍 전략 모니터링

### 실시간 모니터링
- 웹 대시보드에서 실시간 확인
- WebSocket으로 알림 수신

### 로그 확인
```bash
tail -f data/logs/trading.log
```

### 거래 내역
- 대시보드 "최근 거래" 확인
- 또는 API: `GET /api/trading/trades`

---

## 🎓 전략 최적화 팁

### 1. 파라미터 튜닝
백테스팅으로 최적의 파라미터를 찾으세요.

### 2. 다양한 시간대 테스트
24시간 거래 가능하므로 시간대별 특성을 파악하세요.

### 3. 여러 코인 비교
같은 전략도 코인마다 성과가 다릅니다.

### 4. 시장 상황에 따른 전환
불안정한 시장: 스캘핑
안정적인 상승장: 추세 추종

---

## 💡 추가 전략 개발

직접 전략을 만들고 싶다면:

1. `backend/strategies/custom_template.py` 복사
2. `should_buy()`, `should_sell()` 메서드 구현
3. `strategy_manager.py`에 등록

---

## 📞 문제 해결

### 전략이 실행되지 않음
- 서버 실행 상태 확인
- API 키 설정 확인
- 로그 파일 확인

### 시그널이 발생하지 않음
- 지표 계산에 필요한 데이터가 충분한지 확인
- 파라미터가 너무 엄격하지 않은지 확인

### 백테스팅 오류
- 날짜 범위가 적절한지 확인
- 데이터가 충분한지 확인

---

**성공적인 거래를 기원합니다! 📈**
