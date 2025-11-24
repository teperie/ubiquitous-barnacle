#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
One-Click Automated Trading Startup Script
"""

import asyncio
import logging
import sys
import os
from datetime import datetime
from pathlib import Path

# Windows UTF-8 encoding support
if sys.platform == "win32":
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

# Load .env file FIRST (before logger setup)
from dotenv import load_dotenv
env_file = Path(".env")
if env_file.exists():
    load_dotenv(env_file)
else:
    print("Warning: .env file not found")

# Setup unified logger from config.yaml FIRST (before any other imports)
from backend.utils.logger import setup_logger
setup_logger()

# Get logger for this module
logger = logging.getLogger(__name__)


async def main():
    """Main startup function"""
    try:
        logger.info("=" * 80)
        logger.info("Automated Trading System Starting")
        logger.info("=" * 80)

        # 1. Database initialization
        logger.info("\n[1/4] Initializing database...")
        try:
            from backend.database.database import engine
            from backend.database.models import Base
            Base.metadata.create_all(bind=engine)
            logger.info("OK - Database ready")
        except Exception as e:
            logger.error(f"FAILED - Database initialization failed")
            logger.info("\nSolution:")
            logger.info("  1. Check .env file exists")
            logger.info("  2. Set UPBIT_ACCESS_KEY and UPBIT_SECRET_KEY")
            logger.error(f"  Error: {str(e)}")
            return False

        # 2. Trading system initialization
        logger.info("\n[2/4] Initializing trading system...")
        try:
            from backend.database.database import SessionLocal
            from backend.trading.auto_trading_integration import get_auto_trading_system

            db = SessionLocal()
            system = get_auto_trading_system(db)
            logger.info("OK - Trading system ready")
        except Exception as e:
            logger.error(f"FAILED - Trading system initialization failed")
            logger.error(f"Error: {str(e)}")
            return False

        # 3. Starting trading session
        logger.info("\n[3/4] Starting trading session...")
        try:
            # Load config from config.yaml
            from backend.utils.config import get_config
            trading_config = get_config("trading", {})

            max_entries = trading_config.get("max_entries_per_coin", 2)
            position_size = trading_config.get("position_size_pct", 0.35)
            max_hold = trading_config.get("max_hold_time_seconds", 40)
            tp_range = trading_config.get("take_profit_pct", [0.005, 0.015])
            sl_range = trading_config.get("stop_loss_pct", [-0.007, -0.003])

            session_id = await system.start_session(
                max_entries_per_coin=max_entries,
                position_size_pct=position_size,
                take_profit_pct=tp_range[0] if isinstance(tp_range, (list, tuple)) else tp_range,
                stop_loss_pct=sl_range[0] if isinstance(sl_range, (list, tuple)) else sl_range,
                max_holding_seconds=max_hold
            )
            logger.info(f"OK - Trading session started")
            logger.info(f"  Session ID: {session_id}")
            logger.info(f"  Position size: {position_size*100:.0f}% (Max {max_entries}/coin)")
            logger.info(f"  TP: +{tp_range[0]*100:.1f}% ~ +{tp_range[1]*100:.1f}% | SL: {sl_range[0]*100:.1f}% ~ {sl_range[1]*100:.1f}% | Max hold: {max_hold}s")
        except Exception as e:
            logger.error(f"FAILED - Trading session start failed")
            logger.info("\nSolution:")
            logger.info("  1. Check Upbit API credentials")
            logger.info("  2. Check network connection")
            logger.info("  3. Check WebSocket connection")
            logger.error(f"  Error: {str(e)}")
            return False

        # 4. Real-time monitoring
        logger.info("\n[4/4] Starting real-time monitoring...")
        logger.info("-" * 80)

        start_time = datetime.now()
        check_interval = 5

        try:
            while True:
                try:
                    stats = system.get_statistics()
                    positions = system.get_active_positions()

                    elapsed = (datetime.now() - start_time).total_seconds()
                    elapsed_str = f"{int(elapsed // 3600):02d}:{int((elapsed % 3600) // 60):02d}:{int(elapsed % 60):02d}"

                    logger.info(f"\n[{elapsed_str}] Trading Status")
                    logger.info(f"  Active Positions: {len(positions)}")

                    # Safely access stats with defaults
                    if stats and 'trades' in stats:
                        total_trades = stats['trades'].get('total', 0)
                        win_rate = stats['trades'].get('win_rate', '0.0%')
                        logger.info(f"  Total Trades: {total_trades}")
                        logger.info(f"  Win Rate: {win_rate}")
                    else:
                        logger.info(f"  Total Trades: 0")
                        logger.info(f"  Win Rate: 0.0%")

                    if stats and 'profitability' in stats:
                        net_profit = stats['profitability'].get('net_profit_krw', 0)
                        logger.info(f"  Net P&L: {net_profit:,.0f} KRW")
                    else:
                        logger.info(f"  Net P&L: 0 KRW")

                    if stats and 'patterns' in stats and stats['patterns']:
                        logger.info(f"  Pattern Performance:")
                        for pattern, data in stats['patterns'].items():
                            pattern_trades = data.get('trades', 0)
                            pattern_wr = data.get('win_rate', '0.0%')
                            pattern_profit = data.get('avg_profit', '0 KRW')
                            logger.info(
                                f"    Pattern {pattern}: {pattern_trades} trades, "
                                f"WR={pattern_wr}, Avg={pattern_profit}"
                            )

                except RuntimeError as e:
                    # Critical error - sell failure, stop program immediately
                    if "CRITICAL" in str(e):
                        logger.critical(f"\n{'='*80}")
                        logger.critical(f"CRITICAL SYSTEM ERROR: {str(e)}")
                        logger.critical(f"{'='*80}")
                        logger.critical(f"Stopping trading program due to critical error")
                        logger.critical(f"{'='*80}\n")
                        raise  # Re-raise to trigger KeyboardInterrupt handler
                    else:
                        logger.error(f"Runtime error: {str(e)}", exc_info=False)

                except Exception as e:
                    logger.error(f"Error displaying statistics: {str(e)}", exc_info=False)
                    logger.info(f"  [Statistics unavailable - {str(e).__class__.__name__}]")

                await asyncio.sleep(check_interval)

        except KeyboardInterrupt:
            logger.info("\n" + "=" * 80)
            logger.info("Stopping trading...")
            logger.info("=" * 80)

            summary = await system.stop_session()

            logger.info("\nFinal Results:")
            if summary and 'trades' in summary:
                logger.info(f"  Total trades: {summary['trades'].get('total', 0)}")
                logger.info(f"  Winning: {summary['trades'].get('winning', 0)}")
                logger.info(f"  Losing: {summary['trades'].get('losing', 0)}")
                logger.info(f"  Win rate: {summary['trades'].get('win_rate', '0.0%')}")
            else:
                logger.info(f"  Total trades: 0")
                logger.info(f"  Winning: 0")
                logger.info(f"  Losing: 0")
                logger.info(f"  Win rate: 0.0%")

            if summary and 'profitability' in summary:
                logger.info(f"  Net P&L: {summary['profitability'].get('net_profit_krw', 0):,.0f} KRW")
                logger.info(f"  Profit factor: {summary['profitability'].get('profit_factor', '0.00')}x")
            else:
                logger.info(f"  Net P&L: 0 KRW")
                logger.info(f"  Profit factor: 0.00x")

            if summary and 'patterns' in summary and summary['patterns']:
                logger.info(f"\n  Final Pattern Performance:")
                for pattern, data in summary['patterns'].items():
                    logger.info(
                        f"    Pattern {pattern}: {data.get('trades', 0)} trades, "
                        f"win_rate {data.get('win_rate', '0.0%')}, {data.get('avg_profit', '0 KRW')}"
                    )

            logger.info(f"\n  Session ended at: {datetime.now().isoformat()}")
            logger.info("=" * 80)

            db.close()
            return True

    except Exception as e:
        logger.error(f"\nUnexpected error: {str(e)}", exc_info=True)
        return False


def check_environment():
    """Check environment setup"""
    logger.info("Checking environment...")

    env_file = Path(".env")
    if not env_file.exists():
        logger.warning("  .env file not found")
        logger.info("    Create .env with:")
        logger.info("    UPBIT_ACCESS_KEY=your_key")
        logger.info("    UPBIT_SECRET_KEY=your_secret")
        return False

    required_packages = ['fastapi', 'uvicorn', 'sqlalchemy']
    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)

    if missing:
        logger.warning(f"  Missing packages: {', '.join(missing)}")
        logger.info(f"  Install with: pip install {' '.join(missing)}")
        return False

    logger.info("  Environment OK")
    return True


if __name__ == "__main__":
    logger.info("\n")
    logger.info("╔" + "=" * 78 + "╗")
    logger.info("║" + " " * 78 + "║")
    logger.info("║" + "Upbit Automated Trading System - One-Click Startup".center(78) + "║")
    logger.info("║" + " " * 78 + "║")
    logger.info("╚" + "=" * 78 + "╝")
    logger.info("\n")

    if not check_environment():
        logger.error("\nEnvironment setup required")
        sys.exit(1)

    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\nProgram interrupted")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\nError: {str(e)}", exc_info=True)
        sys.exit(1)
