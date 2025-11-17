# 🚀 극고속 틱 기반 스켈핑 전략 (Ultra-Fast Scalping)

## 개요

초 단위로 거래량을 우선으로 급등 코인을 분석하고, 매 틱마다 익절/손절을 판단하며, 상승 추세가 지속되면 매도를 보류하는 최적화된 스켈핑 전략입니다.

---

## 핵심 특징

### 1️⃣ 거래량 우선 분석 (Volume First)
- 거래량이 평균의 **2.5배 이상**인 코인만 대상 (최적화: 3.0→2.5)
- 급등 감지를 위한 **필수 조건**
- 다른 모든 지표보다 우선순위 1번

```
조건: 현재 거래량 >= 평균 거래량 × 2.5
```

### 2️⃣ 매 틱마다 익절/손절 판단
- 매수 후 매 1분마다 수익률 체크
- 손절: -1.5% 도달 시 **즉시 매도** (무조건)
- 익절: +3% 도달 시 상황 판단

### 3️⃣ 상승 추세 중 매도 보류 (Uptrend Hold)
```
상승 추세 판단:
- RSI > 45 AND
- MACD > 0

조건 만족 → 매도 신호 무시하고 계속 보유
조건 불만족 → 익절 신호 실행
```

### 4️⃣ 초단위 거래 최적화
- 1분 단위로 신호 확인
- 수초 ~ 수분 단위의 빠른 진입/탈출
- 여러 거래 기회 활용

---

## 매수 우선순위

```
┌─────────────────────────────────────┐
│ 우선순위 1: 거래량 급증 (REQUIRED) │ ← 반드시 만족해야 함
│  └─ 거래량 2.5배 이상 (최적화)      │
├─────────────────────────────────────┤
│ 우선순위 2: 가격 상승                │ ← 3개 조건 모두 만족
│  └─ 최근 저점 대비 1% 상승          │    할 때만 매수
├─────────────────────────────────────┤
│ 우선순위 3: RSI 모멘텀              │
│  └─ RSI > 50                        │
├─────────────────────────────────────┤
│ 우선순위 4: MACD 양수               │
│  └─ MACD > 0                        │
└─────────────────────────────────────┘
```

---

## 매도 로직 (Decision Tree)

```
손절 체크 (-1.5%)
    │
    ├─ YES → 즉시 매도 (STOP LOSS)
    │
    └─ NO
        │
        익절 체크 (+3%)
            │
            ├─ YES → 상승 추세 확인
            │           │
            │           ├─ 상승 추세 O → 매도 보류 (HOLD & WAIT)
            │           └─ 상승 추세 X → 매도 (TAKE PROFIT)
            │
            └─ NO → 시간 제한 확인 (30분)
                        │
                        ├─ 초과 → 강제 매도
                        └─ 미초과 → 계속 보유 (HOLD)
```

---

## 실제 거래 시나리오

### 시나리오 1: 손절 (STOP LOSS)
```
매수가: 144,700,000 KRW
현재가: 142,530,000 KRW
수익률: -1.5%

결과: 즉시 매도 (손실: -720,000 KRW)
```

### 시나리오 2: 익절 (상승 추세 종료)
```
매수가: 144,700,000 KRW
현재가: 148,800,000 KRW
수익률: +3.0%
RSI: 35 (< 45)
MACD: -0.002 (< 0)

상승 추세 종료 → 매도
결과: 매도 (수익: +1,500,000 KRW)
```

### 시나리오 3: 매도 보류 (상승 추세 진행중)
```
매수가: 144,700,000 KRW
현재가: 148,840,000 KRW
수익률: +3.0%
RSI: 58 (> 45)
MACD: 0.005 (> 0)

상승 추세 지속 → 매도 보류 (계속 보유)

다음 틱에서 재판단...
현재가: 150,600,000 KRW (계속 상승!)
수익률: +4.0%

최종 매도가: 150,000,000 KRW
최종 수익: +2,750,000 KRW
```

---

## API 사용법

### 1. 시작

```bash
curl -X POST http://localhost:8000/api/strategies/ultra-fast-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 3.0
  }'
```

**응답**:
```json
{
    "success": true,
    "session_id": "abc-123-def-456",
    "status": "running",
    "strategy_details": {
        "buy_priority": [
            "1. Volume surge (3x+) - REQUIRED",
            "2. Price surge (+1%)",
            "3. RSI bullish (>50)",
            "4. MACD positive (>0)"
        ],
        "sell_logic": [
            "Stop loss: -1.5% (immediate)",
            "Take profit: +3.0% (hold if uptrend)",
            "Uptrend hold: Keep position if trend active",
            "Time limit: 30 minutes maximum"
        ]
    }
}
```

### 2. 상태 조회

```bash
curl http://localhost:8000/api/strategies/ultra-fast-scalping/status/abc-123-def-456
```

**응답**:
```json
{
    "success": true,
    "status": "running",
    "stats": {
        "total_trades": 5,
        "total_profit": 7500,
        "daily_trades": 5,
        "daily_profit": 7500
    },
    "active_positions": ["KRW-BTC"]
}
```

### 3. 중지

```bash
curl -X POST http://localhost:8000/api/strategies/ultra-fast-scalping/stop/abc-123-def-456
```

---

## 파라미터 설정

| 파라미터 | 기본값 | 범위 | 설명 |
|---------|--------|------|------|
| `amount_per_trade` | 50,000 | 10,000+ | 한 번 거래당 금액 |
| `max_daily_trades` | 100 | 1-1000 | 일일 최대 거래 수 |
| `take_profit_percent` | 3.0 | 0.5-10 | 익절 목표 % |
| `stop_loss_percent` | -1.5 | -10 ~ -0.1 | 손절 한도 % |
| `volume_multiplier` | 2.5 | 1.5-10 | 거래량 배수 (최적화: 3.0→2.5) |

---

## 거래 전략별 설정

### 공격적 (Aggressive)
```json
{
    "amount_per_trade": 100000,
    "max_daily_trades": 500,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.8,
    "volume_multiplier": 2.0
}
```
- 작은 수익도 빠르게 취함
- 높은 빈도의 거래
- 위험도 높음

### 균형잡힌 (Balanced) - ⭐ 현재 기본값
```json
{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 2.5
}
```
- 중간 수익, 중간 빈도
- 권장 설정 (최적화됨)

### 보수적 (Conservative)
```json
{
    "amount_per_trade": 30000,
    "max_daily_trades": 50,
    "take_profit_percent": 5.0,
    "stop_loss_percent": -2.0,
    "volume_multiplier": 4.0
}
```
- 강한 신호만 거래
- 낮은 빈도, 높은 정확도
- 위험도 낮음

---

## 성능 예상

### 일일 거래 (100회 기준)

| 승률 | 거래건수 | 예상 수익 |
|-----|---------|---------|
| 60% | 100 | +60,000 KRW |
| 55% | 100 | +22,500 KRW |
| 50% | 100 | 손익분기점 |
| 45% | 100 | -22,500 KRW |

**계산식**:
- 승리: 60회 × 50,000 × 3% = 90,000
- 손실: 40회 × 50,000 × -1.5% = -30,000
- **순이익**: 90,000 - 30,000 = **60,000 KRW**

---

## 실시간 로그 예시

```
[PRICE SURGE] [KRW-BTC] +1.27%
[VOLUME SURGE DETECTED] [KRW-BTC] 3.5x
[RSI BULLISH] [KRW-BTC] 52.3
[MACD POSITIVE] [KRW-BTC] 0.002
[BUY SIGNAL] [KRW-BTC] 모든 조건 만족!

매수: 50,000 KRW @ 144,700,000 KRW

[HOLDING] [KRW-BTC] +1.50% | Uptrend=Yes | RSI=55.2 | Ticks=1
[HOLDING] [KRW-BTC] +2.20% | Uptrend=Yes | RSI=57.1 | Ticks=2
[HOLDING] [KRW-BTC] +2.90% | Uptrend=Yes | RSI=58.0 | Ticks=3
[HOLDING] [KRW-BTC] +3.05% | Uptrend=No | RSI=40.2 | Ticks=4

[TAKE PROFIT] [KRW-BTC] +3.05% 수익 - 상승 추세 종료

매도: 148,810,000 KRW
순이익: +1,503,300 KRW
```

---

## 주의사항

### 필수 확인
- [ ] API 키 설정 확인
- [ ] 충분한 거래 자금 (최소 5,000,000 KRW)
- [ ] 네트워크 연결 안정성
- [ ] 손절 작동 확인

### 거래 중
- [ ] 정기적 수익 확인 (매 시간)
- [ ] 에러 로그 모니터링
- [ ] 포지션 쌓임 방지
- [ ] 시스템 정지 확인

---

## 최적화 팁

### Tip 1: 거래량 임계값 조정
```
시장이 조용할 때: volume_multiplier = 2.0
시장이 활발할 때: volume_multiplier = 4.0
```

### Tip 2: 수익 보호
```
상승 추세 중이면 매도 보류
→ 더 큰 수익 기회 포착
```

### Tip 3: 리스크 관리
```
손절이 작음 (-1.5%)
→ 큰 손실 방지
→ 작은 손실이 자주 발생할 수 있음
```

---

## 자주 묻는 질문

### Q1: 상승 추세 중인데 손절에 닿으면?
**A**: 손절은 절대 우선순위입니다. 상승 추세 중이더라도 -1.5%에 도달하면 즉시 매도합니다.

### Q2: 거래가 너무 적으면?
**A**: 거래량 배수를 낮추세요.
- volume_multiplier: 3.0 → 2.5 또는 2.0

### Q3: 거래가 너무 많으면?
**A**: 거래량 배수를 높이세요.
- volume_multiplier: 3.0 → 4.0 또는 5.0

### Q4: 손실이 많으면?
**A**:
1. 기간을 줄여서 테스트 (30분)
2. 거래량 배수 높이기 (더 강한 신호만)
3. RSI 기준 올리기 (55 이상만)

---

## 체크리스트

### 시작 전
- [ ] 설정값 검토
- [ ] 테스트 계정으로 1시간 테스트
- [ ] 수익/손실 분석
- [ ] 로그 검토

### 운영 중
- [ ] 매 시간 수익 확인
- [ ] 에러 발생 여부 확인
- [ ] 거래 패턴 분석
- [ ] 설정 조정 필요성 검토

---

## 성공 조건

✅ **1시간에 +50,000 KRW 이상** = 성공적
⚠️ **1시간에 -50,000 KRW 이하** = 설정 조정 필요
🚫 **연속 손실 10회 이상** = 시장 상황 확인 필요

---

## 지원

- **전략 코드**: `backend/strategies/ultra_fast_scalping.py`
- **테스트 파일**: `test_ultra_fast_scalping.py`
- **API 엔드포인트**: `/api/strategies/ultra-fast-scalping/*`

---

**극고속 스켈핑으로 수익을 시작하세요!** 🎯
