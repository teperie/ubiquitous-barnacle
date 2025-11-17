#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Import test script
"""

import sys
import os

# Windows encoding fix
if sys.platform == "win32":
    os.environ['PYTHONIOENCODING'] = 'utf-8'

print("=" * 80)
print("Import Test / Testing module imports...")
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

for i, (module_name, items) in enumerate(tests, 1):
    try:
        print(f"[{i}/{len(tests)}] {module_name}...", end=" ")
        module = __import__(module_name, fromlist=items.split(","))
        print("OK")
        passed += 1
    except Exception as e:
        print(f"FAILED")
        print(f"     Error: {e}")
        failed += 1

print()
print("=" * 80)
print(f"Result: {passed} passed, {failed} failed")
print("=" * 80)

if failed > 0:
    print()
    print("Solution:")
    print("1. Install dependencies:")
    print("   pip install fastapi uvicorn sqlalchemy upbit-exchange-api")
    print()
    print("2. Check .env file:")
    print("   - UPBIT_ACCESS_KEY=...")
    print("   - UPBIT_SECRET_KEY=...")
    sys.exit(1)
else:
    print()
    print("All imports successful! Ready to start trading")
    print()
    print("Start trading:")
    print("  Windows: START.bat (double-click)")
    print("  Mac/Linux: ./START.sh")
    print("  Direct: python run_trading.py")
    sys.exit(0)
