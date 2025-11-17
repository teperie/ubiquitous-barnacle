# WebSocket 극고속 스켈핑 시스템 구현 가이드

## 개요

Upbit WebSocket을 기반으로 한 **실시간 틱 데이터** 극고속 스켈핑 시스템입니다.

- **진입 패턴**: 3가지 (Pattern A, B, C)
- **보유 시간**: 10-40초 (모든 패턴 공통)
- **포지션 크기**: 30-40% (매거래마다 재계산)
- **손절**: -0.3% ~ -0.7% (모든 패턴 공통, 기본 -0.5%)
- **익절**: 0.5% ~ 1.5% (모든 패턴 공통, 기본 1.0%)

---

## 아키텍처

```
┌──────────────────────────────────────┐
│  Upbit WebSocket API                 │
│  (Real-time tick data stream)        │
└──────────────┬───────────────────────┘
               │
               ↓
┌──────────────────────────────────────┐
│  WebSocket Connection Manager        │
│  (upbit_websocket.py)                │
│  - 100-300 coins 동시 구독           │
│  - 5초 틱 데이터 집계                │
│  - 매수/매도 비율 계산               │
└──────────────┬───────────────────────┘
               │
               ↓
┌──────────────────────────────────────┐
│  Pattern Detector                    │
│  (websocket_pattern_detector.py)     │
│  - Pattern A: 거래량 스파이크        │
│  - Pattern B: 1분 거래량 + 조정      │
│  - Pattern C: 급락 + 복구            │
│  - 금지 패턴 필터링                  │
└──────────────┬───────────────────────┘
               │
               ↓
┌──────────────────────────────────────┐
│  Scalping Manager                    │
│  (websocket_scalping_manager.py)     │
│  - 진입/매출 실행                    │
│  - 포지션 보유 시간 관리             │
│  - 부분/전량 매도 판단               │
│  - 통계 기록                         │
└──────────────┬───────────────────────┘
               │
               ↓
┌──────────────────────────────────────┐
│  Database                            │
│  (SQLite/PostgreSQL)                 │
│  - ultra_fast_positions              │
│  - websocket_trades                  │
│  - websocket_tick_data (선택)        │
└──────────────────────────────────────┘
```

---

## 최신 개선사항 (Latest Updates)

### 1. 비동기 논블로킹 API (Non-blocking API Response)
- ✅ API는 **즉시 응답** (100ms 내)
- ✅ WebSocket 연결은 백그라운드에서 진행 (2-3초)
- ✅ 세션 상태는 `CONNECTING` → `RUNNING`으로 자동 변경

### 2. 자동 재연결 (Auto-reconnection)
- ✅ 연결이 끊기면 **자동 재연결** (5-60초 지수 백오프)
- ✅ 재연결 성공 시 메시지 수신 루프 자동 재시작
- ✅ 재연결 실패 시 대기 시간 두배 증가

### 3. 적절한 에러 처리 (Proper Error Handling)
- ✅ WebSocket 코드 1000 = 정상 종료 (error 아님)
- ✅ 서버 UP 상태 메시지를 하트비트로 인식
- ✅ PING/PONG 교환 제대로 처리

---

## 파일 구조

### 1. 웹소켓 연결 관리 `backend/api/upbit_websocket.py`

```python
# WebSocket 클라이언트 사용 예시
from backend.api.upbit_websocket import get_websocket_client

client = get_websocket_client()

# 코인 구독
coins = ["KRW-BTC", "KRW-ETH", "KRW-USDT"]
await client.connect(coins)

# 5초 집계 데이터 콜백
def on_agg_tick(agg_tick):
    print(f"{agg_tick.ticker}: Vol {agg_tick.volume}, Fill {agg_tick.fill_ratio:.1%}")

client.on_aggregated = on_agg_tick

# 데이터 조회
ticks = client.get_latest_ticks("KRW-BTC", count=100)
agg_ticks = client.get_aggregated_ticks("KRW-BTC", count=60)
```

**주요 기능**:
- SIMPLE 형식으로 대역폭 절약
- 5초 틱 데이터 자동 집계
- 매수/매도 비율(Fill Ratio) 계산
- PING/PONG 타임아웃 관리 (120초)

---

### 2. 패턴 인식 `backend/strategies/websocket_pattern_detector.py`

#### Pattern A: 거래량 스파이크

```python
detector = get_pattern_detector()

# Pattern A 조건
signal = detector.detect_pattern_a(
    ticker="KRW-BTC",
    current_price=100000000,
    recent_ticks=ticks,  # 최근 5초 틱
    prev_avg_volume=1000,  # 이전 평균 거래량
    spread=0.001,  # 0.1% 스프레드
    fill_ratio=0.65  # 65% 매수 비율
)

# 조건:
# - 거래량 3배 이상 (사용자 요구사항)
# - 매수 비율 60% 이상 (150-200% fill ratio range)
# - 스프레드 0.2% 이하
# - 가격 상승 1% 이상
```

**보유 시간**: 10-40초 (최대)
**손절**: -0.3% ~ -0.7% (기본 -0.5%)
**익절**: 0.5% ~ 1.5% (기본 +1.0%)

#### Pattern B: 1분 조정 + 재상승

```python
signal = detector.detect_pattern_b(
    ticker="KRW-ETH",
    current_price=2500000,
    minute_high=2510000,
    minute_volume=5000,
    prev_avg_volume=2000,
    low_price=2460000,  # 조정 최저점
    recent_volume=3500
)

# 조건:
# - 1분 거래량 3배 이상 (사용자 요구사항)
# - 고가에서 1-2% 조정
# - 재상승 시작 (고가의 99.5% 이상)
# - 최근 거래량 증가
```

**보유 시간**: 10-40초 (최대)
**손절**: -0.3% ~ -0.7% (기본 -0.5%)
**익절**: 0.5% ~ 1.5% (기본 +1.0%)

#### Pattern C: 급락 + V자 복구

```python
signal = detector.detect_pattern_c(
    ticker="KRW-XRP",
    current_price=1000,
    lowest_price=950,  # 최저점
    recent_volume=8000,
    prev_avg_volume=3000,
    recovery_speed_seconds=10
)

# 조건:
# - 급락 5% 이상
# - 거래량 200% 이상
# - 1% 이상 복구 (10초 내)
```

**보유 시간**: 10-40초 (최대)
**손절**: -0.3% ~ -0.7% (기본 -0.5%)
**익절**: 0.5% ~ 1.5% (기본 +1.0%)

#### 금지 패턴

```python
is_allowed, reason = detector.check_forbidden_patterns(
    ticker="KRW-LOW",
    current_price=1000,
    spread=0.004,  # 0.4%
    recent_pump_pct=0.35,  # 35% 급등
    market_cap=30_000_000,  # 3천만 원
    last_candle_color="red"
)

# 제외 조건:
# 1. 빨간 촛대 거래량 스파이크 (분배 신호)
# 2. 스프레드 > 0.3%
# 3. 30% 이상 급등 (저시가 펌프)
# 4. 시가총액 < 5천만 원
# 5. 느린 상승 (거래량 동반 없음)
```

---

### 3. 스켈핑 매니저 `backend/strategies/websocket_scalping_manager.py`

```python
from backend.strategies.websocket_scalping_manager import (
    get_websocket_scalping_manager
)

manager = get_websocket_scalping_manager()

# 세션 생성
config = {
    "enabled_coins": ["KRW-BTC", "KRW-ETH"],  # 선택 코인, None이면 전체
    "position_size_pct": 0.35,  # 35%
    "max_positions": 3,  # 최대 3개 동시 보유
    "max_daily_trades": 50  # 일일 최대 50거래
}

session = await manager.create_session(config)

# 세션 시작 (WebSocket 연결 포함)
session = await manager.start_session(session.id)

# 세션 상태 확인
status = await manager.get_session(session.id)
print(f"Status: {status.status.value}")
print(f"Active positions: {len(status.active_positions)}")

# 세션 중지 (모든 포지션 강제 매도)
session = await manager.stop_session(session.id)
```

**자동 기능**:
- 진입 신호 자동 감지
- 시장가 주문 실행
- 손절/익절 자동 실행
- 10-40초 보유 시간 관리
- 부분/전량 매도 판정
- 데이터베이스 자동 저장

---

### 4. API 엔드포인트 `backend/web/routes/websocket_trading.py`

#### 거래 시작

```bash
POST /api/websocket-trading/start
Content-Type: application/json

{
  "enabled_coins": ["KRW-BTC", "KRW-ETH"],
  "position_size_pct": 0.35,
  "max_positions": 3,
  "max_daily_trades": 50
}
```

**응답**:
```json
{
  "success": true,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "created_at": "2025-11-18T10:00:00",
  "config": {
    "position_size_pct": "35%",
    "max_positions": 3,
    "max_daily_trades": 50,
    "enabled_coins": ["KRW-BTC", "KRW-ETH"]
  }
}
```

#### 상태 조회

```bash
GET /api/websocket-trading/status/{session_id}
```

**응답**:
```json
{
  "success": true,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "created_at": "2025-11-18T10:00:00",
  "started_at": "2025-11-18T10:00:10",
  "active_positions": {
    "KRW-BTC": {
      "ticker": "KRW-BTC",
      "entry_pattern": "A",
      "entry_price": 100000000,
      "entry_amount": 3500000,
      "entry_time": "2025-11-18T10:00:30",
      "stop_loss": 99500000,
      "take_profit": 101500000,
      "max_holding_seconds": 10,
      "duration_seconds": 5,
      "is_expired": false
    }
  },
  "stats": {
    "total_positions": 1,
    "total_trades": 5,
    "daily_trades": 5,
    "total_profit": 150000,
    "daily_profit": 150000,
    "total_loss": 50000,
    "daily_loss": 50000,
    "net_profit": 100000
  }
}
```

#### 거래 이력 조회

```bash
GET /api/websocket-trading/history/{session_id}?limit=50
```

**응답**:
```json
{
  "success": true,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "completed_trades": 3,
  "total_profit": 450000,
  "history": [
    {
      "ticker": "KRW-BTC",
      "entry_pattern": "A",
      "entry_price": 100000000,
      "entry_amount": 3500000,
      "entry_time": "2025-11-18T10:00:30",
      "exit_price": 101500000,
      "exit_time": "2025-11-18T10:00:40",
      "exit_reason": "Take profit (1.5%)",
      "profit_krw": 52500,
      "profit_pct": 1.5,
      "holding_seconds": 10
    }
  ]
}
```

#### 활성 패턴 분석

```bash
GET /api/websocket-trading/patterns/{session_id}
```

**응답**:
```json
{
  "success": true,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "active_patterns": {
    "KRW-BTC": {
      "pattern": "A",
      "entry_price": 100000000,
      "entry_time": "2025-11-18T10:00:30",
      "duration_seconds": 5,
      "holding_limit": 10,
      "time_remaining": 5
    },
    "KRW-ETH": {
      "pattern": "B",
      "entry_price": 2500000,
      "entry_time": "2025-11-18T10:00:35",
      "duration_seconds": 0,
      "holding_limit": 20,
      "time_remaining": 20
    }
  },
  "pattern_summary": {
    "pattern_a_count": 1,
    "pattern_b_count": 1,
    "pattern_c_count": 0,
    "total_active": 2
  }
}
```

#### 상세 통계

```bash
GET /api/websocket-trading/stats/{session_id}
```

**응답**:
```json
{
  "success": true,
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "session_duration": {
    "started": "2025-11-18T10:00:10",
    "elapsed_seconds": 300
  },
  "trade_stats": {
    "total_trades": 15,
    "daily_trades": 15,
    "completed_trades": 12,
    "active_trades": 3,
    "winning_trades": 10,
    "losing_trades": 2,
    "win_rate": "83.3%"
  },
  "profit_stats": {
    "total_profit": 450000,
    "daily_profit": 450000,
    "total_loss": 75000,
    "daily_loss": 75000,
    "net_profit": 375000,
    "avg_profit_per_trade": 31250
  },
  "pattern_stats": {
    "A": {
      "count": 8,
      "profit": 200000,
      "win_count": 7
    },
    "B": {
      "count": 4,
      "profit": 150000,
      "win_count": 3
    }
  }
}
```

---

## 데이터베이스 테이블

### ultra_fast_positions (기존)
- 기본 포지션 관리용
- 호환성 유지

### websocket_trades (신규)
```sql
CREATE TABLE websocket_trades (
    id INTEGER PRIMARY KEY,
    session_id VARCHAR(50) NOT NULL,
    ticker VARCHAR(20) NOT NULL,
    entry_pattern VARCHAR(20) NOT NULL,  -- 'A', 'B', 'C'
    entry_price FLOAT NOT NULL,
    entry_amount FLOAT NOT NULL,
    entry_time DATETIME NOT NULL,
    exit_price FLOAT,
    exit_time DATETIME,
    exit_reason VARCHAR(200),
    profit_krw FLOAT,
    profit_pct FLOAT,
    stop_loss FLOAT NOT NULL,
    take_profit FLOAT NOT NULL,
    holding_seconds INTEGER,
    max_holding_seconds INTEGER NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### websocket_aggregated_ticks (신규)
```sql
CREATE TABLE websocket_aggregated_ticks (
    id INTEGER PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    open_price FLOAT NOT NULL,
    high_price FLOAT NOT NULL,
    low_price FLOAT NOT NULL,
    close_price FLOAT NOT NULL,
    volume FLOAT NOT NULL,
    trade_count INTEGER NOT NULL,
    buy_volume FLOAT NOT NULL,
    sell_volume FLOAT NOT NULL,
    fill_ratio FLOAT NOT NULL,
    timestamp DATETIME NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 실행 방법

### 1. 데이터베이스 초기화

```bash
cd packages/server
python -m backend.database.init_db
```

### 2. 서버 시작

```bash
cd packages/server
python -m uvicorn backend.web.app:create_app --reload --port 8000
```

### 3. WebSocket 거래 시작 (CLI)

```bash
curl -X POST http://localhost:8000/api/websocket-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "enabled_coins": null,
    "position_size_pct": 0.35,
    "max_positions": 3,
    "max_daily_trades": 50
  }'
```

응답에서 `session_id` 저장

### 4. 상태 모니터링

```bash
# 실시간 상태 확인
curl http://localhost:8000/api/websocket-trading/status/{session_id}

# 활성 포지션 확인
curl http://localhost:8000/api/websocket-trading/positions/{session_id}

# 활성 패턴 분석
curl http://localhost:8000/api/websocket-trading/patterns/{session_id}
```

### 5. 거래 중지

```bash
curl -X POST http://localhost:8000/api/websocket-trading/stop/{session_id}
```

---

## 성능 고려사항

### 1. 동시성 제어

- **최대 동시 코인**: 100-300개 (Upbit 제한 내)
- **최대 동시 포지션**: 3-5개 (권장)
- **매거래 주기**: 100ms (대기 시간 포함)

### 2. 시장 데이터 지연

- WebSocket 틱 데이터: < 100ms
- 5초 집계: 정확히 5초
- 패턴 감지: 집계 후 즉시 (< 50ms)
- 주문 실행: < 500ms

### 3. 메모리 사용

- 틱 버퍼 (최근 1000개 per coin): ~100KB per coin
- 집계 데이터 (최근 100개 per coin): ~10KB per coin
- 100개 코인: ~11MB

---

## 문제 해결

### Q: WebSocket 연결 오류

**원인**: Upbit 서버 과부하 또는 네트워크 문제

**해결**:
1. 구독 코인 수 줄이기 (100개 미만)
2. 재연결 로직 확인
3. Upbit 상태 페이지 확인

### Q: 신호 감지 안 됨

**원인**: 거래량 조건 미충족 또는 금지 패턴 필터링

**해결**:
1. `pattern_a_volume_threshold` 낮추기 (2.5 → 2.0)
2. 금지 패턴 조건 확인
3. 시장 상황에 맞는 코인 선택

### Q: 포지션 시간 초과

**원인**: 시장 조건 변화로 매도 신호 지연

**해결**:
1. max_holding_seconds 내 강제 매도 확인
2. 익절/손절 조건 로그 확인
3. 상승 추세 판정 로직 검토

### Q: 높은 손실률

**원인**: 진입 신호 정확도 부족 또는 거래량 변동성

**해결**:
1. 신뢰도(confidence) 임계값 높이기
2. 패턴 조건 강화
3. 시가총액 필터 추가
4. 일일 최대 거래 수 제한

---

## 성공 사례

### 극저가 코인 (펌프 방지)

```
❌ 제외됨 (금지 패턴):
- 시가총액 < 5천만 원
- 30% 이상 급등
- 빨간 촛대 거래량 스파이크
```

### 변동성 높은 코인 (V자 복구)

```
✅ Pattern C 포착:
- 급락 5% → 거래량 200%+ → 1% 복구
- 보유: 40초
- 익절: +0.8% (vs +1.5% Pattern A)
```

### 안정적 거래 (스프레드 낮음)

```
✅ Pattern A/B 포착:
- 거래량 2.5배+, 스프레드 < 0.2%
- 매수 비율 65%+ (강한 수요)
- 보유: 10-20초
- 높은 확률
```

---

## 다음 단계

1. **실시간 모니터링 대시보드**: WebSocket 클라이언트로 실시간 통계
2. **포지션 로깅**: 패턴별 성공률 분석
3. **동적 파라미터**: 시장 조건에 따른 자동 조정
4. **멀티 세션**: 여러 전략 동시 실행
5. **위험 관리**: VaR, Sharpe Ratio 등 고급 지표

---

## 요약

| 항목 | 상태 |
|------|------|
| WebSocket 연결 | ✅ 완료 |
| 패턴 인식 (A/B/C) | ✅ 완료 |
| 자동 거래 | ✅ 완료 |
| 데이터베이스 | ✅ 완료 |
| API 엔드포인트 | ✅ 완료 |
| 실시간 모니터링 | ✅ 완료 |

**WebSocket 극고속 스켈핑 시스템이 완전히 준비되었습니다!** 🚀

