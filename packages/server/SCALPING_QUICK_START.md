# ⚡ 초단위 스켈핑 - 빠른 시작 가이드

## 현재 설정
✅ **익절**: +3%
✅ **손절**: -1.5%
✅ **최대 보유**: 30분
✅ **수익/손실 비율**: 2:1 (유리)

---

## 1️⃣ API로 즉시 시작

### 기본 설정 (권장)
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5
  }'
```

**응답 예시**:
```json
{
    "success": true,
    "session_id": "a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6",
    "status": "running",
    "config": {
        "amount_per_trade": 50000,
        "take_profit": "3.0%",
        "stop_loss": "-1.5%"
    }
}
```

---

## 2️⃣ 실시간 모니터링

### 상태 조회
```bash
curl http://localhost:8000/api/strategies/volume-surge-scalping/status/a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6
```

**응답 예시**:
```json
{
    "success": true,
    "status": "running",
    "stats": {
        "daily_trades": 5,
        "daily_profit": 7625.0,
        "daily_loss": -1500.0
    },
    "active_positions": ["KRW-BTC", "KRW-ETH"]
}
```

### 매 10초마다 모니터링 (Linux/Mac)
```bash
SESSION_ID="a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6"
watch -n 10 "curl -s http://localhost:8000/api/strategies/volume-surge-scalping/status/$SESSION_ID | jq '.stats'"
```

---

## 3️⃣ 거래 중지

```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6
```

**응답 예시**:
```json
{
    "success": true,
    "status": "stopped",
    "final_stats": {
        "total_trades": 15,
        "total_profit": 22875.0,
        "total_loss": -4500.0
    }
}
```

---

## 🎯 실전 시나리오

### 시나리오 1: 1시간만 거래
```bash
# 1시간 자동거래 설정
SESSION=$(curl -s -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -d '{"amount_per_trade":50000}' | jq -r '.session_id')

# 1시간 대기
sleep 3600

# 종료
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/$SESSION
```

### 시나리오 2: 특정 코인만 거래
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "enabled_coins": ["KRW-BTC", "KRW-ETH"],
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5
  }'
```

### 시나리오 3: 극공격적 거래 (고수용)
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 100000,
    "max_daily_trades": 500,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.8,
    "volume_multiplier": 2.0
  }'
```

---

## 📊 예상 일일 수익

**기본 설정 기준** (50,000 KRW × 100거래)

| 승률 | 일일 거래 | 기대 수익 |
|------|---------|---------|
| 60% | 100건 | +60,000 KRW |
| 55% | 100건 | +22,500 KRW |
| 50% | 100건 | 손익분기점 |
| 45% | 100건 | -22,500 KRW |

**계산식**:
```
승률 60% × 100거래 = 60승 40패
- 이득: 60승 × (50,000 × 3%) = +90,000
- 손실: 40패 × (50,000 × -1.5%) = -30,000
- 순이익: +60,000 KRW
```

---

## 🔄 거래 사이클

```
대기 중 (RSI < 50)
    ↓
신호 감지 (거래량 3배 + RSI > 50 + MACD > 0)
    ↓
즉시 매수 (50,000 KRW)
    ↓
┌─────────────┬──────────────┐
│ 수익 +3%    │ 손실 -1.5%   │
│ → 51,500 KRW│ → 49,250 KRW │
└──────┬──────┴──────┬───────┘
       └──────┬──────┘
              ↓
        포지션 종료
              ↓
        다음 신호 대기
```

---

## 💡 팁 & 트릭

### Tip 1: 자동 모니터링 스크립트
```bash
# 1시간마다 자동으로 상태 저장
SESSION="your-session-id"
while true; do
  curl -s http://localhost:8000/api/strategies/volume-surge-scalping/status/$SESSION | \
    jq '.stats' >> scalping_log.json
  sleep 3600
done
```

### Tip 2: 대량 거래로 확대
```bash
# 처음엔 50,000 KRW로 테스트
# 안정적으로 수익 나면 100,000으로 확대
# 성공률 높으면 200,000으로 증액
```

### Tip 3: 성공 패턴 기록
```bash
# 수익 나는 패턴 메모
# - 어떤 시간대에 수익이 많은가?
# - 어떤 코인에서 수익이 많은가?
# - 어떤 거래량에서 승률이 높은가?
```

---

## ⚠️ 주의사항

### 필수 확인 사항
- [ ] API 키가 올바르게 설정됨
- [ ] 충분한 거래 자금 보유 (최소 5,000,000 KRW)
- [ ] 네트워크 연결 안정
- [ ] 손절이 제대로 작동하는지 확인
- [ ] 실거래 전 페이퍼 트레이딩 완료

### 거래 중 체크리스트
- [ ] 매 시간마다 수익 확인
- [ ] 에러 없음 확인
- [ ] 손절/익절 정상 작동 확인
- [ ] 포지션이 쌓이지 않도록 확인

---

## 🚨 문제 해결

### Q: 신호가 나오지 않음
**A**: 현재 시장에서 거래량 3배 이상인 코인이 없을 수 있습니다.
- `volume_multiplier`를 2.0으로 낮춰보세요
- 다른 시간대에 시도하세요

### Q: 손실이 많음
**A**: 승률을 높이려면:
- `volume_multiplier`를 4.0으로 높이세요 (더 강한 신호만)
- `rsi_momentum_threshold`를 55로 올리세요
- 변동성 낮은 시간대 피하세요

### Q: 거래가 너무 적음
**A**: 거래를 늘리려면:
- `volume_multiplier`를 2.0으로 낮추세요
- `max_daily_trades`를 500으로 올리세요
- `take_profit_percent`를 2.0으로 낮춰서 더 빨리 나오세요

---

## 📱 Python 자동화

```python
import requests
import time
from datetime import datetime

API = "http://localhost:8000/api/strategies/volume-surge-scalping"

# 매매 시작
print("[시작] 초단위 스켈핑 매매 시작...")
session = requests.post(f"{API}/start", json={
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5
}).json()

session_id = session['session_id']
print(f"세션 ID: {session_id}")

# 1시간 동안 모니터링
start = time.time()
while time.time() - start < 3600:
    status = requests.get(f"{API}/status/{session_id}").json()
    stats = status['stats']

    now = datetime.now().strftime("%H:%M:%S")
    profit = stats['daily_profit']
    trades = stats['daily_trades']

    print(f"[{now}] 거래: {trades}건, 수익: {profit:+,.0f} KRW")
    time.sleep(60)  # 1분마다 확인

# 종료
result = requests.post(f"{API}/stop/{session_id}").json()
final = result['final_stats']['total_profit']
print(f"[완료] 최종 수익: {final:+,.0f} KRW")
```

---

## 최종 체크리스트

- [ ] 기본 설정으로 API 호출 테스트
- [ ] 상태 조회 API 테스트
- [ ] 매매 중지 API 테스트
- [ ] 1시간 테스트 거래 실행
- [ ] 수익/손실 확인
- [ ] 로그 분석
- [ ] 본거래 결정

---

## 시작 명령어 (한 줄)

```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start -H "Content-Type: application/json" -d '{"amount_per_trade":50000,"take_profit_percent":3.0,"stop_loss_percent":-1.5}'
```

---

**준비 완료! 이제 수익을 시작하세요!** 🚀
