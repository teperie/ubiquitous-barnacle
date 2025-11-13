# 자동 매매 기능 - 완전한 코드 흐름 분석

**Date**: 2025-11-13
**Version**: 3.0.0

---

## 🏗️ 아키텍처 계층 구조

```
┌─────────────────────────────────────────────────────┐
│         HTTP 요청 (curl, Python, Web)              │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│   FastAPI Interface Layer                           │
│   src/interfaces/http/controllers/                  │
│   auto_trading_controller.py                        │
│                                                     │
│   ✓ 6개 엔드포인트                                  │
│   ✓ Pydantic 스키마 검증                           │
│   ✓ 의존성 주입                                    │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│   Application Layer (Use Cases)                     │
│   src/application/use_cases/auto_trading/           │
│                                                     │
│   ✓ StartAutoTradingUseCase                        │
│   ✓ StopAutoTradingUseCase                         │
│   ✓ PauseAutoTradingUseCase                        │
│   ✓ ResumeAutoTradingUseCase                       │
│   ✓ GetAutoTradingStatusUseCase                    │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│   Domain Layer (Business Logic)                     │
│   src/domain/services/                              │
│                                                     │
│   ✓ AutoTradingManager                             │
│   ✓ MarketAnalyzer                                 │
│   ✓ TradingService                                 │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│   Config & DI Layer                                 │
│   src/config/di_container.py                        │
│                                                     │
│   ✓ 의존성 등록                                    │
│   ✓ 싱글톤/팩토리 관리                             │
└─────────────────────────────────────────────────────┘
```

---

## 🚀 API 요청부터 응답까지의 완전한 흐름

### 1️⃣ 사용자가 API 호출 (HTTP Request)

```bash
curl -X POST "http://localhost:8000/api/auto-trading/start" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "초단타 스캘핑",
    "strategy_type": "scalping",
    "amount_per_trade": 100000,
    "frequency": "15m",
    "min_confidence": 75
  }'
```

**요청 흐름**:
```
HTTP POST Request
    ↓
FastAPI Router Matching
    ↓
Request Body Parsing (JSON)
    ↓
Pydantic Schema Validation
    ↓
Dependencies Injection (get_di_container)
    ↓
Controller Handler 실행
```

---

### 2️⃣ FastAPI Controller 레이어

**파일**: `src/interfaces/http/controllers/auto_trading_controller.py`

```python
@router.post("/start")
async def start_auto_trading(
    request_data: StartAutoTradingRequestSchema,
    use_case: StartAutoTradingUseCase = Depends(get_start_auto_trading_use_case)
) -> AutoTradingResponseSchema:
    """
    Step 1: Request Validation (Pydantic 자동 검증)
    """
    # StartAutoTradingRequestSchema가 모든 필드를 검증함
    # - name: 필수, 공백 불가
    # - strategy_type: scalping/swing/safe 중 하나
    # - amount_per_trade: 5000-1000000 사이
    # - frequency: 1m,5m,15m,30m,1h,4h,1d 중 하나
    # - min_confidence: 0-100 사이

    """
    Step 2: Use Case 의존성 주입
    """
    # get_start_auto_trading_use_case() 함수가:
    # 1. DI 컨테이너에서 StartAutoTradingUseCase 가져옴
    # 2. StartAutoTradingUseCase는 AutoTradingManager를 주입받음

    """
    Step 3: Request 객체 생성
    """
    request = StartAutoTradingRequest(
        name=request_data.name,
        strategy_type=request_data.strategy_type,
        amount_per_trade=request_data.amount_per_trade,
        # ... 나머지 필드
    )

    """
    Step 4: Use Case 실행
    """
    result = use_case.execute(request)

    """
    Step 5: Response 생성
    """
    return AutoTradingResponseSchema(
        session_id=result.session_id,
        status=result.status,
        config=result.config,
        message=result.message
    )
```

**검증 체인**:
```
JSON String
    ↓
JSON Parser (FastAPI)
    ↓
Pydantic Schema (필드 검증)
    ↓
Type Coercion (str → float, int)
    ↓
Custom Validators
    ↓
StartAutoTradingRequestSchema 인스턴스
```

---

### 3️⃣ Use Case 레이어

**파일**: `src/application/use_cases/auto_trading/start_auto_trading_use_case.py`

```python
class StartAutoTradingUseCase:
    """자동 매매 시작 비즈니스 로직"""

    def __init__(self, manager: AutoTradingManager):
        self.manager = manager  # 의존성 주입

    def execute(self, request: StartAutoTradingRequest) -> StartAutoTradingResult:
        """
        Step 1: 입력 검증 (비즈니스 규칙)
        """
        self._validate_request(request)
        # - name 필수 확인
        # - strategy_type 유효성 확인
        # - amount_per_trade 범위 확인 (5000-1000000)
        # - frequency 형식 확인
        # - min_confidence 범위 확인 (0-100)

        """
        Step 2: Frequency 문자열을 Enum으로 변환
        """
        frequency_enum = self._parse_frequency(request.frequency)
        # "15m" → TradingFrequency.EVERY_15MIN

        """
        Step 3: 도메인 설정 객체 생성
        """
        config = AutoTradingConfig(
            name=request.name,
            strategy_type=request.strategy_type,
            amount_per_trade=request.amount_per_trade,
            max_daily_trades=request.max_daily_trades,
            max_daily_loss=request.max_daily_loss,
            frequency=frequency_enum,
            min_confidence=request.min_confidence,
            # ... 나머지 필드
        )

        """
        Step 4: 도메인 서비스 호출 (세션 생성)
        """
        session = self.manager.create_session(config)
        # AutoTradingManager가 세션을 메모리에 생성
        # session.id = UUID 형식
        # session.status = AutoTradingStatus.IDLE

        """
        Step 5: 세션 시작
        """
        started_session = self.manager.start_session(session.id)
        # session.status = AutoTradingStatus.RUNNING
        # session.start_time = 현재 시간
        # Event: "on_status_change" 발생

        """
        Step 6: 결과 객체 생성 및 반환
        """
        result = StartAutoTradingResult(
            session=started_session,
            message=f"자동 매매 '{request.name}' 시작됨"
        )
        return result
```

**Use Case 역할**:
```
Request 받음
    ↓
입력 검증 (비즈니스 규칙)
    ↓
타입 변환 (문자열 → Enum)
    ↓
도메인 객체 생성
    ↓
도메인 서비스 호출
    ↓
Result 객체 생성 및 반환
```

---

### 4️⃣ Domain Layer (AutoTradingManager)

**파일**: `src/domain/services/auto_trading_manager.py`

```python
class AutoTradingManager:
    """자동 매매 세션 관리"""

    def __init__(self):
        self.sessions: Dict[str, AutoTradingSession] = {}
        self.active_session: Optional[AutoTradingSession] = None
        self.callbacks: Dict[str, List[Callable]] = {}
        self._tasks: Dict[str, asyncio.Task] = {}

    def create_session(self, config: AutoTradingConfig) -> AutoTradingSession:
        """
        Step 1: 설정 검증
        """
        self._validate_config(config)
        # - 거래 금액 검증
        # - 신뢰도 범위 검증
        # - 분산 한도 검증

        """
        Step 2: 세션 객체 생성
        """
        session = AutoTradingSession(
            id=str(uuid4()),  # 고유 ID 생성
            config=config,
            status=AutoTradingStatus.IDLE,
            total_trades=0,
            daily_trades=0,
            active_positions=[]
        )

        """
        Step 3: 세션 저장
        """
        self.sessions[session.id] = session
        # 메모리 딕셔너리에 저장
        # 나중에 조회할 때 사용

        """
        Step 4: 세션 반환
        """
        return session

    def start_session(self, session_id: str) -> AutoTradingSession:
        """
        Step 1: 세션 조회
        """
        if session_id not in self.sessions:
            raise ValueError(f"Session {session_id} not found")

        session = self.sessions[session_id]

        """
        Step 2: 기존 활성 세션 중지
        """
        if self.active_session and self.active_session.id != session_id:
            self.stop_session(self.active_session.id)

        """
        Step 3: 세션 상태 변경
        """
        session.status = AutoTradingStatus.RUNNING
        session.start_time = datetime.utcnow()
        self.active_session = session

        """
        Step 4: 이벤트 발생
        """
        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "running"
        })
        # 등록된 콜백 함수 실행

        """
        Step 5: 백그라운드 작업 시작 (향후 구현)
        """
        # task = asyncio.create_task(self._run_trading_loop(session_id))
        # self._tasks[session_id] = task

        return session

    def record_trade(self, session_id: str, ticker: str, profit: float):
        """거래 기록"""
        session = self.sessions[session_id]
        session.add_trade(ticker, profit)

        # 이벤트 발생
        self._emit_event("on_trade", {
            "session_id": session_id,
            "ticker": ticker,
            "profit": profit
        })

    def pause_session(self, session_id: str) -> AutoTradingSession:
        """세션 일시중지"""
        session = self.sessions[session_id]
        session.status = AutoTradingStatus.PAUSED

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "paused"
        })
        return session

    def resume_session(self, session_id: str) -> AutoTradingSession:
        """세션 재개"""
        session = self.sessions[session_id]
        session.status = AutoTradingStatus.RUNNING

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "running"
        })
        return session

    def stop_session(self, session_id: str) -> AutoTradingSession:
        """세션 중지"""
        session = self.sessions[session_id]

        # 백그라운드 작업 취소
        if session_id in self._tasks:
            task = self._tasks[session_id]
            if not task.done():
                task.cancel()
            del self._tasks[session_id]

        # 모든 포지션 청산
        session.active_positions.clear()

        # 세션 상태 변경
        session.status = AutoTradingStatus.STOPPED
        session.end_time = datetime.utcnow()

        if self.active_session and self.active_session.id == session_id:
            self.active_session = None

        self._emit_event("on_status_change", {
            "session_id": session_id,
            "status": "stopped"
        })
        return session
```

**세션 상태 머신**:
```
IDLE (생성)
  ↓
  START
  ↓
RUNNING (활성)
  ↓
  ├─ PAUSE → PAUSED (일시중지)
  │           ↓
  │         RESUME
  │           ↓
  │         RUNNING
  │
  └─ STOP → STOPPED (중지)

에러 발생 시 → ERROR
```

---

### 5️⃣ Data Model Layer (AutoTradingSession)

**파일**: `src/domain/services/auto_trading_manager.py`

```python
@dataclass
class AutoTradingSession:
    """자동 매매 세션"""
    id: str                              # 고유 ID (UUID)
    config: AutoTradingConfig            # 설정 정보
    status: AutoTradingStatus            # 현재 상태

    # 통계
    total_trades: int = 0                # 전체 거래 수
    total_profit: float = 0.0            # 전체 수익
    total_loss: float = 0.0              # 전체 손실
    daily_trades: int = 0                # 오늘 거래 수
    daily_profit: float = 0.0            # 오늘 수익
    daily_loss: float = 0.0              # 오늘 손실

    # 상태
    active_positions: List[str] = None   # 현재 보유 코인
    last_trade_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None

    def is_active(self) -> bool:
        """활성 세션인지 확인"""
        return self.status == AutoTradingStatus.RUNNING

    def can_trade(self) -> bool:
        """거래 가능한지 확인"""
        return (
            self.is_active() and
            self.daily_trades < self.config.max_daily_trades and
            self.daily_loss > self.config.max_daily_loss
        )

    def get_roi(self) -> float:
        """ROI 계산"""
        total_gain_loss = self.total_profit + self.total_loss
        if total_gain_loss == 0:
            return 0.0
        return (self.total_profit / total_gain_loss) * 100
```

---

### 6️⃣ DI Container (의존성 주입)

**파일**: `src/config/di_container.py`

```python
def setup_di_container(...) -> DIContainer:
    """DI 컨테이너 설정"""
    container = get_di_container()

    # 1. AutoTradingManager를 싱글톤으로 등록
    auto_trading_manager = AutoTradingManager()
    container.register_singleton("auto_trading_manager", auto_trading_manager)

    # 2. Use Cases를 팩토리로 등록
    def create_start_auto_trading_use_case():
        return StartAutoTradingUseCase(
            manager=container.get("auto_trading_manager")
        )

    container.register_factory(
        "start_auto_trading_use_case",
        create_start_auto_trading_use_case
    )

    return container
```

**의존성 해결 흐름**:
```
Controller에서 StartAutoTradingUseCase 요청
    ↓
DI Container의 팩토리 함수 호출
    ↓
AutoTradingManager (싱글톤) 가져오기
    ↓
StartAutoTradingUseCase 생성
    ↓
Controller에 주입
```

---

## 📊 시간대별 흐름도

### 0. 애플리케이션 시작

```
main.py 실행
    ↓
create_app() 호출
    ↓
DI Container 초기화
    ├─ AutoTradingManager (싱글톤) 생성
    ├─ 팩토리 함수 등록
    └─ 준비 완료
    ↓
FastAPI 라우터 등록
    ├─ auto_trading_controller 라우터
    └─ 6개 엔드포인트 매핑
    ↓
Server 시작 (0.0.0.0:8000)
```

### 1. 초단타 세션 시작 (T=0초)

```
User API 호출
    ↓ (1ms)
FastAPI → Pydantic 검증
    ↓ (2ms)
Controller → Use Case 호출
    ↓ (1ms)
Use Case → 설정 검증
    ↓ (1ms)
Use Case → AutoTradingManager.create_session()
    ├─ 세션 객체 생성
    ├─ 메모리에 저장
    └─ 상태: IDLE
    ↓ (1ms)
Use Case → AutoTradingManager.start_session()
    ├─ 상태: RUNNING
    ├─ 시작 시간 기록
    ├─ 이벤트: on_status_change 발생
    └─ 활성 세션으로 등록
    ↓ (1ms)
Response 생성 및 반환
    ↓
User가 session_id 수신 (약 10ms)
```

### 2. 거래 모니터링 (T=15분 주기)

```
15분마다 자동으로:

MarketAnalyzer 시작 (향후 구현)
    ↓
모든 코인 분석
    ├─ RSI 계산
    ├─ MACD 계산
    ├─ 점수 계산
    └─ 순위 매김
    ↓
신뢰도 75% 이상인 코인 찾음
    ↓
거래 가능한지 확인
    ├─ 일일 거래 수 < 20?
    ├─ 일일 손실 > -300,000?
    └─ 세션 활성 상태?
    ↓
TradingService.execute_buy_order()
    ├─ 100,000원으로 매수
    └─ Order 생성
    ↓
AutoTradingManager.record_trade()
    ├─ 거래 기록
    ├─ 통계 업데이트
    └─ 이벤트: on_trade 발생
    ↓
1.5% 수익 또는 0.5% 손실 시 자동 정산
    ├─ 익절 또는 손절
    └─ 수익/손실 반영
```

### 3. 상태 조회 (T=언제든지)

```
User: GET /api/auto-trading/status/{session_id}
    ↓
Controller → Use Case 호출
    ↓
AutoTradingManager.get_session()
    ├─ 세션 메모리 조회
    └─ 현재 상태 반환
    ↓
결과 객체 생성
    ├─ session_id
    ├─ status: "running"
    ├─ statistics:
    │   ├─ total_trades: 5
    │   ├─ total_profit: 125,000
    │   ├─ roi: 11.0%
    │   └─ ...
    └─ config: {...}
    ↓
Response 반환 (약 5ms)
```

### 4. 세션 제어 (Pause/Resume/Stop)

```
일시중지 요청
    ↓
Controller → PauseAutoTradingUseCase
    ↓
AutoTradingManager.pause_session()
    ├─ 상태: RUNNING → PAUSED
    ├─ 포지션: 유지
    └─ 이벤트: on_status_change
    ↓
Response: {"status": "paused"}

---

재개 요청
    ↓
Controller → ResumeAutoTradingUseCase
    ↓
AutoTradingManager.resume_session()
    ├─ 상태: PAUSED → RUNNING
    └─ 이벤트: on_status_change
    ↓
Response: {"status": "running"}

---

중지 요청
    ↓
Controller → StopAutoTradingUseCase
    ↓
AutoTradingManager.stop_session()
    ├─ 포지션 청산
    ├─ 상태: RUNNING → STOPPED
    ├─ 종료 시간 기록
    └─ 이벤트: on_status_change
    ↓
Response: {
  "status": "stopped",
  "total_trades": 5,
  "total_profit": 125000,
  "roi": 11.0
}
```

---

## 🔄 메모리 상태 변화

### 초단타 세션 생성 시

```
Before:
{
  sessions: {},
  active_session: None
}

After create_session():
{
  sessions: {
    "550e8400-e29b-41d4-a716-446655440000": AutoTradingSession(
      id="550e8400-e29b-41d4-a716-446655440000",
      status=IDLE,
      config=AutoTradingConfig(...)
    )
  },
  active_session: None
}

After start_session():
{
  sessions: {
    "550e8400-e29b-41d4-a716-446655440000": AutoTradingSession(
      id="550e8400-e29b-41d4-a716-446655440000",
      status=RUNNING,
      config=AutoTradingConfig(...)
    )
  },
  active_session: "550e8400-e29b-41d4-a716-446655440000"
}
```

### 거래 기록 후

```
After record_trade(session_id, "KRW-BTC", 45000):
{
  sessions: {
    "550e8400-e29b-41d4-a716-446655440000": AutoTradingSession(
      total_trades: 1,
      daily_trades: 1,
      total_profit: 45000,
      daily_profit: 45000,
      last_trade_time: 2025-11-13 14:30:00
    )
  }
}

After record_trade(session_id, "KRW-ETH", -5000):
{
  sessions: {
    "550e8400-e29b-41d4-a716-446655440000": AutoTradingSession(
      total_trades: 2,
      daily_trades: 2,
      total_profit: 45000,
      total_loss: -5000,
      daily_profit: 45000,
      daily_loss: -5000,
      roi: 900.0% (45000 / 5000 * 100)
    )
  }
}
```

---

## 🎯 핵심 디자인 패턴

### 1. Layered Architecture (계층형 아키텍처)

```
HTTP Layer (Controller)
    ↓ (Request/Response)
Application Layer (Use Cases)
    ↓ (Business Logic)
Domain Layer (Services & Models)
    ↓ (Core Logic)
Memory Storage (Session Dict)
```

각 계층은:
- 독립적 책임을 가짐
- 아래 계층에만 의존
- 테스트 가능
- 변경에 영향 최소화

### 2. Dependency Injection (의존성 주입)

```
Container
    ├─ AutoTradingManager (Singleton)
    └─ StartAutoTradingUseCase (Factory)
           ├─ Requires: AutoTradingManager
           └─ Container에서 자동 주입

Benefits:
- 느슨한 결합 (Loose Coupling)
- 테스트 용이 (Mock 주입 가능)
- 단일 책임 원칙 (SRP)
```

### 3. Command Pattern (Use Cases)

```
StartAutoTradingUseCase.execute(Request) → Result

Benefits:
- 요청을 객체로 캡슐화
- 실행 취소 가능성
- 요청 큐잉 가능
- 로깅/모니터링 쉬움
```

### 4. State Machine (상태 머신)

```
IDLE ──start──→ RUNNING ──pause──→ PAUSED
              ↑    ↓          ↑    ↓
              │  stop     resume  │
              │    ↓             ↓
              └─ STOPPED ←─────┘

Benefits:
- 명확한 상태 전이
- 유효하지 않은 전이 방지
- 비즈니스 로직 단순화
```

### 5. Observer Pattern (Events)

```
AutoTradingManager
    ├─ callbacks["on_trade"] = [func1, func2, ...]
    ├─ callbacks["on_status_change"] = [func3, func4, ...]
    └─ _emit_event(event, data) → 모든 콜백 실행

Benefits:
- 느슨한 결합
- 실시간 이벤트 처리
- 확장 가능 (새 콜백 추가 쉬움)
```

---

## 📝 주요 파일 역할 정리

| 파일 | 계층 | 역할 | 책임 |
|------|------|------|------|
| auto_trading_controller.py | Interface | HTTP 엔드포인트 | 요청/응답 처리 |
| start_auto_trading_use_case.py | Application | 비즈니스 로직 | 워크플로 조율 |
| auto_trading_manager.py | Domain | 핵심 서비스 | 세션 관리 |
| di_container.py | Config | 의존성 관리 | 객체 생성/주입 |
| trading.py | Domain Models | 데이터 모델 | 도메인 객체 |

---

## 🔗 호출 시퀀스 다이어그램

```
Client
  │
  ├─ POST /api/auto-trading/start
  │   │
  │   ├─→ FastAPI Router
  │   │     │
  │   │     ├─→ Pydantic Validation
  │   │     │
  │   │     ├─→ DI Container
  │   │     │    └─ StartAutoTradingUseCase 가져오기
  │   │     │
  │   │     ├─→ Controller.start_auto_trading()
  │   │     │    │
  │   │     │    ├─→ StartAutoTradingRequest 생성
  │   │     │    │
  │   │     │    ├─→ UseCase.execute(request)
  │   │     │    │    │
  │   │     │    │    ├─→ _validate_request()
  │   │     │    │    │
  │   │     │    │    ├─→ _parse_frequency()
  │   │     │    │    │
  │   │     │    │    ├─→ AutoTradingConfig 생성
  │   │     │    │    │
  │   │     │    │    ├─→ Manager.create_session(config)
  │   │     │    │    │    └─ 세션 생성 & 저장
  │   │     │    │    │
  │   │     │    │    └─→ Manager.start_session(session.id)
  │   │     │    │         └─ 상태: IDLE → RUNNING
  │   │     │    │
  │   │     │    └─→ StartAutoTradingResult 생성
  │   │     │
  │   │     └─→ AutoTradingResponseSchema 생성
  │   │
  │   └─← JSON Response (200 OK)
  │
  ├─ GET /api/auto-trading/status/{session_id}
  │   └─→ GetAutoTradingStatusUseCase
  │       └─→ Manager.get_session()
  │           └─ 메모리에서 조회
  │
  └─ POST /api/auto-trading/stop/{session_id}
      └─→ StopAutoTradingUseCase
          └─→ Manager.stop_session()
              └─ 포지션 청산 & 상태 변경
```

---

## 💡 흐름 요약

```
1. API 호출
   ↓
2. 요청 검증 (타입 + 비즈니스 규칙)
   ↓
3. Use Case 실행 (비즈니스 로직)
   ↓
4. Domain Service 호출 (핵심 기능)
   ↓
5. 메모리에 상태 저장
   ↓
6. 이벤트 발생 (콜백 실행)
   ↓
7. 응답 생성 및 반환
```

---

**Status**: ✅ 완벽한 코드 흐름 분석
**Date**: 2025-11-13
