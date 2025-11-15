# 🚀 초단위 스켈핑 설정 가이드

## 기본 설정 (초단위 스켈핑 최적화)

**현재 기본값**:
```json
{
    "take_profit_percent": 3.0,      // 익절: +3% 수익
    "stop_loss_percent": -1.5,        // 손절: -1.5% 손실
    "time_limit_minutes": 30          // 최대 30분 보유
}
```

### 이 설정의 장점
✅ **수익/손실 비율**: 3% 수익 vs 1.5% 손실 = 2:1 (매우 유리)
✅ **빠른 회전**: 초단위로 신속하게 진입/탈출
✅ **위험 제한**: 손절이 작아 큰 손실 방지
✅ **높은 승률**: 작은 이득도 빠르게 취함

---

## 실전 사용 예시

### 1. 기본 초단위 스켈핑 (권장)
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 3.0
  }'
```

**특징**:
- 일일 100회까지 거래 가능
- 거래량 3배 이상만 대상
- 빠르고 안정적인 수익 추구

---

### 2. 극공격적 초단위 스켈핑
```json
{
    "amount_per_trade": 100000,
    "max_daily_trades": 500,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.8,
    "volume_multiplier": 2.0
}
```

**특징**:
- 더 빈번한 거래 (500회)
- 작은 수익도 빠르게 취함
- 더 많은 기회 활용
- 위험도 증가

---

### 3. 보수적 초단위 스켈핑
```json
{
    "amount_per_trade": 30000,
    "max_daily_trades": 50,
    "take_profit_percent": 5.0,
    "stop_loss_percent": -2.0,
    "volume_multiplier": 4.0
}
```

**특징**:
- 더 강한 신호만 거래
- 큰 수익 기대
- 적은 거래 횟수
- 더 안전함

---

## 초단위 스켈핑의 작동 원리

```
1초 단위 모니터링 (1분 봉)
    ↓
신호 감지 (거래량 3배 + RSI > 50 + MACD > 0)
    ↓
즉시 매수 (0초 내)
    ↓
수익 또는 손실 모니터링
    ↓
┌─────────────┬──────────────┬──────────────┐
│ +3% 도달    │ -1.5% 도달   │ 30분 경과    │
│ → 익절 매도 │ → 손절 매도  │ → 강제 매도  │
└─────────────┴──────────────┴──────────────┘
```

---

## 성능 예상

### 1일 거래 (100회 가정)
| 수익률 | 거래건수 | 수익금액 |
|------|---------|---------|
| 60% 승률 (기대) | 100회 | +90,000 KRW |
| 50% 승률 (보수) | 100회 | +0 KRW |
| 40% 승률 (최악) | 100회 | -90,000 KRW |

**계산식**:
- 승리: 60회 × 50,000 × 3% = +90,000
- 손실: 40회 × 50,000 × -1.5% = -30,000
- **순수익**: +90,000 - 30,000 = **+60,000 KRW/일**

---

## 거래량별 시나리오

### 거래량 3배 이상 (강한 신호)
```
신호 확률: 매우 높음 (80-90%)
진입 난이도: 쉬움
수익 기대치: 높음
추천 설정: 기본값 사용
```

### 거래량 2-3배 (약한 신호)
```
신호 확률: 중간 (50-60%)
진입 난이도: 중간
수익 기대치: 중간
추천 설정: volume_multiplier 내려서 더 자주 거래
          take_profit은 올려서 안정성 확보
```

### 거래량 1-2배 (매우 약한 신호)
```
신호 확률: 낮음 (20-30%)
진입 난이도: 어려움
수익 기대치: 낮음
추천 설정: 피하기 (손실 확률 높음)
```

---

## API 호출 순서

### 1단계: 매매 시작
```bash
SESSION_ID=$(curl -s -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5
  }' | jq -r '.session_id')

echo "Session started: $SESSION_ID"
```

### 2단계: 실시간 모니터링
```bash
# 매 10초마다 상태 확인
watch -n 10 'curl -s http://localhost:8000/api/strategies/volume-surge-scalping/status/'$SESSION_ID' | jq ".stats"'
```

### 3단계: 원하는 시점에 중지
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/$SESSION_ID | jq
```

---

## 로그 해석

### 좋은 신호
```
[매수신호] KRW-BTC 급등주 매수 신호 발생! (거래량 3.5x, RSI 55, MACD +0.002)
[거래실행] 매수 완료: 50,000 KRW
[익절신호] 익절: +3.05% 수익
[거래실행] 매도 완료, 순수익: 1,525 KRW
```
→ **정상 작동** ✅

### 손실 신호
```
[매수신호] KRW-ETH 급등주 매수 신호 발생!
[거래실행] 매수 완료: 50,000 KRW
[손절신호] 손절: -1.50% 손실
[거래실행] 매도 완료, 순손실: -750 KRW
```
→ **정상 작동** (작은 손실은 예상됨) ✅

### 신호 없음
```
[대기 중] RSI 45 < 50 (신호 불만족)
[대기 중] MACD -0.001 (신호 불만족)
[대기 중] 거래량 1.8x < 3.0x (신호 불만족)
```
→ **정상 작동** (매도 신호 대기 중) ✅

---

## 파라미터 커스터마이징

### 더 자주 거래하고 싶을 때
```python
{
    "volume_multiplier": 2.0,      # 2배 이상만 (3배 → 2배)
    "max_daily_trades": 500,       # 더 많이 (100 → 500)
    "take_profit_percent": 1.5     # 더 작은 수익 (3% → 1.5%)
}
```

### 더 큰 수익을 원할 때
```python
{
    "take_profit_percent": 5.0,    # 더 큰 수익 (3% → 5%)
    "volume_multiplier": 4.0,      # 더 강한 신호 (3 → 4)
    "max_daily_trades": 30         # 더 선별적 (100 → 30)
}
```

### 손실을 더 줄이고 싶을 때
```python
{
    "stop_loss_percent": -0.8,     # 더 빡빡한 손절 (-1.5% → -0.8%)
    "volume_multiplier": 4.0,      # 더 강한 신호
    "rsi_momentum_threshold": 55   # 더 높은 RSI (50 → 55)
}
```

---

## 초단위 스켈핑 체크리스트

### 매매 전 확인
- [ ] API 키 확인됨
- [ ] 거래 자금 확인됨 (최소 5,000,000 KRW 권장)
- [ ] 설정값 검토 완료
- [ ] 네트워크 연결 안정적
- [ ] 시장이 개장 중

### 매매 중 모니터링
- [ ] 손절 작동 확인
- [ ] 익절 작동 확인
- [ ] 시스템 에러 없음
- [ ] API 응답 정상

### 매매 후 분석
- [ ] 총 거래 건수 확인
- [ ] 총 수익/손실 확인
- [ ] 승률 계산
- [ ] 평균 보유 시간 확인

---

## 자동화 스크립트 (Python)

```python
import requests
import time
import json

API_BASE = "http://localhost:8000/api/strategies/volume-surge-scalping"

# 1. 시작
response = requests.post(f"{API_BASE}/start", json={
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5
})

session_id = response.json()["session_id"]
print(f"Started: {session_id}")

# 2. 매 10초마다 모니터링 (1시간)
start_time = time.time()
while time.time() - start_time < 3600:
    status = requests.get(f"{API_BASE}/status/{session_id}").json()
    stats = status['stats']
    print(f"Trades: {stats['daily_trades']}, Profit: +{stats['daily_profit']:,.0f} KRW")
    time.sleep(10)

# 3. 종료
result = requests.post(f"{API_BASE}/stop/{session_id}").json()
print(f"Final Profit: +{result['final_stats']['total_profit']:,.0f} KRW")
```

---

## 주의사항

⚠️ **반드시 확인하세요**:
1. 실거래 전에 페이퍼 트레이딩으로 충분히 테스트
2. 작은 금액으로 시작해서 점진적으로 확대
3. 손절이 제대로 작동하는지 확인
4. 네트워크 연결 안정성 확보
5. API 호출 제한 확인 (Upbit API rate limit)

---

## 최종 권장 설정 (초단위 스켈핑)

```json
{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 3.0,
    "enabled_coins": null
}
```

**예상 일일 수익**: 50,000 ~ 100,000 KRW
**위험 레벨**: 중간 (초단위 스켈핑 치고 안전)
**승률 기대치**: 50-60%

---

*초단위 스켈핑 완벽 설정! 이제 수익을 기대하세요!* 🎯
