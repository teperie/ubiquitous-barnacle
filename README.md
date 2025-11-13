# Upbit Trading Bot - Monorepo

🤖 **Automated cryptocurrency trading bot for Upbit exchange** with FastAPI backend, web dashboard, and multiple trading strategies.

**Version**: 1.0.1 | **License**: MIT | **Type**: Monorepo

업비트 자동 거래 프로그램입니다. Python FastAPI 기반으로 제작되었으며, 다양한 거래 전략을 쉽게 커스터마이징할 수 있습니다.

## 주요 기능

### 거래 기능
- 자동 매수/매도 실행
- 시장가/지정가 주문 지원
- 손절매/익절매 자동화
- 실전/모의 거래 모드 전환
- 포트폴리오 관리 및 추적

### 전략 시스템
- 쉬운 전략 커스터마이징 (BaseStrategy 상속)
- 5가지 기본 전략 제공:
  - 변동성 돌파 전략 (Volatility Breakout)
  - 이동평균 크로스오버 (MA Crossover)
  - RSI 전략
  - 볼린저 밴드 전략
  - 커스텀 템플릿
- 전략별 파라미터 설정
- 다중 전략 동시 실행

### 백테스팅
- 과거 데이터로 전략 검증
- 수익률, 승률, MDD, 샤프 비율 계산
- 거래 내역 및 자산 곡선 시각화
- 백테스트 결과 저장 및 비교

### 웹 UI
- 실시간 가격 모니터링
- 포트폴리오 현황
- 거래 내역 조회
- 전략 관리
- 실시간 알림

### 데이터 관리
- SQLite 데이터베이스
- 거래 내역 저장
- 포트폴리오 스냅샷
- 전략 실행 로그

## 기술 스택

- **Backend**: Python 3.10+, FastAPI
- **Database**: SQLite
- **API**: pyupbit (Upbit API 래퍼)
- **Frontend**: HTML/CSS/JavaScript (WebSocket)
- **Logging**: Loguru
- **Technical Analysis**: pandas, numpy

## 프로젝트 구조 (모노레포)

```
ubiquitous-barnacle/          # 모노레포 루트
├── packages/
│   ├── server/                # FastAPI 백엔드 패키지
│   │   ├── backend/
│   │   │   ├── api/           # Upbit API 클라이언트
│   │   │   ├── database/      # 데이터베이스 모델 & 리포지토리
│   │   │   ├── strategies/    # 거래 전략들
│   │   │   ├── trading/       # 거래 실행 엔진
│   │   │   ├── utils/         # 유틸리티 함수
│   │   │   └── web/           # FastAPI 웹 서버
│   │   ├── config/            # YAML 설정 파일
│   │   ├── main.py            # 서버 진입점
│   │   ├── requirements.txt    # Python 의존성
│   │   ├── API_REFERENCE.md   # 완전한 API 문서
│   │   ├── .claude/           # Claude Code 설정
│   │   └── package.json       # 패키지 설정
│   └── web/                   # 웹 프론트엔드 패키지
│       ├── frontend/
│       │   ├── index.html     # 간단한 대시보드
│       │   ├── dashboard.html # 고급 대시보드
│       │   ├── app.js        # JavaScript 로직
│       │   └── README.md
│       └── package.json       # 패키지 설정
├── docs/                      # 추가 문서
├── package.json               # 모노레포 루트 config
├── README.md                  # 이 파일
├── LICENSE                    # MIT 라이선스
├── CHANGELOG.md               # 버전 히스토리
├── QUICK_START.md             # 빠른 시작 가이드
├── STRATEGY_GUIDE.md          # 전략 상세 가이드
└── AUTO_TRADING_GUIDE.md      # 자동 매매 가이드
```

### 모노레포 구조의 장점
✅ **단일 저장소** - 서버와 프론트엔드를 함께 관리
✅ **일관성** - 통일된 의존성 및 설정
✅ **용이한 배포** - 함께 버전 관리 및 배포
✅ **협업 용이** - 팀원들이 같은 저장소에서 작업

## 설치 방법

### 1. 저장소 클론
```bash
git clone https://github.com/your-username/ubiquitous-barnacle.git
cd ubiquitous-barnacle
```

### 2. 가상환경 생성 (권장)
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. 의존성 설치
```bash
# 백엔드 의존성 설치
cd packages/server
pip install -r requirements.txt
```

### 4. 환경 변수 설정
`.env.example`을 복사하여 `.env` 파일을 만들고 API 키를 입력하세요.

```bash
cd packages/server
cp .env.example .env
```

`.env` 파일 수정:
```env
UPBIT_ACCESS_KEY=your_access_key_here
UPBIT_SECRET_KEY=your_secret_key_here
TRADING_MODE=simulation  # 실전: real, 모의: simulation
```

**경고**: 처음에는 반드시 `TRADING_MODE=simulation`으로 설정하여 테스트하세요!

## 사용 방법

### 1. 서버 실행

```bash
cd packages/server
python main.py
```

서버가 `http://localhost:8000`에서 실행됩니다.

### 2. 웹 UI 접속

브라우저에서 `packages/web/frontend/dashboard.html` 파일을 열거나, 다음 명령어로 간단한 HTTP 서버를 실행:

```bash
cd packages/web
python -m http.server 8080
```

그리고 `http://localhost:8080/frontend/dashboard.html`에 접속하세요.

### 3. API 문서 확인

FastAPI 자동 생성 문서:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- 완전한 API 참고: [API_REFERENCE.md](packages/server/API_REFERENCE.md)

## 전략 커스터마이징

### 새로운 전략 만들기

1. `backend/strategies/custom_template.py`를 복사하여 새 파일 생성
2. 클래스 이름 변경
3. `should_buy()` 및 `should_sell()` 메서드 구현

**예시**:

```python
from backend.strategies.base_strategy import BaseStrategy
from typing import Tuple
import pandas as pd

class MyStrategy(BaseStrategy):
    def __init__(self, ticker: str, params: dict = None, upbit_client=None):
        default_params = {
            "threshold": 5.0
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="My Strategy",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        # 매수 로직 구현
        threshold = self.params.get('threshold', 5.0)

        if 조건:
            return True, "매수 이유"

        return False, "매수 안함"

    def should_sell(self, current_price: float, data: pd.DataFrame, avg_buy_price: float = None) -> Tuple[bool, str]:
        # 매도 로직 구현
        if avg_buy_price and 조건:
            return True, "매도 이유"

        return False, "매도 안함"
```

4. `config/strategies.yaml`에 전략 추가:

```yaml
my_strategy:
  name: "My Strategy"
  enabled: true
  params:
    target_ticker: KRW-BTC
    threshold: 5.0
```

5. `backend/strategies/strategy_manager.py`의 `_register_builtin_strategies()`에 전략 등록

## API 사용 예시

### 포트폴리오 조회
```bash
curl http://localhost:8000/api/portfolio/current
```

### 현재 가격 조회
```bash
curl http://localhost:8000/api/market/price/KRW-BTC
```

### 매수 주문
```bash
curl -X POST http://localhost:8000/api/trading/buy \
  -H "Content-Type: application/json" \
  -d '{"ticker": "KRW-BTC", "amount": 10000}'
```

### 전략 시그널 확인
```bash
curl http://localhost:8000/api/strategies/signals/all
```

### 백테스트 실행
```bash
curl -X POST http://localhost:8000/api/backtest/run \
  -H "Content-Type: application/json" \
  -d '{"strategy_name": "volatility_breakout_KRW-BTC", "start_date": "2024-01-01", "end_date": "2024-12-31"}'
```

## 설정 파일

### config/config.yaml
서버, 거래, 데이터베이스, 로깅 등의 전역 설정

### config/strategies.yaml
전략별 파라미터 설정

## 로그

로그는 `data/logs/trading.log`에 저장됩니다.

```bash
tail -f data/logs/trading.log  # 실시간 로그 확인
```

## 주의사항

1. **실전 거래 전 필수 확인**
   - 모의 거래로 충분히 테스트
   - 백테스팅으로 전략 검증
   - 소액으로 먼저 시작

2. **API 키 보안**
   - `.env` 파일을 Git에 커밋하지 마세요
   - API 키는 읽기/거래 권한만 부여
   - IP 화이트리스트 설정 권장

3. **리스크 관리**
   - 손절매/익절매 설정 필수
   - 최대 거래 금액 제한
   - 분산 투자

4. **업비트 API 제한**
   - 초당 요청 제한 주의
   - 과도한 요청 시 차단 가능

## 백테스팅

백테스팅으로 전략을 검증하세요:

```bash
# Python으로 직접 실행
python -c "
from backend.strategies.volatility_breakout import VolatilityBreakoutStrategy
from backend.trading.backtester import Backtester
from backend.database.database import get_database
from backend.api.upbit_client import get_upbit_client

db = get_database()
session = db.get_session()

client = get_upbit_client()
strategy = VolatilityBreakoutStrategy('KRW-BTC', upbit_client=client)

backtester = Backtester(session)
results = backtester.run_backtest(strategy)

print(f'수익률: {results[\"total_return_percent\"]:.2f}%')
print(f'승률: {results[\"win_rate\"]:.2f}%')
print(f'최대 손실: {results[\"max_drawdown\"]:.2f}%')
"
```

## 문제 해결

### 데이터베이스 초기화
```bash
rm data/trading.db
python main.py  # 자동으로 재생성됨
```

### 의존성 문제
```bash
pip install --upgrade -r requirements.txt
```

### 로그 확인
```bash
tail -100 data/logs/trading.log
```

## 라이선스

MIT License

## 기여

Pull Request 환영합니다!

## 면책 조항

이 프로그램은 교육 목적으로 제공됩니다. 실제 거래 시 발생하는 손실에 대해 개발자는 책임지지 않습니다. 투자는 본인의 판단과 책임 하에 진행하세요.

## 연락처

버그 리포트 및 기능 제안: GitHub Issues

---

**Happy Trading! 📈**
