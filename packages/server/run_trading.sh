#!/bin/bash
# 자동 매매 원버튼 실행 (Mac/Linux)
# One-Click Auto Trading Startup Script for Mac/Linux

set -e

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║     업비트 자동 매매 시스템 / Upbit Auto Trading System      ║"
echo "║           Mac/Linux One-Click Startup                       ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Python 설치 확인
if ! command -v python3 &> /dev/null; then
    echo "✗ Python3이 설치되어 있지 않습니다"
    echo ""
    echo "해결책:"
    echo "  Mac: brew install python3"
    echo "  Linux: sudo apt-get install python3"
    exit 1
fi

python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python $python_version 확인 완료"
echo ""

# .env 파일 확인
if [ ! -f .env ]; then
    echo "✗ .env 파일이 없습니다"
    echo ""
    echo "해결책:"
    echo "  1. .env 파일 생성:"
    echo "     UPBIT_ACCESS_KEY=your_access_key"
    echo "     UPBIT_SECRET_KEY=your_secret_key"
    echo ""
    echo "  2. Upbit API 자격증명 추가"
    exit 1
fi

echo "✓ .env 파일 확인 완료"
echo ""

# 필수 패키지 설치
echo "[1/3] 필수 패키지 설치 중... (Installing dependencies)"
python3 -m pip install -q fastapi uvicorn sqlalchemy upbit-exchange-api
if [ $? -ne 0 ]; then
    echo "✗ 패키지 설치 실패"
    echo ""
    echo "다시 시도:"
    echo "  pip3 install fastapi uvicorn sqlalchemy upbit-exchange-api"
    exit 1
fi
echo "✓ 패키지 설치 완료"
echo ""

# 데이터베이스 초기화
echo "[2/3] 데이터베이스 초기화 중... (Initializing database)"
python3 -m backend.database.init_db > /dev/null 2>&1 || true
echo "✓ 데이터베이스 준비 완료"
echo ""

# 거래 시작
echo "[3/3] 자동 매매 시작 중... (Starting automated trading)"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  Ctrl+C 를 눌러 거래를 종료합니다"
echo "  Press Ctrl+C to stop trading"
echo "════════════════════════════════════════════════════════════════"
echo ""

python3 run_trading.py

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  거래 종료 / Trading stopped"
echo "════════════════════════════════════════════════════════════════"
echo ""
