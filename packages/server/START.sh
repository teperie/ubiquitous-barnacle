#!/bin/bash
# 자동 매매 원버튼 시작 (Mac/Linux)
# Ultra-Simple One-Click Start Script for Mac/Linux

set +e  # 에러 무시하고 계속 진행

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║         업비트 자동 매매 시스템 START                        ║"
echo "║      One-Click Automated Trading System Startup              ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Python 확인
echo "[Step 1/4] Python 확인 중..."
if ! command -v python3 &> /dev/null; then
    echo ""
    echo "✗ Python이 설치되어 있지 않습니다"
    echo ""
    echo "설치 방법:"
    echo "  Mac: brew install python3"
    echo "  Ubuntu/Debian: sudo apt-get install python3"
    echo ""
    exit 1
fi
echo "✓ Python 확인 완료"
echo ""

# Step 2: .env 파일 확인
echo "[Step 2/4] .env 파일 확인 중..."
if [ ! -f .env ]; then
    echo ""
    echo "✗ .env 파일이 없습니다"
    echo ""
    echo "설정 방법:"
    echo "1. .env 파일 생성:"
    echo "   cat > .env << 'EOF'"
    echo "   UPBIT_ACCESS_KEY=your_access_key_here"
    echo "   UPBIT_SECRET_KEY=your_secret_key_here"
    echo "   EOF"
    echo ""
    echo "2. 다시 실행:"
    echo "   ./START.sh"
    echo ""
    exit 1
fi
echo "✓ .env 파일 확인 완료"
echo ""

# Step 3: 필수 패키지 설치
echo "[Step 3/4] 필수 패키지 설치 중..."
echo "(이 작업은 처음에만 시간이 소요됩니다)"
echo ""
python3 -m pip install -q fastapi uvicorn sqlalchemy upbit-exchange-api 2>/dev/null
if [ $? -ne 0 ]; then
    echo ""
    echo "✗ 패키지 설치 실패"
    echo ""
    echo "직접 실행:"
    echo "pip3 install fastapi uvicorn sqlalchemy upbit-exchange-api"
    echo ""
    exit 1
fi
echo "✓ 패키지 설치 완료"
echo ""

# Step 4: 거래 시작
echo "[Step 4/4] 자동 매매 시작..."
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ✓ 시스템 준비 완료"
echo "  ✓ 거래가 시작되었습니다"
echo ""
echo "  정지하려면: Ctrl+C 키를 누르세요"
echo "════════════════════════════════════════════════════════════════"
echo ""

python3 run_trading.py

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  거래 종료되었습니다"
echo "════════════════════════════════════════════════════════════════"
echo ""
