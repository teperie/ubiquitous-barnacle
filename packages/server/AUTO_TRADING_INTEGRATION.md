# 자동 매매 시스템 통합 가이드

## 개요

이 가이드는 Upbit WebSocket 기반 자동 매매 시스템을 FastAPI 앱에 통합하는 방법을 설명합니다.

---

## 1. 컴포넌트 구조

```
Backend Components
├─ WebSocket Layer
│  └─ UpbitWebSocketClient (upbit_websocket.py)
│
├─ Trading Layer
│  ├─ AutomatedTrader (ws_automated_trader.py)
│  ├─ OrderExecutor (order_executor.py)
│  ├─ ExitController (exit_controller.py)
│  └─ AutoTradingOrchestrator (auto_trading_orchestrator.py)
│
├─ Pattern Recognition Layer
│  ├─ ForbiddenPatternFilter (forbidden_pattern_filter.py)
│  ├─ VolumeAnalyzer (volume_analyzer.py)
│  └─ PatternDetector (automated_pattern_detector.py)
│
├─ API Layer
│  └─ auto_trading.py (FastAPI routes)
│
└─ Database Layer
   └─ models.py (SQLAlchemy models)
```

---

## 2. 통합 단계

### Step 1: Import 및 초기화

```python
# main.py 또는 app.py에서

from fastapi import FastAPI
from backend.api.upbit_websocket import get_websocket_client
from backend.api.upbit_api import UpbitAPIClient  # REST API
from backend.trading.ws_automated_trader import get_automated_trader
from backend.trading.exit_controller import get_exit_controller
from backend.trading.auto_trading_orchestrator import get_orchestrator
from backend.strategies.forbidden_pattern_filter import get_forbidden_filter
from backend.strategies.volume_analyzer import get_volume_analyzer
from backend.strategies.automated_pattern_detector import get_pattern_detector
from backend.web.routes.auto_trading import router as auto_trading_router, set_trader

app = FastAPI()

# WebSocket & API 클라이언트 초기화
ws_client = get_websocket_client()
api_client = UpbitAPIClient(api_key="YOUR_API_KEY", api_secret="YOUR_API_SECRET")

# 자동 매매 컴포넌트 초기화
trader = get_automated_trader(ws_client, api_client)
exit_controller = get_exit_controller(trader, ws_client)
forbidden_filter = get_forbidden_filter()
volume_analyzer = get_volume_analyzer()
pattern_detector = get_pattern_detector(ws_client, volume_analyzer)
orchestrator = get_orchestrator(
    ws_client, api_client, trader, exit_controller,
    pattern_detector, forbidden_filter, volume_analyzer
)

# API 라우터에 컴포넌트 설정
set_trader(trader, exit_controller, pattern_detector)

# API 라우터 등록
app.include_router(auto_trading_router, prefix="/api", tags=["auto-trading"])

# 스타트업 이벤트
@app.on_event("startup")
async def startup():
    # WebSocket 연결 초기화 (선택사항)
    logger.info("✅ AutoTrading system ready")

# 종료 이벤트
@app.on_event("shutdown")
async def shutdown():
    await orchestrator.stop()
    logger.info("🛑 AutoTrading system shutdown")
```

### Step 2: FastAPI 앱 통합

```python
# backend/web/app.py 수정

def create_app() -> FastAPI:
    app = FastAPI(
        title="Upbit Trading Bot",
        version="2.0.0"
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ... 기존 라우터들 ...

    # ✅ 자동 매매 라우터 추가
    from backend.web.routes.auto_trading import router as auto_trading_router, set_trader

    set_trader(trader, exit_controller, pattern_detector)
    app.include_router(auto_trading_router)

    return app
```

---

## 3. REST API 사용법

### 3.1 세션 시작

```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "enabled_coins": null,
    "position_size_pct": 0.35,
    "max_positions": 5,
    "max_daily_trades": 100,
    "trading_window_start": 9,
    "trading_window_end": 17
  }'

# Response:
# {
#   "session_id": "session-1234567890",
#   "status": "RUNNING",
#   "started_at": "2025-01-18T10:30:00",
#   "is_running": true
# }
```

### 3.2 세션 상태 확인

```bash
curl http://localhost:8000/api/auto-trading/status/session-1234567890

# Response:
# {
#   "session_id": "session-1234567890",
#   "status": "RUNNING",
#   "started_at": "2025-01-18T10:30:00",
#   "is_running": true
# }
```

### 3.3 열린 포지션 조회

```bash
curl http://localhost:8000/api/auto-trading/positions/session-1234567890

# Response:
# [
#   {
#     "position_id": "POS-KRW-BTC-1234567890",
#     "ticker": "KRW-BTC",
#     "pattern_type": "A",
#     "entry_price": 50000000,
#     "entry_amount_krw": 1000000,
#     "current_price": 50010000,
#     "profit_pct": 0.02,
#     "profit_krw": 200,
#     "hold_seconds": 5.2,
#     "stop_loss": 49975000,
#     "take_profit": 50500000,
#     "status": "ENTERED"
#   }
# ]
```

### 3.4 거래 기록 조회

```bash
# 최근 20개 거래
curl http://localhost:8000/api/auto-trading/history/session-1234567890?limit=20

# KRW-BTC만 필터
curl "http://localhost:8000/api/auto-trading/history/session-1234567890?limit=20&ticker=KRW-BTC"

# Response:
# [
#   {
#     "position_id": "POS-KRW-BTC-1234567890",
#     "ticker": "KRW-BTC",
#     "pattern_type": "A",
#     "entry_price": 50000000,
#     "exit_price": 50500000,
#     "profit_pct": 1.0,
#     "profit_krw": 10000,
#     "hold_seconds": 12.5,
#     "exit_reason": "TP_HIT",
#     "entry_time": "2025-01-18T10:30:00",
#     "exit_time": "2025-01-18T10:30:12"
#   }
# ]
```

### 3.5 패턴별 통계

```bash
curl http://localhost:8000/api/auto-trading/patterns/session-1234567890

# Response:
# [
#   {
#     "pattern_type": "A",
#     "total_trades": 10,
#     "winning_trades": 8,
#     "losing_trades": 2,
#     "win_rate": 80.0,
#     "avg_profit_pct": 0.75,
#     "avg_hold_seconds": 15.2
#   },
#   {
#     "pattern_type": "B",
#     "total_trades": 5,
#     "winning_trades": 3,
#     "losing_trades": 2,
#     "win_rate": 60.0,
#     "avg_profit_pct": 0.5,
#     "avg_hold_seconds": 22.1
#   },
#   {
#     "pattern_type": "C",
#     "total_trades": 3,
#     "winning_trades": 3,
#     "losing_trades": 0,
#     "win_rate": 100.0,
#     "avg_profit_pct": 1.2,
#     "avg_hold_seconds": 10.5
#   }
# ]
```

### 3.6 전체 통계

```bash
curl http://localhost:8000/api/auto-trading/stats/session-1234567890

# Response:
# {
#   "session_id": "session-1234567890",
#   "is_running": true,
#   "started_at": "2025-01-18T10:30:00",
#   "open_positions": 2,
#   "closed_positions": 18,
#   "total_positions": 20,
#   "winning_trades": 14,
#   "losing_trades": 4,
#   "win_rate": 77.78,
#   "total_pnl_krw": 250000,
#   "avg_profit_pct": 0.75,
#   "patterns": {
#     "A": {"count": 10, "win_rate": 80, "avg_profit_pct": 0.75},
#     "B": {"count": 5, "win_rate": 60, "avg_profit_pct": 0.5},
#     "C": {"count": 3, "win_rate": 100, "avg_profit_pct": 1.2}
#   },
#   "exit_breakdown": {
#     "take_profit": {"count": 12, "rate": 66.67},
#     "stop_loss": {"count": 4, "rate": 22.22},
#     "time_limit": {"count": 2, "rate": 11.11}
#   }
# }
```

### 3.7 청산 상세 통계

```bash
curl http://localhost:8000/api/auto-trading/exit-stats/session-1234567890

# Response:
# {
#   "total_exits": 18,
#   "tp_exits": 12,
#   "tp_exit_rate": 66.67,
#   "sl_exits": 4,
#   "sl_exit_rate": 22.22,
#   "time_exits": 2,
#   "time_exit_rate": 11.11,
#   "winning_exits": 14,
#   "win_rate": 77.78,
#   "avg_profit_pct": 0.85
# }
```

### 3.8 거래 일시 중지

```bash
curl -X POST http://localhost:8000/api/auto-trading/pause/session-1234567890

# Response:
# {
#   "session_id": "session-1234567890",
#   "status": "PAUSED",
#   "started_at": "2025-01-18T10:30:00",
#   "is_running": false
# }
```

### 3.9 거래 재개

```bash
curl -X POST http://localhost:8000/api/auto-trading/resume/session-1234567890

# Response:
# {
#   "session_id": "session-1234567890",
#   "status": "RUNNING",
#   "started_at": "2025-01-18T10:30:00",
#   "is_running": true
# }
```

### 3.10 거래 중지

```bash
curl -X POST http://localhost:8000/api/auto-trading/stop/session-1234567890

# Response:
# {
#   "session_id": "session-1234567890",
#   "status": "STOPPED",
#   "started_at": "2025-01-18T10:30:00",
#   "is_running": false
# }
#
# (모든 열린 포지션이 자동으로 청산됨)
```

### 3.11 헬스 체크

```bash
curl http://localhost:8000/api/auto-trading/health

# Response:
# {
#   "status": "ok",
#   "timestamp": "2025-01-18T10:35:00"
# }
```

---

## 4. Python 클라이언트 예시

```python
import requests
import json

BASE_URL = "http://localhost:8000/api/auto-trading"

class AutoTradingClient:
    """자동 매매 REST 클라이언트"""

    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url

    def start_session(self, position_size=0.35, max_positions=5):
        """새 세션 시작"""
        data = {
            "enabled_coins": None,
            "position_size_pct": position_size,
            "max_positions": max_positions,
            "max_daily_trades": 100
        }
        resp = requests.post(f"{self.base_url}/start", json=data)
        return resp.json()

    def get_status(self, session_id: str):
        """세션 상태 조회"""
        resp = requests.get(f"{self.base_url}/status/{session_id}")
        return resp.json()

    def get_positions(self, session_id: str):
        """열린 포지션 조회"""
        resp = requests.get(f"{self.base_url}/positions/{session_id}")
        return resp.json()

    def get_history(self, session_id: str, limit: int = 100, ticker: str = None):
        """거래 기록 조회"""
        params = {"limit": limit}
        if ticker:
            params["ticker"] = ticker
        resp = requests.get(f"{self.base_url}/history/{session_id}", params=params)
        return resp.json()

    def get_stats(self, session_id: str):
        """세션 통계 조회"""
        resp = requests.get(f"{self.base_url}/stats/{session_id}")
        return resp.json()

    def pause(self, session_id: str):
        """거래 일시 중지"""
        resp = requests.post(f"{self.base_url}/pause/{session_id}")
        return resp.json()

    def resume(self, session_id: str):
        """거래 재개"""
        resp = requests.post(f"{self.base_url}/resume/{session_id}")
        return resp.json()

    def stop(self, session_id: str):
        """거래 중지"""
        resp = requests.post(f"{self.base_url}/stop/{session_id}")
        return resp.json()

# 사용 예시
if __name__ == "__main__":
    client = AutoTradingClient()

    # 1. 세션 시작
    resp = client.start_session(position_size=0.35, max_positions=5)
    session_id = resp["session_id"]
    print(f"✅ 세션 시작: {session_id}")

    # 2. 거래 대기
    import time
    time.sleep(60)

    # 3. 통계 확인
    stats = client.get_stats(session_id)
    print(f"💰 총 수익: {stats['total_pnl_krw']:,.0f} KRW")
    print(f"📊 승률: {stats['win_rate']:.1f}%")
    print(f"📈 거래수: {stats['closed_positions']}")

    # 4. 거래 중지
    client.stop(session_id)
    print("🛑 거래 중지")
```

---

## 5. 실시간 모니터링

### WebSocket 상태 모니터링

```python
import asyncio

async def monitor_session(session_id: str, interval: int = 5):
    """세션 실시간 모니터링"""
    client = AutoTradingClient()

    while True:
        stats = client.get_stats(session_id)
        positions = client.get_positions(session_id)

        print(f"\n📊 {'='*50}")
        print(f"⏰ 현재 시간: {datetime.now().strftime('%H:%M:%S')}")
        print(f"💾 세션: {session_id}")
        print(f"💰 총 수익: {stats['total_pnl_krw']:,.0f} KRW")
        print(f"📈 승률: {stats['win_rate']:.1f}%")
        print(f"🔓 열린 포지션: {stats['open_positions']}")
        print(f"✅ 종료된 거래: {stats['closed_positions']}")

        for pos in positions:
            print(f"\n  {pos['ticker']} ({pos['pattern_type']})")
            print(f"    진입: {pos['entry_price']:,.0f}")
            print(f"    현재: {pos['current_price']:,.0f}")
            print(f"    손익: {pos['profit_pct']:+.2f}% ({pos['profit_krw']:+,.0f})")
            print(f"    보유: {pos['hold_seconds']:.1f}초")

        await asyncio.sleep(interval)

# 실행
asyncio.run(monitor_session("session-1234567890", interval=5))
```

---

## 6. 에러 처리

```python
import requests
from requests.exceptions import RequestException

def safe_api_call(method: str, endpoint: str, **kwargs):
    """안전한 API 호출"""
    try:
        url = f"http://localhost:8000{endpoint}"

        if method == "GET":
            resp = requests.get(url, **kwargs, timeout=10)
        elif method == "POST":
            resp = requests.post(url, **kwargs, timeout=10)
        else:
            raise ValueError(f"Unsupported method: {method}")

        resp.raise_for_status()
        return resp.json()

    except requests.exceptions.Timeout:
        print(f"⏱️ 타임아웃: {endpoint}")
        return None
    except requests.exceptions.ConnectionError:
        print(f"❌ 연결 실패: API 서버 확인")
        return None
    except requests.exceptions.HTTPError as e:
        print(f"🚫 HTTP 에러: {e.response.status_code}")
        return None
    except RequestException as e:
        print(f"⚠️ 요청 에러: {str(e)}")
        return None
```

---

## 7. 트러블슈팅

### 문제: API 응답 없음

```
해결책:
1. FastAPI 서버 실행 확인: ps aux | grep uvicorn
2. 포트 8000 사용 확인: netstat -tuln | grep 8000
3. 서버 로그 확인: tail -f logs/auto_trading.log
```

### 문제: 거래 진입 안 됨

```
확인사항:
1. 거래 시간 확인 (trading_window_start/end)
2. 종목 당 최대 진입 횟수 초과 확인
3. 거래 가능 잔액 확인 (position_size_pct)
4. 금지 패턴 필터 통과 확인
```

### 문제: 높은 손실률

```
분석 방법:
1. Pattern별 성공률 확인: /patterns 엔드포인트
2. 스프레드 확인: 0.3% 이하 종목만
3. 거래 기록 분석: /history 엔드포인트
4. 청산 방식별 분석: /exit-stats 엔드포인트
```

---

## 8. 다음 단계

- [ ] 데이터베이스 트레이드 저장
- [ ] 실시간 웹 대시보드 (WebSocket UI)
- [ ] 알림 시스템 (Telegram/Discord)
- [ ] 백테스트 엔진
- [ ] 종목 자동 스크리닝

---

**최종 업데이트**: 2025-01-18
**시스템 버전**: 2.0.0 (Phase 1-3 완성)
**상태**: 프로덕션 테스트 준비 완료
