# 포지션 영속화 가이드 (Position Persistence)

## 개요

**서버를 내렸다 올려도 포지션 데이터가 저장됩니다!**

모든 활성 포지션과 거래 이력이 데이터베이스에 자동으로 저장되므로, 서버 재시작 후에도 이전 포지션을 복구하여 계속 모니터링할 수 있습니다.

---

## 데이터 흐름

### 1️⃣ 매수 시 (Buy)

```
1. 매수 신호 감지
   ↓
2. buy_market() 실행
   ↓
3. 포지션 메모리 저장
   ├─ session.active_positions.append(ticker)
   └─ session.position_details[ticker] = {...}
   ↓
4. 데이터베이스 저장 ✅ (NEW!)
   └─ await self._save_position(session_id, ticker, position)
```

**저장되는 데이터**:
- `ticker`: 코인 심볼
- `buy_price`: 매수가
- `buy_amount`: 투자액 (KRW)
- `buy_time`: 매수 시간
- `current_price`: 현재가
- `profit_pct`: 수익률
- `is_active`: True (활성)

---

### 2️⃣ 매도 시 (Sell)

```
1. 매도 신호 판단
   ↓
2. sell_market() 실행
   ↓
3. 포지션 메모리 업데이트
   ├─ position['profit'] 계산
   └─ position['sell_price'] 저장
   ↓
4. 데이터베이스 업데이트 ✅ (NEW!)
   └─ await self._update_position_sell(session_id, ticker, reason)
       ├─ sell_price 저장
       ├─ sell_time 저장
       ├─ sell_reason 저장
       └─ is_active = False (완료)
```

**저장되는 데이터**:
- `sell_price`: 매도가
- `sell_time`: 매도 시간
- `sell_reason`: 매도 이유 (손절, 익절, 시간만료 등)
- `is_active`: False (완료)

---

### 3️⃣ 서버 재시작 시 (Restart)

```
1. 세션 생성
   ↓
2. 세션 시작 (_run_session)
   ↓
3. 데이터베이스에서 활성 포지션 복구 ✅ (NEW!)
   └─ await self._restore_positions(session_id)
       ├─ is_active=True 포지션 조회
       ├─ 메모리에 복원
       └─ 로그 출력
   ↓
4. 이전 위치부터 계속 모니터링
   └─ 같은 ticker의 활성 포지션이 있으면 매도 신호 계속 감시
```

---

## 데이터베이스 테이블

### ultra_fast_positions 테이블

```sql
CREATE TABLE ultra_fast_positions (
    id                INTEGER PRIMARY KEY,
    session_id        VARCHAR(50) NOT NULL,      -- 세션 ID
    ticker            VARCHAR(20) NOT NULL,      -- 코인 심볼 (KRW-BTC, KRW-ETH 등)

    -- 매수 정보
    buy_price         FLOAT NOT NULL,            -- 매수가
    buy_amount        FLOAT NOT NULL,            -- 투자액 (KRW)
    buy_time          DATETIME NOT NULL,         -- 매수 시간

    -- 현재 상태
    current_price     FLOAT,                     -- 현재가
    profit_pct        FLOAT,                     -- 수익률 (%)
    profit_krw        FLOAT,                     -- 수익금 (KRW)

    -- 부분 매도
    partial_sells     INTEGER DEFAULT 0,        -- 부분 매도 횟수
    total_sold_ratio  FLOAT DEFAULT 0.0,        -- 총 매도 비율 (0.0~1.0)

    -- 매도 정보
    sell_price        FLOAT,                     -- 매도가
    sell_time         DATETIME,                  -- 매도 시간
    sell_reason       VARCHAR(200),              -- 매도 이유

    -- 상태
    is_active         BOOLEAN DEFAULT TRUE,      -- True=보유중, False=매도완료

    -- 메타
    created_at        DATETIME DEFAULT NOW(),    -- 생성 시간
    updated_at        DATETIME DEFAULT NOW()     -- 업데이트 시간
);

-- 인덱스
CREATE INDEX idx_session_active ON ultra_fast_positions(session_id, is_active);
CREATE INDEX idx_created_at ON ultra_fast_positions(created_at);
CREATE INDEX idx_updated_at ON ultra_fast_positions(updated_at);
```

---

## 초기화 (최초 설정)

### 1단계: 데이터베이스 생성

```bash
cd packages/server
python -m backend.database.init_db
```

**출력 예시**:
```
============================================================
Initializing database...
============================================================

Database URL: sqlite:///./trading_bot.db
Importing models: Trade, StrategyLog, PortfolioSnapshot, UltraFastPosition, BacktestResult

...creating table trades...
...creating table strategy_logs...
...creating table portfolio_snapshots...
...creating table ultra_fast_positions...
...creating table backtest_results...

============================================================
Database initialization complete!
============================================================

Tables created:
  - trades
  - strategy_logs
  - portfolio_snapshots
  - ultra_fast_positions (NEW)
  - backtest_results

✅ Ready to use!
```

---

## API 사용법

### 1️⃣ 현재 보유 포지션 조회

**요청**:
```bash
curl http://localhost:8000/api/strategies/ultra-fast-scalping/positions/{session_id}
```

**응답 예시**:
```json
{
    "success": true,
    "session_id": "abc-123-def-456",
    "status": "running",
    "active_positions": [
        {
            "ticker": "KRW-BTC",
            "buy_price": 100000000,
            "buy_amount": 5000000,
            "buy_time": "2025-11-18T10:30:00",
            "current_price": 103500000,
            "profit_krw": 175000,
            "profit_pct": 3.5,
            "partial_sells": 0,
            "remaining_ratio": 1.0
        },
        {
            "ticker": "KRW-ETH",
            "buy_price": 2500000,
            "buy_amount": 3000000,
            "buy_time": "2025-11-18T10:45:00",
            "current_price": 2580000,
            "profit_krw": 72000,
            "profit_pct": 2.4,
            "partial_sells": 1,
            "remaining_ratio": 0.5
        }
    ],
    "summary": {
        "total_positions": 2,
        "total_invested": 8000000,
        "total_profit_krw": 247000,
        "total_profit_pct": 5.9,
        "average_profit_pct": 2.95
    }
}
```

---

### 2️⃣ 거래 이력 조회

**요청**:
```bash
curl "http://localhost:8000/api/strategies/ultra-fast-scalping/history/{session_id}?limit=10"
```

**응답 예시**:
```json
{
    "success": true,
    "session_id": "abc-123-def-456",
    "completed_trades": 3,
    "total_profit": 1500000,
    "history": [
        {
            "ticker": "KRW-BTC",
            "buy_price": 99500000,
            "buy_amount": 5000000,
            "buy_time": "2025-11-18T10:00:00",
            "sell_price": 102500000,
            "sell_time": "2025-11-18T10:15:00",
            "sell_reason": "익절: 3.02% 수익 (상승 추세 종료)",
            "profit_krw": 150000,
            "profit_pct": 3.02,
            "partial_sells": 1,
            "duration_minutes": 15
        },
        {
            "ticker": "KRW-ETH",
            "buy_price": 2400000,
            "buy_amount": 2000000,
            "buy_time": "2025-11-18T10:05:00",
            "sell_price": 2472000,
            "sell_time": "2025-11-18T10:25:00",
            "sell_reason": "익절: 3.0% 수익 (상승 추세 종료)",
            "profit_krw": 144000,
            "profit_pct": 3.0,
            "partial_sells": 0,
            "duration_minutes": 20
        }
    ]
}
```

---

## 실제 시나리오

### 시나리오: 서버 재시작 후 포지션 복구

#### 상황 1: 서버 운영 중

```
10:00 - 세션 시작
10:30 - KRW-BTC 매수 (100,000,000 × 0.05 = 5,000,000 KRW)
        ✓ 메모리에 저장
        ✓ 데이터베이스에 저장

10:45 - 현재가 103,000,000 (+3.0% 수익)
        → 보유 중 (상승 추세 O)
        → 메모리에서 조회

11:00 - 서버 갑자기 다운!! 😱
```

#### 상황 2: 서버 재시작 후

```
11:05 - 서버 다시 시작
        → init_db.py 실행 (테이블 이미 존재)

11:06 - 같은 session_id로 세션 생성

11:07 - 세션 시작
        → _restore_positions() 실행
        → 데이터베이스에서 KRW-BTC 포지션 복구
        ✓ buy_price: 100,000,000
        ✓ buy_amount: 5,000,000
        ✓ is_active: True

        → session.active_positions = ["KRW-BTC"]
        → session.position_details["KRW-BTC"] = {...}

11:08 - 모니터링 루프 시작
        → 이전 위치부터 계속!
        → KRW-BTC 매도 신호 감지
        → 매도 실행

✅ 포지션 데이터 손실 없음!
✅ 매도 신호 계속 감시!
```

---

## 데이터 보존 정책

### 활성 포지션 (is_active=True)

| 상황 | 보존 | 설명 |
|------|------|------|
| 서버 재시작 | ✅ YES | 데이터베이스에서 복구 |
| 부분 매도 | ✅ YES | remaining_ratio 업데이트, 계속 모니터링 |
| 전량 매도 | ❌ NO | is_active=False로 변경, 이력으로 이동 |

### 완료된 거래 (is_active=False)

| 상황 | 보존 | 설명 |
|------|------|------|
| 전량 매도 | ✅ YES | 영구 저장 (거래 이력) |
| 손실 거래 | ✅ YES | 손실도 함께 기록 |
| 부분 매도 | ✅ YES | 각 부분 매도도 기록 |

---

## 모니터링

### 데이터베이스 확인 (SQLite 예시)

```bash
# 데이터베이스 접속
sqlite3 packages/server/trading_bot.db

# 활성 포지션 조회
SELECT ticker, buy_price, buy_amount, profit_pct, is_active
FROM ultra_fast_positions
WHERE is_active = TRUE
ORDER BY buy_time DESC;

# 매도 완료 거래 조회
SELECT ticker, buy_price, sell_price, profit_pct, sell_reason
FROM ultra_fast_positions
WHERE is_active = FALSE
ORDER BY sell_time DESC LIMIT 10;

# 오늘 수익 계산
SELECT
    DATE(sell_time) as date,
    SUM(profit_krw) as total_profit,
    COUNT(*) as trade_count
FROM ultra_fast_positions
WHERE is_active = FALSE AND DATE(sell_time) = DATE('now')
GROUP BY DATE(sell_time);
```

---

## 주의사항

### ❌ 하지 말아야 할 것

1. **데이터베이스 직접 수정**
   - 포지션을 수동으로 삭제하면 불일치 발생
   - API를 통해서만 관리하세요

2. **session_id 변경**
   - 기존 세션으로 재시작하면 이전 포지션 복구
   - 새 세션 시작하면 새로운 거래 추적

3. **데이터베이스 파일 복사**
   - 같은 session_id를 여러 서버에서 사용하면 충돌 발생
   - 각 서버는 고유 session_id 사용

### ✅ 해야 할 것

1. **정기적 백업**
   ```bash
   # 데이터베이스 백업
   cp packages/server/trading_bot.db packages/server/trading_bot.db.backup
   ```

2. **로그 모니터링**
   ```bash
   # 포지션 저장 로그 확인
   grep "Position saved" logs/app.log
   ```

3. **API로 상태 확인**
   ```bash
   # 매 시간마다 현재 포지션 확인
   curl http://localhost:8000/api/strategies/ultra-fast-scalping/positions/{session_id}
   ```

---

## 문제 해결

### Q: 포지션이 복구되지 않음

**원인**:
- 세션 ID가 다름
- 데이터베이스가 초기화됨
- is_active=False로 변경됨

**해결**:
1. 같은 session_id 확인
2. `init_db.py` 재실행
3. 활성 포지션 확인: `is_active=TRUE`

### Q: 부분 매도 후 전량 매도 안됨

**원인**:
- remaining_ratio가 0.5 이상
- 매도 신호 조건 미충족

**확인**:
1. 현재 포지션 조회
2. profit_pct 확인
3. is_uptrend 상태 확인

### Q: 포지션 수익이 다르게 표시됨

**원인**:
- buy_amount vs 실제 매수액 차이
- 부분 매도로 인한 누적 계산

**확인**:
1. buy_amount 정확성
2. partial_sells 횟수
3. total_sold_ratio 확인

---

## 요약

| 항목 | 상태 |
|------|------|
| 활성 포지션 저장 | ✅ 자동 저장 |
| 거래 이력 저장 | ✅ 자동 저장 |
| 서버 재시작 복구 | ✅ 자동 복구 |
| 데이터 지속성 | ✅ 영구 저장 |
| API 조회 | ✅ 지원 |

**포지션 데이터가 안전하게 보관되고, 서버 재시작 후에도 계속 모니터링됩니다!** 🛡️
