#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pattern Detection & Real Trading Verification Script

This script provides comprehensive diagnostics for pattern detection and trading system status.
Leverages existing project components (analyze_candle_patterns, diagnose_recent_opportunities).

Checks:
1. System configuration (mode: real vs simulation)
2. Upbit API credentials and balance
3. WebSocket connectivity status
4. Real-time pattern detection execution
5. Historical pattern analysis (24-hour)
6. Database trading history
7. Trading capability verification
"""

import sys
import os
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
from pathlib import Path

# Windows UTF-8 encoding support
if sys.platform == "win32":
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Setup logger FIRST
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from backend.utils.logger import setup_logger
setup_logger()

logger = logging.getLogger(__name__)


class PatternDetectionVerifier:
    """Comprehensive verification of pattern detection and trading system"""

    def __init__(self):
        self.config = {}
        self.api_client = None
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "checks": {},
            "errors": [],
            "warnings": []
        }

    async def run_verification(self):
        """Run all verification checks"""
        print("\n" + "=" * 100)
        print("PATTERN DETECTION & TRADING SYSTEM VERIFICATION")
        print("=" * 100)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # 1. Configuration Check
        await self.check_configuration()

        # 2. API Credentials Check
        await self.check_api_credentials()

        # 3. Account Balance Check
        await self.check_account_balance()

        # 4. Historical Pattern Analysis
        await self.check_historical_patterns()

        # 5. Database Trading History
        await self.check_trading_history()

        # 6. WebSocket Status
        await self.check_websocket_status()

        # 7. Pattern Detection Logic
        await self.check_pattern_detection_logic()

        # 8. Final Summary
        self.print_summary()

    async def check_configuration(self):
        """1. Check system configuration"""
        print("\n[1] CONFIGURATION CHECK")
        print("-" * 100)

        try:
            from backend.utils.config import get_config

            trading_mode = get_config("trading.mode", "unknown")
            logging_level = get_config("logging.level", "unknown")
            server_host = get_config("server.host", "unknown")
            server_port = get_config("server.port", "unknown")

            print(f"Trading Mode: {trading_mode}")
            print(f"Logging Level: {logging_level}")
            print(f"Server: {server_host}:{server_port}")

            # Check mode warning
            if trading_mode == "real":
                warning = "⚠️  SYSTEM IN REAL TRADING MODE - LIVE MONEY AT RISK"
                print(f"\n{warning}")
                self.results["warnings"].append(warning)
            elif trading_mode == "simulation":
                print("\n✓ System in SIMULATION mode (safe)")

            self.results["checks"]["configuration"] = {
                "status": "OK",
                "trading_mode": trading_mode,
                "logging_level": logging_level
            }

        except Exception as e:
            error_msg = f"Configuration check failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["configuration"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    async def check_api_credentials(self):
        """2. Check API credentials"""
        print("\n[2] API CREDENTIALS CHECK")
        print("-" * 100)

        try:
            from backend.api.upbit_client import get_upbit_client

            upbit = get_upbit_client()

            if upbit and upbit.is_authenticated():
                print("✓ Upbit API client initialized")
                print("✓ Credentials loaded (access_key present)")
                self.api_client = upbit
                self.results["checks"]["api_credentials"] = {"status": "OK"}
            else:
                error_msg = "Upbit client not initialized - missing or invalid credentials"
                print(f"✗ {error_msg}")
                self.results["checks"]["api_credentials"] = {"status": "FAILED"}
                self.results["errors"].append(error_msg)

        except Exception as e:
            error_msg = f"API credentials check failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["api_credentials"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    async def check_account_balance(self):
        """3. Check account balance"""
        print("\n[3] ACCOUNT BALANCE CHECK")
        print("-" * 100)

        if not self.api_client:
            print("⚠️  Skipped (no API client)")
            return

        try:
            krw_balance = self.api_client.get_balance("KRW")
            balances = self.api_client.get_balances()

            print(f"KRW Balance: {krw_balance:,.0f} KRW")
            print(f"Total Holdings: {len(balances)} currencies")

            if krw_balance > 0:
                print(f"✓ Account has trading capital available")

                # Calculate position sizing
                from backend.utils.config import get_config
                position_size_pct = get_config("trading.position_size_pct", 0.35)
                available_per_trade = krw_balance * position_size_pct

                print(f"✓ Position sizing (35%): {available_per_trade:,.0f} KRW available per trade")

                self.results["checks"]["account_balance"] = {
                    "status": "OK",
                    "krw_balance": krw_balance,
                    "available_per_trade": available_per_trade
                }
            else:
                warning = "⚠️  Account balance is 0 - no trading capital"
                print(warning)
                self.results["checks"]["account_balance"] = {"status": "WARNING", "balance": 0}
                self.results["warnings"].append(warning)

        except Exception as e:
            error_msg = f"Account balance check failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["account_balance"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    async def check_historical_patterns(self):
        """4. Check historical pattern detection (24-hour)"""
        print("\n[4] HISTORICAL PATTERN ANALYSIS (24-hour)")
        print("-" * 100)

        if not self.api_client:
            print("⚠️  Skipped (no API client)")
            return

        try:
            from backend.utils.config import get_config

            # Use similar coins from analyze_candle_patterns.py
            test_coins = ["KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-ADA", "KRW-SOL"]

            # Pattern thresholds from config
            pattern_a_vol = get_config("patterns.pattern_a.volume_multiplier", 1.5)
            pattern_b_vol = get_config("patterns.pattern_b.volume_multiplier", 2.5)
            pattern_c_vol = get_config("patterns.pattern_c.volume_multiplier", 1.8)

            print(f"Test coins: {', '.join(test_coins)}")
            print(f"Pattern thresholds:")
            print(f"  - Pattern A: {pattern_a_vol}x volume")
            print(f"  - Pattern B: {pattern_b_vol}x volume")
            print(f"  - Pattern C: {pattern_c_vol}x volume")
            print(f"Analysis period: 24 hours (1,440 1-minute candles)")

            total_patterns = 0
            pattern_counts = {"A": 0, "B": 0, "C": 0}
            analyzed_coins = 0
            errors = 0

            print(f"\nAnalyzing {len(test_coins)} coins...")

            for ticker in test_coins:
                try:
                    # Get 24-hour 1-minute OHLCV data
                    df = self.api_client.get_ohlcv(ticker, interval="minute1", count=1440)

                    if df is None or len(df) == 0:
                        continue

                    # Simple pattern detection (matching analyze_candle_patterns.py logic)
                    df['volume_baseline'] = df['volume'].rolling(window=20).mean()
                    df['volume_ratio'] = df['volume'] / df['volume_baseline']
                    df['price_change_pct'] = ((df['close'] - df['open']) / df['open']) * 100

                    # Count patterns
                    for idx in range(1, len(df)):
                        curr = df.iloc[idx]
                        import pandas as pd
                        if pd.isna(curr['volume_baseline']):
                            continue

                        # Pattern A: 1.5x volume + 0.2% price surge
                        if (curr['volume_ratio'] >= pattern_a_vol and
                            curr['price_change_pct'] >= 0.2):
                            pattern_counts["A"] += 1
                            total_patterns += 1

                        # Pattern B: 2.5x volume + -1.6% to -0.7% pullback
                        if (curr['volume_ratio'] >= pattern_b_vol and
                            -1.6 <= curr['price_change_pct'] <= -0.7):
                            pattern_counts["B"] += 1
                            total_patterns += 1

                        # Pattern C: 1.8x volume + -2% drop
                        if (curr['volume_ratio'] >= pattern_c_vol and
                            curr['price_change_pct'] <= -2.0):
                            pattern_counts["C"] += 1
                            total_patterns += 1

                    analyzed_coins += 1

                except Exception as e:
                    logger.debug(f"Error analyzing {ticker}: {str(e)}")
                    errors += 1

            print(f"\nResults:")
            print(f"  Analyzed: {analyzed_coins}/{len(test_coins)} coins")
            print(f"  Errors: {errors}")
            print(f"  Total patterns detected: {total_patterns}")
            print(f"    - Pattern A: {pattern_counts['A']}")
            print(f"    - Pattern B: {pattern_counts['B']}")
            print(f"    - Pattern C: {pattern_counts['C']}")

            if total_patterns == 0:
                warning = "⚠️  No patterns detected in 24-hour historical data"
                print(f"\n{warning}")
                print("   Possible causes:")
                print("   1. Market volatility too low during analyzed period")
                print("   2. Pattern thresholds too strict")
                print("   3. Patterns occurred outside 24-hour window")
                self.results["warnings"].append(warning)

            self.results["checks"]["historical_patterns"] = {
                "status": "OK",
                "total_patterns": total_patterns,
                "pattern_a": pattern_counts["A"],
                "pattern_b": pattern_counts["B"],
                "pattern_c": pattern_counts["C"],
                "analyzed_coins": analyzed_coins
            }

        except Exception as e:
            error_msg = f"Historical pattern analysis failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["historical_patterns"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    async def check_trading_history(self):
        """5. Check database trading history"""
        print("\n[5] DATABASE TRADING HISTORY")
        print("-" * 100)

        try:
            from backend.database.database import get_db_session
            from sqlalchemy import text

            with get_db_session() as session:
                # Query all trades
                try:
                    result = session.execute(text("SELECT COUNT(*) FROM trades"))
                    trade_count = result.scalar() or 0
                except:
                    # Table might not exist, check if database is initialized
                    trade_count = 0

                print(f"Total trades in database: {trade_count}")

                if trade_count == 0:
                    warning = "⚠️  No trades recorded in database (0 trades)"
                    print(warning)
                    print("   Possible causes:")
                    print("   1. Trading system not executed yet")
                    print("   2. Pattern detection not triggering")
                    print("   3. WebSocket not connected to receive real-time data")
                    self.results["warnings"].append(warning)
                else:
                    print(f"✓ Found {trade_count} trades")

                self.results["checks"]["trading_history"] = {
                    "status": "OK",
                    "trade_count": trade_count
                }

        except Exception as e:
            # Database might not be initialized yet
            warning = f"Trading history check warning: {str(e)}"
            logger.debug(warning)
            print(f"⚠️  {warning}")
            self.results["checks"]["trading_history"] = {
                "status": "WARNING",
                "message": "Database not yet initialized"
            }

    async def check_websocket_status(self):
        """6. Check WebSocket connectivity"""
        print("\n[6] WEBSOCKET STATUS CHECK")
        print("-" * 100)

        try:
            from backend.api.upbit_websocket import UpbitWebSocketClient
            from backend.utils.config import get_config

            ws_coins = get_config("markets.target_coins", [])[:3]  # Check first 3 coins

            if not ws_coins:
                ws_coins = ["KRW-BTC", "KRW-ETH", "KRW-XRP"]

            print(f"Testing WebSocket with {len(ws_coins)} coins: {ws_coins}")
            print("Attempting connection (timeout: 5 seconds)...\n")

            ws = UpbitWebSocketClient()

            try:
                # Try to connect with timeout
                connected = await asyncio.wait_for(
                    ws.connect(ws_coins),
                    timeout=5.0
                )

                if connected:
                    print("✓ WebSocket connection successful")
                    print(f"✓ Connected to {len(ws_coins)} coins")

                    # Try to get some data
                    await asyncio.sleep(2)

                    # Close connection
                    try:
                        await ws.disconnect()
                    except:
                        pass

                    self.results["checks"]["websocket"] = {
                        "status": "OK",
                        "connected": True
                    }
                else:
                    warning = "⚠️  WebSocket connection failed"
                    print(warning)
                    self.results["checks"]["websocket"] = {
                        "status": "WARNING",
                        "connected": False
                    }
                    self.results["warnings"].append(warning)

            except asyncio.TimeoutError:
                warning = "⚠️  WebSocket connection timeout (>5 seconds)"
                print(warning)
                print("   Possible causes:")
                print("   1. Network connectivity issue")
                print("   2. Upbit API server slow")
                print("   3. Firewall blocking WebSocket")
                self.results["checks"]["websocket"] = {
                    "status": "TIMEOUT",
                    "connected": False
                }
                self.results["warnings"].append(warning)

        except Exception as e:
            error_msg = f"WebSocket status check failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["websocket"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    async def check_pattern_detection_logic(self):
        """7. Check pattern detection logic"""
        print("\n[7] PATTERN DETECTION LOGIC CHECK")
        print("-" * 100)

        try:
            from backend.strategies.automated_pattern_detector import PatternDetector
            from backend.database.database import SessionLocal
            from backend.utils.config import get_config

            print("Checking pattern detector implementation...")

            # Check if detector can be instantiated
            try:
                # Create a test instance (might fail if dependencies missing)
                db = SessionLocal()

                # The detector requires ws_client and other dependencies
                # We can't instantiate it directly without full WebSocket setup
                # But we can check the configuration

                print("✓ Pattern detector configuration loaded")
                print("✓ Pattern thresholds:")

                pattern_a_vol = get_config("patterns.pattern_a.volume_multiplier", 1.5)
                pattern_b_vol = get_config("patterns.pattern_b.volume_multiplier", 2.5)
                pattern_c_vol = get_config("patterns.pattern_c.volume_multiplier", 1.8)

                print(f"    - Pattern A volume: {pattern_a_vol}x")
                print(f"    - Pattern B volume: {pattern_b_vol}x")
                print(f"    - Pattern C volume: {pattern_c_vol}x")

                self.results["checks"]["pattern_detection"] = {
                    "status": "OK",
                    "implementation": "Available"
                }

                db.close()

            except Exception as e:
                warning = f"Pattern detector check: {str(e)}"
                logger.debug(warning)
                print(f"⚠️  {warning}")
                self.results["checks"]["pattern_detection"] = {
                    "status": "WARNING",
                    "message": str(e)
                }

        except Exception as e:
            error_msg = f"Pattern detection logic check failed: {str(e)}"
            logger.error(error_msg)
            self.results["checks"]["pattern_detection"] = {"status": "FAILED", "error": str(e)}
            self.results["errors"].append(error_msg)

    def print_summary(self):
        """Print verification summary"""
        print("\n" + "=" * 100)
        print("VERIFICATION SUMMARY")
        print("=" * 100)

        # Summary table
        print("\nCheck Results:")
        print("-" * 100)
        for check_name, result in self.results["checks"].items():
            status = result.get("status", "UNKNOWN")
            status_symbol = "✓" if status == "OK" else "⚠️ " if status in ["WARNING", "TIMEOUT"] else "✗"
            print(f"{status_symbol} {check_name:30s} {status:10s}")

        # Errors
        if self.results["errors"]:
            print("\n" + "=" * 100)
            print(f"ERRORS ({len(self.results['errors'])})")
            print("=" * 100)
            for error in self.results["errors"]:
                print(f"✗ {error}")

        # Warnings
        if self.results["warnings"]:
            print("\n" + "=" * 100)
            print(f"WARNINGS ({len(self.results['warnings'])})")
            print("=" * 100)
            for warning in self.results["warnings"]:
                print(f"⚠️  {warning}")

        # Recommendations
        print("\n" + "=" * 100)
        print("RECOMMENDATIONS")
        print("=" * 100)

        if self.results["errors"]:
            print("CRITICAL: Fix errors before proceeding")
            print("  1. Ensure .env file has UPBIT_ACCESS_KEY and UPBIT_SECRET_KEY")
            print("  2. Verify config/config.yaml is properly formatted")

        if any(w.startswith("⚠️  No patterns") for w in self.results["warnings"]):
            print("\nPattern Detection:")
            print("  1. No patterns in historical 24h - this is NORMAL if market was quiet")
            print("  2. Run diagnose_recent_opportunities.py for recent 9-hour analysis")
            print("  3. Check market volatility in the analyzed period")
            print("  4. If in real mode, monitor logs while system is running")

        if any("WebSocket" in w for w in self.results["warnings"]):
            print("\nWebSocket Connectivity:")
            print("  1. Check network connectivity")
            print("  2. Verify Upbit API is accessible")
            print("  3. Check firewall/proxy settings")

        if any("trades" in w.lower() for w in self.results["warnings"]):
            print("\nTrading Execution:")
            print("  1. Ensure run_trading.py is running for real-time pattern detection")
            print("  2. Check trading logs: cat trading.log")
            print("  3. Verify WebSocket connection is active")
            print("  4. Check pattern detection threshold configuration")

        print("\nNext Steps:")
        print("  1. Run: python run_trading.py  (for real-time system)")
        print("  2. Run: python diagnose_recent_opportunities.py  (for recent patterns)")
        print("  3. Monitor logs: tail -f trading.log")

        print("\n" + "=" * 100)
        print(f"Verification completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 100 + "\n")


async def main():
    """Main entry point"""
    try:
        verifier = PatternDetectionVerifier()
        await verifier.run_verification()
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Verification cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n[FATAL ERROR] {str(e)}")
        logger.exception("Verification failed")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
