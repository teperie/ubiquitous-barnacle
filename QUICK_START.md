# 빠른 시작 가이드

업비트 자동 거래 프로그램을 5분 안에 시작하세요!

## 1단계: 설치 (2분)

```bash
# 저장소 클론
git clone https://github.com/your-username/ubiquitous-barnacle.git
cd ubiquitous-barnacle

# 의존성 설치
pip install -r requirements.txt
```

## 2단계: 설정 (1분)

1. `.env.example`을 복사하여 `.env` 생성:
```bash
cp .env.example .env
```

2. `.env` 파일 편집 (메모장으로 열기):
```env
# Upbit API Keys (https://upbit.com/mypage/open_api_management 에서 발급)
UPBIT_ACCESS_KEY=your_access_key_here
UPBIT_SECRET_KEY=your_secret_key_here

# 모의 거래로 시작! (나중에 real로 변경)
TRADING_MODE=simulation
```

**중요**: API 키가 없어도 시장 데이터 조회는 가능합니다!

## 3단계: 실행 (1분)

```bash
python main.py
```

서버가 실행되면 브라우저로 이동:

1. `frontend/index.html` 파일을 브라우저로 열기
2. 또는 간단한 HTTP 서버 실행:
   ```bash
   cd frontend
   python -m http.server 8080
   ```
   그리고 http://localhost:8080 접속

## 4단계: 첫 번째 전략 실행 (1분)

### 방법 1: API로 직접 실행

```bash
# 전략 목록 확인
curl http://localhost:8000/api/strategies/available

# 설정 파일에서 전략 로드
curl -X POST http://localhost:8000/api/strategies/load-from-config

# 시그널 확인
curl http://localhost:8000/api/strategies/signals/all
```

### 방법 2: Python 코드로 실행

```python
import requests

# 전략 생성
response = requests.post('http://localhost:8000/api/strategies/create', json={
    "strategy_key": "volatility_breakout",
    "ticker": "KRW-BTC",
    "params": {"k": 0.5}
})

print(response.json())

# 시그널 확인
response = requests.get('http://localhost:8000/api/strategies/signals/all')
print(response.json())
```

## 5분 후 할 수 있는 것들

### 실시간 가격 조회
```bash
curl http://localhost:8000/api/market/price/KRW-BTC
```

### 포트폴리오 확인
```bash
curl http://localhost:8000/api/portfolio/current
```

### 백테스팅 실행
```bash
curl -X POST http://localhost:8000/api/backtest/run \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_name": "volatility_breakout_KRW-BTC",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }'
```

## 다음 단계

1. **전략 커스터마이징**: `backend/strategies/custom_template.py` 참고
2. **설정 조정**: `config/strategies.yaml` 수정
3. **API 문서**: http://localhost:8000/docs 에서 모든 API 확인
4. **로그 확인**: `data/logs/trading.log`

## 주요 명령어 정리

```bash
# 서버 실행
python main.py

# 로그 실시간 확인 (Windows는 다른 방법 사용)
tail -f data/logs/trading.log

# 데이터베이스 초기화 (필요시)
rm data/trading.db
python main.py

# API 테스트
curl http://localhost:8000/health
curl http://localhost:8000/api/market/tickers
```

## 문제 해결

### 포트 이미 사용 중
`.env` 파일에서 PORT 변경:
```env
PORT=8001
```

### pyupbit 설치 오류
```bash
pip install --upgrade pyupbit
```

### API 키 없이 테스트하고 싶어요
API 키 없이도 시장 데이터 조회는 가능합니다. 거래 기능만 사용 불가합니다.

## 추천 학습 순서

1. **1일차**: 설치 및 API 테스트
2. **2일차**: 웹 UI로 시장 데이터 확인
3. **3일차**: 기본 전략 백테스팅
4. **4일차**: 커스텀 전략 작성
5. **5일차**: 모의 거래로 실전 테스트
6. **이후**: 소액 실전 거래 시작

## 도움이 필요하신가요?

- API 문서: http://localhost:8000/docs
- 상세 가이드: `README.md`
- 전략 예시: `backend/strategies/` 폴더
- 설정 예시: `config/` 폴더

---

**즐거운 거래 되세요! 🚀**
