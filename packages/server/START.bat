@echo off
REM 자동 매매 원버튼 시작 (한국어)
REM Ultra-Simple One-Click Start Script

chcp 65001 >nul
setlocal enabledelayedexpansion

cls
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║         업비트 자동 매매 시스템 START                        ║
echo ║      One-Click Automated Trading System Startup              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

REM Step 1: Python 확인
echo [Step 1/4] Python 확인 중...
python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo ✗ Python이 설치되어 있지 않습니다
    echo.
    echo 설치 방법:
    echo 1. https://www.python.org/downloads/ 에서 Python 3.8+ 다운로드
    echo 2. 설치할 때 "Add Python to PATH" 체크
    echo 3. 이 파일을 다시 실행
    echo.
    pause
    exit /b 1
)
echo ✓ Python 확인 완료
echo.

REM Step 2: .env 파일 확인
echo [Step 2/4] .env 파일 확인 중...
if not exist .env (
    echo.
    echo ✗ .env 파일이 없습니다
    echo.
    echo 설정 방법:
    echo 1. 메모장으로 .env 파일 생성
    echo 2. 다음 내용 입력:
    echo.
    echo UPBIT_ACCESS_KEY=your_access_key_here
    echo UPBIT_SECRET_KEY=your_secret_key_here
    echo.
    echo 3. 저장 후 이 파일을 다시 실행
    echo.
    pause
    exit /b 1
)
echo ✓ .env 파일 확인 완료
echo.

REM Step 3: 필수 패키지 설치
echo [Step 3/4] 필수 패키지 설치 중...
echo (이 작업은 처음에만 시간이 소요됩니다)
echo.
pip install -q fastapi uvicorn sqlalchemy upbit-exchange-api >nul 2>&1
if errorlevel 1 (
    echo.
    echo ✗ 패키지 설치 실패
    echo.
    echo 직접 실행:
    echo pip install fastapi uvicorn sqlalchemy upbit-exchange-api
    echo.
    pause
    exit /b 1
)
echo ✓ 패키지 설치 완료
echo.

REM Step 4: 거래 시작
echo [Step 4/4] 자동 매매 시작...
echo.
echo ════════════════════════════════════════════════════════════════
echo  ✓ 시스템 준비 완료
echo  ✓ 거래가 시작되었습니다
echo.
echo  정지하려면: Ctrl+C 키를 누르세요
echo ════════════════════════════════════════════════════════════════
echo.

python run_trading.py

echo.
echo ════════════════════════════════════════════════════════════════
echo  거래 종료되었습니다
echo ════════════════════════════════════════════════════════════════
echo.
pause
