#!/usr/bin/env python3
"""
Import 테스트 스크립트
Test script for checking all imports
"""

import sys

print("=" * 80)
print("Import 테스트 / Import Test")
print("=" * 80)
print()

tests = [
    ("backend.database.database", "engine, SessionLocal"),
    ("backend.database.models", "Base"),
    ("backend.trading.auto_trading_integration", "get_auto_trading_system"),
    ("backend.trading.trade_analytics", "get_trade_analytics"),
]

passed = 0
failed = 0

for module_name, items in tests:
    try:
        print(f"[1/4] {module_name}...", end=" ")
        module = __import__(module_name, fromlist=items.split(","))
        print("✓ OK")
        passed += 1
    except Exception as e:
        print(f"✗ FAILED: {e}")
        failed += 1

print()
print("=" * 80)
print(f"결과: {passed} 성공, {failed} 실패")
print("=" * 80)

if failed > 0:
    print()
    print("해결책:")
    print("1. 필요한 패키지 설치:")
    print("   pip install fastapi uvicorn sqlalchemy")
    print()
    print("2. .env 파일 확인:")
    print("   - UPBIT_ACCESS_KEY=...")
    print("   - UPBIT_SECRET_KEY=...")
    sys.exit(1)
else:
    print()
    print("✓ 모든 import 성공! 거래 시작 가능")
    print()
    print("거래 시작:")
    print("  python run_trading.py")
    sys.exit(0)
