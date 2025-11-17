# 🚀 원버튼 실행 가이드 (One-Click Startup Guide)

## 🎯 30초 내에 시작하기

### Windows
```
1. packages/server 폴더에서
2. START.bat 파일을 더블클릭
3. 완료! 거래가 시작됩니다
```

### Mac / Linux
```bash
cd packages/server
chmod +x START.sh
./START.sh
```

---

## 📋 실행 전 준비사항 (2분)

### 1️⃣ 업비트 API 키 발급 (1분)

```
업비트 공식 사이트
  → 로그인
  → 우측 상단 메뉴
  → "API 관리"
  → "API 키 생성"
  → 다음 권한 활성화:
     ✓ 주문 조회
     ✓ 주문 등록/취소
     ✓ 자산 조회
     ✓ WebSocket 접근

→ Access Key 복사
→ Secret Key 복사
```

### 2️⃣ .env 파일 생성 (1분)

#### Windows (메모장 사용)
```
1. packages/server 폴더 열기
2. 우클릭 → "새 파일" → "텍스트 문서"
3. 파일명을 .env 로 변경
4. 더블클릭해서 메모장으로 열기
5. 다음 내용 입력:

UPBIT_ACCESS_KEY=업비트에서_복사한_access_key
UPBIT_SECRET_KEY=업비트에서_복사한_secret_key

6. 저장 (Ctrl+S)
```

#### Mac/Linux (터미널)
```bash
cd packages/server

cat > .env << 'EOF'
UPBIT_ACCESS_KEY=업비트에서_복사한_access_key
UPBIT_SECRET_KEY=업비트에서_복사한_secret_key
EOF
```

---

## ⚡ 실행 (한 번의 클릭!)

### Windows
```
패키지 탐색기 열기
  → packages/server 폴더
  → START.bat 더블클릭
```

### Mac/Linux
```bash
cd packages/server
./START.sh
```

---

## 📊 실행 화면

```
╔══════════════════════════════════════════════════════════════╗
║         업비트 자동 매매 시스템 START                        ║
║      One-Click Automated Trading System Startup              ║
╚══════════════════════════════════════════════════════════════╝

[Step 1/4] Python 확인 중...
✓ Python 확인 완료

[Step 2/4] .env 파일 확인 중...
✓ .env 파일 확인 완료

[Step 3/4] 필수 패키지 설치 중...
(이 작업은 처음에만 시간이 소요됩니다)
✓ 패키지 설치 완료

[Step 4/4] 자동 매매 시작...

════════════════════════════════════════════════════════════════
  ✓ 시스템 준비 완료
  ✓ 거래가 시작되었습니다
  정지하려면: Ctrl+C 키를 누르세요
════════════════════════════════════════════════════════════════

[00:00:05] 거래 현황 / Trading Status
  현재 포지션: 0 개
  총 거래: 0
  승률: 0.0%
  순이익: 0 KRW

[00:00:10] 거래 현황 / Trading Status
  현재 포지션: 1 개
  총 거래: 1
  승률: 0.0%
  순이익: 0 KRW

  패턴별 성적 (Pattern Performance):
    Pattern A: 1 거래, 0.0% 승률, 0 KRW 평균이익

[00:00:15] 거래 현황 / Trading Status
  현재 포지션: 1 개
  총 거래: 2
  승률: 50.0%
  순이익: 15000 KRW

  패턴별 성적 (Pattern Performance):
    Pattern A: 2 거래, 50.0% 승률, 7500 KRW 평균이익
```

---

## 🛑 거래 종료

```
Ctrl+C 키 누르기

결과:
════════════════════════════════════════════════════════════════
  거래 종료 중... (Stopping trading)
════════════════════════════════════════════════════════════════

최종 결과 (Final Results):
  총 거래: 15
  승리: 12
  패배: 3
  승률: 80.0%
  순이익: 450000 KRW
  수익률: 10.00x

  패턴별 최종 성적 (Final Pattern Performance):
    Pattern A: 8 거래, win_rate 87.5%, avg_profit 52500 KRW
    Pattern B: 5 거래, win_rate 80.0%, avg_profit 45000 KRW
    Pattern C: 2 거래, win_rate 50.0%, avg_profit 25000 KRW

  프로그램 종료 시간: 2024-11-18T15:30:45.123456
════════════════════════════════════════════════════════════════
```

---

## ✓ 체크리스트

실행 전 확인사항:

- [ ] Python 3.8 이상 설치됨
- [ ] 업비트 API 키 발급 완료
- [ ] .env 파일 생성 (UPBIT_ACCESS_KEY, UPBIT_SECRET_KEY)
- [ ] 인터넷 연결 확인
- [ ] packages/server 폴더에 START.bat/sh 파일 있음

---

## ❓ 자주 묻는 질문

### Q: 첫 실행이 느린 이유?
**A:** 처음 실행할 때만 필수 패키지를 설치합니다. 이후로는 빠릅니다.

### Q: API 키를 어디에서 확인?
**A:**
```
업비트 공식 사이트 → 로그인 → 우측 상단 메뉴 → API 관리 → API 키 확인
```

### Q: .env 파일이 안 만들어져요
**A:**
- Windows: 메모장에서 "다른 이름으로 저장" → 모든 파일(*.*)로 변경 후 .env 저장
- Mac/Linux: `touch .env` 후 편집기로 열기

### Q: "모듈을 찾을 수 없습니다" 에러
**A:** 필요한 패키지가 설치되지 않았습니다.
```
pip install fastapi uvicorn sqlalchemy upbit-exchange-api
```

### Q: API 자격증명이 잘못됐다고 나와요
**A:**
1. 업비트에서 API 키 다시 확인
2. .env 파일에 정확히 입력했는지 확인
3. 따옴표 없이 저장했는지 확인 (✓ KEY=abc ✗ KEY="abc")

### Q: 거래가 시작되지 않습니다
**A:**
1. 로그 파일 확인: `trading.log`
2. WebSocket 연결 확인
3. 인터넷 연결 확인

### Q: 데이터베이스 초기화는 어떻게?
**A:** START.bat/sh가 자동으로 처리합니다.

---

## 📁 파일 설명

```
packages/server/
├── START.bat .................... Windows 원버튼 시작 (더블클릭)
├── START.sh ..................... Mac/Linux 원버튼 시작
├── run_trading.py ............... 거래 실행 스크립트
├── test_imports.py .............. 의존성 확인 스크립트
│
├── SETUP.md ..................... 상세 설정 가이드
├── HOW_TO_RUN.md ................ 이 파일 (실행 가이드)
├── QUICKSTART.md ................ Python API 가이드
├── IMPLEMENTATION_GUIDE.md ...... 기술 문서
├── SYSTEM_SUMMARY.md ............ 설정 파라미터
│
└── .env ......................... API 설정 (사용자 생성)
    UPBIT_ACCESS_KEY=...
    UPBIT_SECRET_KEY=...
```

---

## 🎓 다음 단계

### 1단계: 기본 실행 (지금)
```
START.bat/sh 실행
→ 거래 자동 시작
→ 실시간 모니터링
```

### 2단계: 로그 확인 (실행 후)
```
거래 중 logging.log 파일 확인
→ 자동 감지된 패턴 확인
→ 진입/종료 이유 확인
```

### 3단계: 성과 분석 (1시간 후)
```
Ctrl+C로 종료
→ 최종 성적 확인
→ 패턴별 수익률 분석
```

### 4단계: 파라미터 최적화 (다음 날)
```
IMPLEMENTATION_GUIDE.md 참고
→ TP/SL 범위 조정
→ 포지션 크기 조정
→ 포지션 수 조정
```

---

## 📞 문제 해결

### 문제: Python 없음
```
해결: https://www.python.org/downloads/
     → Python 3.8+ 다운로드 및 설치
     → 설치 시 "Add Python to PATH" 반드시 체크
```

### 문제: .env 파일 못찾음
```
해결: packages/server 폴더에 .env 파일이 있는지 확인
     없으면 위의 "2️⃣ .env 파일 생성" 따라하기
```

### 문제: WebSocket 연결 실패
```
해결: 1. 인터넷 연결 확인
     2. 방화벽 설정 확인
     3. 업비트 서버 상태 확인
     4. trading.log 파일에서 상세 에러 확인
```

### 문제: API 자격증명 에러
```
해결: 1. 업비트에서 API 키 다시 확인
     2. .env 파일을 메모장으로 열어 확인
     3. 공백이나 따옴표 없이 저장되었는지 확인
     4. 파일명이 .env 인지 확인 (.env.txt 아님)
```

---

## 🔐 보안 주의사항

⚠️ **절대 금지:**
1. API 키를 GitHub에 푸시하지 마세요
2. API 키를 메일이나 메신저로 보내지 마세요
3. API 키를 타인과 공유하지 마세요

✓ **권장사항:**
1. .env 파일은 .gitignore에 추가됨 (자동)
2. API 키를 주기적으로 변경
3. 필요한 권한만 활성화

---

## 💡 팁

1. **처음 실행은 작은 금액으로**
   - 거래 로직 검증
   - 패턴 감지 정확도 확인

2. **거래 로그 저장**
   - trading.log 파일에 모든 기록 저장
   - 분석 시 참고

3. **성과 추적**
   - 매일 최종 성적 기록
   - 주간 평균 수익률 계산
   - 패턴별 수익률 비교

4. **정기적 검토**
   - 주 1회 파라미터 검토
   - 월 1회 전략 조정
   - 계절성 변화 감지

---

## 📞 지원

문제가 생겼나요?

1. [SETUP.md](SETUP.md) - 상세 설정 가이드
2. [QUICKSTART.md](QUICKSTART.md) - Python API 예제
3. [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md) - 기술 문서
4. `trading.log` - 거래 상세 기록

---

**준비되셨나요?**

### Windows:
```
START.bat 더블클릭
```

### Mac/Linux:
```bash
./START.sh
```

## 🎯 Happy Trading!

행운을 빕니다! 🚀
