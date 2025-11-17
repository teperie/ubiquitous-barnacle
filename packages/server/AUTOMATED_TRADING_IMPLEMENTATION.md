# 자동 매매 시스템 구현 가이드

## 목차
1. [시스템 아키텍처](#시스템-아키텍처)
2. [구현된 기능](#구현된-기능)
3. [3가지 진입 패턴](#3가지-진입-패턴)
4. [금지 패턴 필터](#금지-패턴-필터)
5. [고정 진입/청산 파라미터](#고정-진입청산-파라미터)
6. [실제 사용 방법](#실제-사용-방법)
7. [데이터베이스 스키마](#데이터베이스-스키마)
8. [API 엔드포인트](#api-엔드포인트)

---

## 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│            Upbit WebSocket API (Real-time Data)            │
│  ├─ ticker (현재가)                                         │
│  ├─ candle.1s (1초 봉)                                      │
│  ├─ trade (체결)                                            │
│  ├─ orderbook (호가)                                        │
│  ├─ myAsset (계좌 잔액)                                     │
│  └─ myOrder (내 주문)                                       │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              실시간 데이터 처리 계층                         │
│  ├─ VolumeAnalyzer (거래량 분석)                            │
│  │  └─ 5분 롤링 베이스라인, 3배 스파이크 감지              │
│  ├─ ForbiddenPatternFilter (금지 패턴 필터)                │
│  │  └─ 음봉스파이크, 스프레드, 저시가펌프, 느린상승         │
│  └─ PatternDetector (패턴 인식)                             │
│     ├─ Pattern A: 5초 스파이크 + 150% 집중도               │
│     ├─ Pattern B: 1분 큰거래량 + 20-40초 조정 + 재돌파     │
│     └─ Pattern C: 급락 + 거래량폭발 + V자복구               │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              자동 매매 실행 계층                             │
│  ├─ AutomatedTrader (매매 오케스트레이터)                   │
│  │  ├─ 진입 신호 수신 → 포지션 생성                        │
│  │  ├─ 30-40% 포지션 크기 계산                              │
│  │  └─ 최대 2회 진입 제한 (종목당)                          │
│  ├─ OrderExecutor (주문 실행)                               │
│  │  ├─ 시장가 매수/매도                                     │
│  │  ├─ 지정가 익절/손절 주문                                │
│  │  └─ 재시도 로직 (3회)                                    │
│  └─ ExitController (청산 관리)                              │
│     ├─ 익절: 0.5-1.5% 수익 자동 청산                        │
│     ├─ 손절: -0.3% ~ -0.7% 손실 자동 청산                   │
│     └─ 시간: 10-40초 최대 보유 후 강제 청산                 │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              Upbit REST API (주문 실행)                     │
│  └─ 매수/매도/취소/상태조회                                 │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              데이터베이스 (거래 기록)                        │
│  ├─ websocket_trades (거래 결과)                            │
│  ├─ trade_analytics (성과 분석)                             │
│  └─ pattern_metrics (패턴별 통계)                           │
└─────────────────────────────────────────────────────────────┘
```

---

## 구현된 기능

### Phase 1: 핵심 인프라 ✅

#### 1. WebSocket 자동 매매 관리자 (`ws_automated_trader.py`)
- **포지션 관리**: 진입/청산 자동화
- **계좌 상태**: myAsset WebSocket에서 실시간 잔액 추적
- **세션 관리**: 종목당 최대 2회 진입 추적
- **위치 모니터링**: 10-40초 보유 윈도우

```python
# 사용 예시
trader = get_automated_trader(ws_client, api_client)
await trader.start_session("session-001")
position_id = await trader.enter_position(
    ticker="KRW-BTC",
    pattern_type="A",
    entry_price=50000000,
    pattern_confidence=0.85
)
await trader.monitor_positions()
```

#### 2. 주문 실행기 (`order_executor.py`)
- **시장가 주문**: 즉시 실행 (BUY/SELL)
- **지정가 주문**: 익절/손절 수준
- **재시도 로직**: 3회 자동 재시도
- **에러 처리**: 네트워크 실패 대응

```python
executor = get_order_executor(api_client)
result = await executor.market_buy("KRW-BTC", 1000000)  # 100만원
result = await executor.limit_sell("KRW-BTC", 50100000, 0.1)  # TP
```

#### 3. 청산 컨트롤러 (`exit_controller.py`)
- **실시간 모니터링**: 100ms 주기 (초당 10회)
- **익절 자동 실행**: 0.5-1.5% 수익
- **손절 자동 실행**: -0.3% ~ -0.7% 손실
- **시간 청산**: 40초 최대 보유
- **우선순위**: 시간 > 손절 > 익절

```python
exit_ctrl = get_exit_controller(trader, ws_client)
await exit_ctrl.start_monitoring()
stats = exit_ctrl.get_exit_statistics()
# {
#   'total_exits': 10,
#   'tp_exits': 6, 'tp_exit_rate': 60%,
#   'sl_exits': 2, 'sl_exit_rate': 20%,
#   'time_exits': 2, 'time_exit_rate': 20%,
#   'win_rate': 80%
# }
```

### Phase 2: 패턴 인식 ✅

#### 4. 금지 패턴 필터 (`forbidden_pattern_filter.py`)

**조건 1: 음봉 거래량 스파이크** (분배 신호)
```python
if candle.close < candle.open and volume > 3x_baseline:
    REJECT  # 분배 중인 신호
```

**조건 2: 스프레드 > 0.3%** (단타 불가능)
```python
if (ask - bid) / bid > 0.3%:
    REJECT  # 스프레드 너무 넓음
```

**조건 3: 저시가 30% 급등** (극단적 역행 위험)
```python
if market_cap < 1B_KRW and daily_change > 30%:
    REJECT  # 펌프앤덤프 의심
```

**조건 4: 거래량 없는 느린 상승** (유동성 부족)
```python
if price_change > 1% and volume < 0.5x_baseline:
    REJECT  # 거래량 동반 안 됨
```

```python
filter = get_forbidden_filter()
result = filter.check_all(
    ticker="KRW-BTC",
    spread_pct=0.001,  # 0.1% ← 통과
    candle_color="green",
    candle_volume=5000,
    avg_volume_baseline=2000,
    market_cap_krw=500_000_000,  # 5억원 (저시가O)
    daily_change_pct=0.05,  # 5% (30% 이하) ← 통과
    market_warning="NONE"
)
# result.is_allowed = True
# result.reason = "All forbidden pattern checks passed"
```

#### 5. 거래량 분석기 (`volume_analyzer.py`)

**베이스라인 계산**: 최근 5분(300초) 평균 거래량
```python
analyzer = get_volume_analyzer()
analyzer.update_volume("KRW-BTC", 1000)  # 최신 거래량 입력
metrics = analyzer.get_volume_metrics("KRW-BTC")
# metrics.baseline_volume = 500 (5분 평균)
# metrics.volume_ratio = 2.0 (2배 스파이크)
# metrics.is_spike = False (3배 미만)
```

**패턴별 거래량 확인**:
```python
confirmation = get_volume_confirmation()

# Pattern A: 3배 스파이크 + 150% 집중도
result_a = confirmation.confirm_pattern_a(
    ticker="KRW-BTC",
    execution_strength=1.7  # 170% 집중도
)
# result_a['confirmed'] = True/False
# result_a['confidence'] = 0.0-1.0

# Pattern B: 1분 거래량 + 재돌파
result_b = confirmation.confirm_pattern_b(
    ticker="KRW-BTC",
    minute_volume_ratio=3.5  # 1분 거래량 3.5배
)

# Pattern C: V자복구 거래량
result_c = confirmation.confirm_pattern_c(ticker="KRW-BTC")
# 2배 이상 거래량 필요
```

#### 6. 패턴 감지기 (`automated_pattern_detector.py`)

---

## 3가지 진입 패턴

### Pattern A: 1-5초 거래량 스파이크 + 150% 집중도

**조건**:
```
□ 거래량: 3배 이상 (직전 5분 평균 대비)
□ 집중도: 150% 이상 (매수 거래량 비율)
□ 스프레드: 0.2% 이하
□ 가격 상승: 1% 이상 (5초 내)
□ 음봉 제외: 양봉(close >= open)만 진입
```

**진입**:
```
1. 위 5개 조건 모두 충족
2. 고가 갱신 순간 소량 진입 (0.5초 내)
3. 포지션 크기: 가용잔액의 35%
4. 재진입 제한: 같은 종목에서 30초 쿨다운
```

**청산**:
```
익절: 0.5% ~ 1.5% 수익 (자동)
손절: -0.3% ~ -0.7% 손실 (자동)
시간: 40초 최대 (강제)
```

**사용 예**:
```python
detector = get_pattern_detector(ws_client, volume_analyzer)

signal = await detector.detect_pattern_a(
    ticker="KRW-BTC",
    current_price=50_000_000,
    recent_ticks=ticks,  # 최근 1-5초 틱
    ask_bid_data={"best_ask": 50_001_000, "best_bid": 50_000_000}
)

if signal:
    print(f"Pattern A: {signal}")
    # Pattern A @ 50,000,000 (85.2% conf)
```

### Pattern B: 1분 대량거래량 + 20-40초 조정 + 재돌파

**조건**:
```
□ 1분 거래량: 3배 이상
□ 고가에서 조정: -1% ~ -2%
□ 조정 시간: 20-40초
□ 재돌파: 분당 고가의 99.5% 이상으로 복귀
□ 호가압력: 매수 호가 > 매도 호가
```

**진입**:
```
1. 첫 고가 재돌파 순간 진입
2. 호가 압력 확인 후
3. 포지션 크기: 가용잔액의 35%
```

**청산**:
```
익절: 1~3% 수익
손절: 분당 고가 돌파 실패 시 즉시
시간: 40초 최대
```

### Pattern C: 급락 → 거래량 폭발 → V자 반등

**조건**:
```
□ 급락: -5% 이상 (분당 고가 대비)
□ 거래량: 200% 이상 (2배 폭발)
□ V자 복구: 10초 내 최저점에서 1% 이상 상승
```

**진입**:
```
1. 최저점에서 1% 튀어오른 후
2. 눌림 줄 때(조정 구간) 진입
3. 포지션 크기: 가용잔액의 35%
```

**청산**:
```
익절: 1~3% 수익
손절: 최저점 다시 깨지면 즉시
시간: 40초 최대
```

---

## 금지 패턴 필터

| 조건 | 기준 | 이유 |
|------|------|------|
| 음봉 거래량 스파이크 | 음봉 + 3배 거래량 | 분배 신호 = 매도 압력 |
| 스프레드 | > 0.3% | 단타는 스프레드 이상 손실 |
| 저시가 펌프 | 시총 <1B + 30% 급등 | 극단적 역행 및 펌프덤프 위험 |
| 거래량 없는 상승 | 가격 +1% + 거래량 <50% | 유동성 부족 = 진입/청산 불가 |

---

## 고정 진입/청산 파라미터

### 모든 패턴 공통

| 파라미터 | 값 | 설명 |
|---------|-----|------|
| **익절** | 0.5% ~ 1.5% | 기본값 1.0% |
| **손절** | -0.3% ~ -0.7% | 기본값 -0.5% |
| **최소보유** | 10초 | 최소한 이 정도는 보유 |
| **최대보유** | 40초 | 40초 초과 시 강제 청산 |
| **포지션크기** | 30~40% | 기본값 35% (한번에 다 안함) |
| **최대진입** | 2회/종목 | 같은 종목 2번만 진입 |
| **거래량기준** | 3배 이상 | 직전 5분 평균 대비 |
| **집중도기준** | 150% 이상 | 매수 거래량 비율 |

### 코드 예시

```python
config = {
    "position_size_pct": 0.35,  # 35%
    "take_profit_pct": (0.005, 0.015),  # 0.5% - 1.5%
    "stop_loss_pct": (-0.007, -0.003),  # -0.7% - -0.3%
    "min_hold_time_seconds": 10,
    "max_hold_time_seconds": 40,
    "max_entries_per_coin": 2,
}

trader.config.update(config)
```

---

## 실제 사용 방법

### 1. 자동 매매 세션 시작

```python
from backend.trading.ws_automated_trader import get_automated_trader
from backend.trading.exit_controller import get_exit_controller
from backend.strategies.forbidden_pattern_filter import get_forbidden_filter
from backend.strategies.volume_analyzer import get_volume_analyzer
from backend.strategies.automated_pattern_detector import get_pattern_detector

# 초기화
trader = get_automated_trader(ws_client, api_client)
exit_ctrl = get_exit_controller(trader, ws_client)
forbidden_filter = get_forbidden_filter()
volume_analyzer = get_volume_analyzer()
pattern_detector = get_pattern_detector(ws_client, volume_analyzer)

# 세션 시작
await trader.start_session("session-001")
await exit_ctrl.start_monitoring()

print("✅ 자동 매매 시작")
```

### 2. WebSocket 데이터 처리

```python
# ticker 데이터 수신
def on_ticker_data(ticker_data):
    ticker = ticker_data['cd']

    # 1. 거래량 업데이트
    volume_analyzer.update_volume(
        ticker,
        ticker_data['atp24h']  # 24시간 거래대금
    )

    # 2. 금지 패턴 필터
    spread = (ask - bid) / bid
    result = forbidden_filter.check_all(
        ticker=ticker,
        spread_pct=spread,
        candle_color="green",
        ...
    )

    if not result.is_allowed:
        print(f"🚫 {ticker}: {result.reason}")
        return  # 진입 안함

    # 3. 패턴 감지
    signal = await pattern_detector.detect_pattern_a(ticker, ...)

    if signal:
        print(f"✅ {signal}")
        # 4. 진입
        pos_id = await trader.enter_position(
            ticker=ticker,
            pattern_type=signal.pattern_type,
            entry_price=signal.entry_price,
            pattern_confidence=signal.confidence
        )

ws_client.on_ticker = on_ticker_data
```

### 3. 실시간 모니터링

```python
# 세션 상태 확인
while True:
    stats = trader.get_session_stats()
    print(f"열린 포지션: {stats['open_positions']}")
    print(f"종료된 거래: {stats['closed_positions']}")
    print(f"승률: {stats['win_rate']:.1f}%")
    print(f"총 손익: {stats['total_pnl_krw']:,.0f} KRW")

    await asyncio.sleep(5)
```

### 4. 청산 통계

```python
exit_stats = exit_ctrl.get_exit_statistics()
print(f"익절: {exit_stats['tp_exit_rate']:.1f}%")
print(f"손절: {exit_stats['sl_exit_rate']:.1f}%")
print(f"시간: {exit_stats['time_exit_rate']:.1f}%")
print(f"평균 수익: {exit_stats['avg_profit_pct']:+.2f}%")

last_exits = exit_ctrl.get_last_exits(5)
for exit in last_exits:
    print(f"  {exit['ticker']}: {exit['profit_pct']:+.2f}% ({exit['exit_signal']})")
```

---

## 데이터베이스 스키마

### 자동 매매 거래 (`websocket_trades`)

```sql
CREATE TABLE websocket_trades (
  id INTEGER PRIMARY KEY,
  session_id VARCHAR(50) NOT NULL,
  ticker VARCHAR(20) NOT NULL,
  entry_pattern VARCHAR(10),  -- A, B, C
  entry_price FLOAT,
  entry_amount FLOAT,  -- KRW
  entry_time DATETIME,

  exit_price FLOAT NULL,
  exit_time DATETIME NULL,
  exit_reason VARCHAR(50),  -- TP_HIT, SL_HIT, TIME_EXIT, MANUAL_EXIT

  profit_krw FLOAT NULL,
  profit_pct FLOAT NULL,

  stop_loss FLOAT,
  take_profit FLOAT,
  holding_seconds INTEGER NULL,
  max_holding_seconds INTEGER,

  is_active BOOLEAN DEFAULT True,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_websocket_trades_session ON websocket_trades(session_id);
CREATE INDEX idx_websocket_trades_ticker ON websocket_trades(ticker);
CREATE INDEX idx_websocket_trades_pattern ON websocket_trades(entry_pattern);
```

### 패턴별 통계 (`pattern_metrics`)

```sql
CREATE TABLE pattern_metrics (
  id INTEGER PRIMARY KEY,
  session_id VARCHAR(50),
  pattern_type VARCHAR(10),  -- A, B, C
  ticker VARCHAR(20),

  total_entries INTEGER,
  winning_entries INTEGER,
  losing_entries INTEGER,

  avg_profit_pct FLOAT,
  max_profit_pct FLOAT,
  min_profit_pct FLOAT,

  avg_hold_seconds FLOAT,

  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## API 엔드포인트

### 세션 관리

```
POST   /api/auto-trading/start
GET    /api/auto-trading/status/{session_id}
GET    /api/auto-trading/positions/{session_id}
GET    /api/auto-trading/history/{session_id}
GET    /api/auto-trading/patterns/{session_id}
GET    /api/auto-trading/stats/{session_id}
POST   /api/auto-trading/pause/{session_id}
POST   /api/auto-trading/resume/{session_id}
POST   /api/auto-trading/stop/{session_id}
```

### 응답 예시

```json
// GET /api/auto-trading/stats/session-001
{
  "session_id": "session-001",
  "is_running": true,
  "open_positions": 2,
  "closed_positions": 5,
  "winning_trades": 4,
  "win_rate": 80.0,
  "total_pnl_krw": 45000,
  "patterns": {
    "A": {"count": 2, "win_rate": 100},
    "B": {"count": 2, "win_rate": 50},
    "C": {"count": 1, "win_rate": 100}
  }
}
```

---

## 주요 특징

### ✅ 자동화
- 진입/익절/손절 100% 자동화
- 실시간 포지션 모니터링 (100ms 간격)
- 시간 기반 강제 청산 (40초 max)

### ✅ 리스크 관리
- 4가지 금지 패턴 필터
- 고정된 익절/손절 (감정 제거)
- 종목당 최대 2회 진입만 허용
- 스프레드 0.3% 이하 종목만 진입

### ✅ 실시간 정보
- WebSocket 기반 초고속 반응 (<100ms)
- 1초 틱 데이터로 정밀한 패턴 감지
- 거래대금 기반 유동성 확인

### ✅ 성과 추적
- 패턴별 성공률 집계
- 익절/손절/시간별 청산 통계
- 평균 수익률 계산

---

## 다음 단계 (Phase 3-4)

- [ ] Pattern B/C 고도화 (다중 시간축 분석)
- [ ] 실시간 대시보드 (웹 UI)
- [ ] 알림 시스템 (Telegram/Discord)
- [ ] 백테스트 엔진
- [ ] 종목 스크리닝 자동화
- [ ] AI 기반 패턴 학습

---

**작성일**: 2025-01-18
**버전**: 1.0.0 (Phase 1-2 완성)
**상태**: 테스트 준비 완료
