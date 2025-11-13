#!/usr/bin/env python
"""Test Auto Trading API

This script tests the Auto Trading API to ensure all endpoints are working correctly.
"""

import requests
import json
import sys
from typing import Optional

BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/auto-trading"

# Color codes for output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'


def print_section(title: str):
    """Print a section header"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}{title:^60}{RESET}")
    print(f"{BLUE}{'='*60}{RESET}\n")


def print_success(message: str):
    """Print success message"""
    print(f"{GREEN}✓ {message}{RESET}")


def print_error(message: str):
    """Print error message"""
    print(f"{RED}✗ {message}{RESET}")


def print_info(message: str):
    """Print info message"""
    print(f"{YELLOW}ℹ {message}{RESET}")


def test_server_health() -> bool:
    """Test if server is running"""
    print_section("Server Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print_success(f"Server is running (Health: {response.json()['status']})")
        return True
    except Exception as e:
        print_error(f"Server is not responding: {e}")
        print_info("Make sure the server is running with: python main.py")
        return False


def test_start_auto_trading() -> Optional[str]:
    """Test starting auto trading"""
    print_section("Test 1: Start Auto Trading")

    request_body = {
        "name": "Test Auto Trading Session",
        "strategy_type": "scalping",
        "amount_per_trade": 50000,
        "max_daily_trades": 10,
        "frequency": "30m",
        "min_confidence": 70
    }

    print_info(f"Request: POST {API_BASE}/start")
    print_info(f"Body: {json.dumps(request_body, indent=2, ensure_ascii=False)}")

    try:
        response = requests.post(f"{API_BASE}/start", json=request_body, timeout=10)

        if response.status_code == 200:
            result = response.json()
            session_id = result.get("session_id")
            print_success(f"Auto trading started successfully")
            print_info(f"Session ID: {session_id}")
            print_info(f"Status: {result.get('status')}")
            print_info(f"Message: {result.get('message')}")
            return session_id
        else:
            print_error(f"Failed to start auto trading (Status: {response.status_code})")
            print_error(f"Response: {response.text}")
            return None
    except Exception as e:
        print_error(f"Error starting auto trading: {e}")
        return None


def test_get_status(session_id: str) -> bool:
    """Test getting auto trading status"""
    print_section("Test 2: Get Auto Trading Status")

    print_info(f"Request: GET {API_BASE}/status/{session_id}")

    try:
        response = requests.get(f"{API_BASE}/status/{session_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()
            print_success(f"Status retrieved successfully")
            print_info(f"Status: {result.get('status')}")
            print_info(f"Total Trades: {result.get('statistics', {}).get('total_trades', 0)}")
            print_info(f"Total Profit: {result.get('statistics', {}).get('total_profit', 0):,}")
            print_info(f"ROI: {result.get('statistics', {}).get('roi', 0):.2f}%")
            return True
        else:
            print_error(f"Failed to get status (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error getting status: {e}")
        return False


def test_pause_trading(session_id: str) -> bool:
    """Test pausing auto trading"""
    print_section("Test 3: Pause Auto Trading")

    print_info(f"Request: POST {API_BASE}/pause/{session_id}")

    try:
        response = requests.post(f"{API_BASE}/pause/{session_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()
            print_success(f"Auto trading paused successfully")
            print_info(f"Status: {result.get('status')}")
            return True
        else:
            print_error(f"Failed to pause (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error pausing: {e}")
        return False


def test_resume_trading(session_id: str) -> bool:
    """Test resuming auto trading"""
    print_section("Test 4: Resume Auto Trading")

    print_info(f"Request: POST {API_BASE}/resume/{session_id}")

    try:
        response = requests.post(f"{API_BASE}/resume/{session_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()
            print_success(f"Auto trading resumed successfully")
            print_info(f"Status: {result.get('status')}")
            return True
        else:
            print_error(f"Failed to resume (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error resuming: {e}")
        return False


def test_list_sessions() -> bool:
    """Test listing all sessions"""
    print_section("Test 5: List All Sessions")

    print_info(f"Request: GET {API_BASE}/sessions")

    try:
        response = requests.get(f"{API_BASE}/sessions", timeout=10)

        if response.status_code == 200:
            result = response.json()
            total = result.get('total', 0)
            print_success(f"Sessions listed successfully")
            print_info(f"Total Sessions: {total}")

            sessions = result.get('sessions', [])
            for session in sessions:
                print_info(f"  - {session.get('name')} ({session.get('session_id')})")

            return True
        else:
            print_error(f"Failed to list sessions (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error listing sessions: {e}")
        return False


def test_stop_trading(session_id: str) -> bool:
    """Test stopping auto trading"""
    print_section("Test 6: Stop Auto Trading")

    print_info(f"Request: POST {API_BASE}/stop/{session_id}")

    try:
        response = requests.post(f"{API_BASE}/stop/{session_id}", timeout=10)

        if response.status_code == 200:
            result = response.json()
            print_success(f"Auto trading stopped successfully")
            print_info(f"Status: {result.get('status')}")
            print_info(f"Total Trades: {result.get('total_trades', 0)}")
            print_info(f"Total Profit: {result.get('total_profit', 0):,}")
            print_info(f"ROI: {result.get('roi', 0):.2f}%")
            return True
        else:
            print_error(f"Failed to stop (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error stopping: {e}")
        return False


def test_invalid_request() -> bool:
    """Test invalid request handling"""
    print_section("Test 7: Invalid Request Handling")

    invalid_body = {
        "strategy_type": "invalid_strategy"  # Missing required 'name'
    }

    print_info(f"Request: POST {API_BASE}/start with invalid body")
    print_info(f"Body: {json.dumps(invalid_body, indent=2)}")

    try:
        response = requests.post(f"{API_BASE}/start", json=invalid_body, timeout=10)

        if response.status_code == 400:
            print_success(f"Invalid request properly rejected (Status: {response.status_code})")
            return True
        else:
            print_error(f"Invalid request was not rejected (Status: {response.status_code})")
            return False
    except Exception as e:
        print_error(f"Error testing invalid request: {e}")
        return False


def main():
    """Main test runner"""
    print(f"\n{BLUE}{'='*60}{RESET}")
    print(f"{BLUE}Auto Trading API Test Suite{RESET}")
    print(f"{BLUE}{'='*60}{RESET}")

    # Test server health
    if not test_server_health():
        sys.exit(1)

    # Test endpoints
    tests_passed = 0
    tests_failed = 0

    # Test 1: Start auto trading
    session_id = test_start_auto_trading()
    if session_id:
        tests_passed += 1
    else:
        tests_failed += 1
        print_error("Cannot continue without active session")
        sys.exit(1)

    # Test 2: Get status
    if test_get_status(session_id):
        tests_passed += 1
    else:
        tests_failed += 1

    # Test 3: Pause
    if test_pause_trading(session_id):
        tests_passed += 1
    else:
        tests_failed += 1

    # Test 4: Resume
    if test_resume_trading(session_id):
        tests_passed += 1
    else:
        tests_failed += 1

    # Test 5: List sessions
    if test_list_sessions():
        tests_passed += 1
    else:
        tests_failed += 1

    # Test 6: Stop
    if test_stop_trading(session_id):
        tests_passed += 1
    else:
        tests_failed += 1

    # Test 7: Invalid request
    if test_invalid_request():
        tests_passed += 1
    else:
        tests_failed += 1

    # Summary
    print_section("Test Summary")
    print(f"Passed: {GREEN}{tests_passed}{RESET}")
    print(f"Failed: {RED}{tests_failed}{RESET}")
    print(f"Total: {tests_passed + tests_failed}")

    if tests_failed == 0:
        print(f"\n{GREEN}All tests passed! ✓{RESET}\n")
        return 0
    else:
        print(f"\n{RED}Some tests failed!{RESET}\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
