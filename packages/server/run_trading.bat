@echo off
REM 자동 매매 원버튼 실행 (Windows)
REM One-Click Auto Trading Startup Script for Windows

setlocal enabledelayedexpansion

echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║     업비트 자동 매매 시스템 / Upbit Auto Trading System      ║
echo ║           Windows One-Click Startup                         ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

REM Python 설치 확인
python --version >nul 2>&1
if errorlevel 1 (
    echo ✗ Python이 설치되어 있지 않습니다
    echo.
    echo 해결책:
    echo 1. Python 3.8+ 설치 (https://www.python.org/downloads/)
    echo 2. 설치 시 "Add Python to PATH" 체크
    pause
    exit /b 1
)

echo ✓ Python 확인 완료
echo.

REM .env 파일 확인
if not exist .env (
    echo ✗ .env 파일이 없습니다
    echo.
    echo 해결책:
    echo 1. .env 파일 생성:
    echo    UPBIT_ACCESS_KEY=your_access_key
    echo    UPBIT_SECRET_KEY=your_secret_key
    echo.
    echo 2. Upbit API 자격증명 추가
    pause
    exit /b 1
)

echo ✓ .env 파일 확인 완료
echo.

REM 필수 패키지 설치
echo [1/3] 필수 패키지 설치 중... (Installing dependencies)
pip install -q fastapi uvicorn sqlalchemy upbit-exchange-api
if errorlevel 1 (
    echo ✗ 패키지 설치 실패
    echo.
    echo 다시 시도:
    echo   pip install fastapi uvicorn sqlalchemy upbit-exchange-api
    pause
    exit /b 1
)
echo ✓ 패키지 설치 완료
echo.

REM 데이터베이스 초기화
echo [2/3] 데이터베이스 초기화 중... (Initializing database)
python -m backend.database.init_db >nul 2>&1
echo ✓ 데이터베이스 준비 완료
echo.

REM 거래 시작
echo [3/3] 자동 매매 시작 중... (Starting automated trading)
echo.
echo ════════════════════════════════════════════════════════════════
echo  Ctrl+C 를 눌러 거래를 종료합니다
echo  Press Ctrl+C to stop trading
echo ════════════════════════════════════════════════════════════════
echo.

python run_trading.py

echo.
echo ════════════════════════════════════════════════════════════════
echo  거래 종료 / Trading stopped
echo ════════════════════════════════════════════════════════════════
echo.

pause
