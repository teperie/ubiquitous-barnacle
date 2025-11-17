# Automated Trading System - Quick Start Guide

Get your automated trading system up and running in 5 minutes!

## Prerequisites

```bash
# Install dependencies
pip install fastapi uvicorn sqlalchemy upbit-exchange-api

# Set up environment variables
cp .env.example .env

# Edit .env with your Upbit API credentials:
# UPBIT_ACCESS_KEY=your_access_key
# UPBIT_SECRET_KEY=your_secret_key
```

## 1. Database Setup

```bash
# From packages/server directory
python -m backend.database.init_db

# This creates:
# - automated_trading_sessions table
# - automated_trades table
# - Plus all existing tables
```

## 2. Start FastAPI Server

```bash
# From packages/server directory
uvicorn backend.web.app:app --reload --port 8000
```

Server runs at: `http://localhost:8000`

## 3. Start Trading (Python API)

### Option A: Use the Python API directly

```python
import asyncio
from sqlalchemy.orm import Session
from backend.trading.auto_trading_integration import get_auto_trading_system
from backend.database.database import SessionLocal

async def main():
    # Get database session
    db = SessionLocal()

    # Get trading system
    system = get_auto_trading_system(db)

    # Start session
    session_id = await system.start_session(
        max_entries_per_coin=2,
        position_size_pct=0.35,  # 35%
        take_profit_pct=0.01,    # 1%
        stop_loss_pct=-0.005,    # -0.5%
        max_holding_seconds=40   # 40s max
    )
    print(f"✓ Trading started: {session_id}")

    # Monitor in real-time
    import time
    for i in range(60):  # Monitor for 60 seconds
        status = system.get_session_status()
        stats = system.get_statistics()
        positions = system.get_active_positions()

        print(f"\n[{i}s] Positions: {len(positions)}")
        if stats.get('trades'):
            print(f"  Win Rate: {stats['trades'].get('win_rate', 'N/A')}")
            print(f"  Net P/L: {stats['profitability'].get('net_profit_krw', 0):.0f} KRW")

        await asyncio.sleep(1)

    # Stop session and get final results
    summary = await system.stop_session()
    print(f"\n✓ Trading stopped")
    print(f"Final Win Rate: {summary['trades']['win_rate']}")
    print(f"Final P/L: {summary['profitability']['net_profit_krw']:.0f} KRW")

    db.close()

# Run
asyncio.run(main())
```

### Option B: Use REST API

```bash
# Start trading
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "max_entries_per_coin": 2,
    "position_size_pct": 0.35,
    "take_profit_pct": 0.01,
    "stop_loss_pct": -0.005,
    "max_holding_seconds": 40
  }'

# Response:
# {
#   "session_id": "session_abc123",
#   "status": "running"
# }
```

## 4. Monitor Trading

### Get Current Status

```python
status = system.get_session_status()
print(status)
# {
#   "is_running": True,
#   "trader_status": "running",
#   "exit_monitoring": True,
#   "timestamp": "2024-11-18T10:30:45.123456"
# }
```

### Get Active Positions

```python
positions = system.get_active_positions()
for pos in positions:
    print(f"{pos['ticker']} Pattern {pos['pattern_type']}: "
          f"{pos['profit_pct']:.2%} ({pos['hold_seconds']:.0f}s)")
```

### Get Trade History

```python
history = system.get_trade_history()
for trade in history:
    print(f"{trade['ticker']} {trade['pattern']}: "
          f"{trade['profit_pct']} exit_reason={trade['exit_reason']}")
```

### Get Complete Statistics

```python
stats = system.get_statistics()

print(f"Total Trades: {stats['trades']['total']}")
print(f"Win Rate: {stats['trades']['win_rate']}")
print(f"Net P/L: {stats['profitability']['net_profit_krw']:.0f} KRW")
print(f"Profit Factor: {stats['profitability']['profit_factor']}")

print("\nPattern Performance:")
for pattern, metrics in stats['patterns'].items():
    print(f"  Pattern {pattern}: {metrics['trades']} trades, "
          f"win rate {metrics['win_rate']}, "
          f"avg profit {metrics['avg_profit']}")

print("\nExit Breakdown:")
exits = stats['exits']
print(f"  Take Profit: {exits['take_profit']} ({exits['take_profit']/stats['trades']['total']*100:.1f}%)")
print(f"  Stop Loss: {exits['stop_loss']} ({exits['stop_loss']/stats['trades']['total']*100:.1f}%)")
print(f"  Time Limit: {exits['time_limit']} ({exits['time_limit']/stats['trades']['total']*100:.1f}%)")
```

## 5. Control Trading

### Pause Trading (keeps monitoring for exits)

```python
success = await system.pause_session()
print(f"Paused: {success}")
```

### Resume Trading

```python
success = await system.resume_session()
print(f"Resumed: {success}")
```

### Stop Trading (closes all positions)

```python
summary = await system.stop_session()
print(f"Final Stats: {summary}")
```

## 6. View Results in Database

```python
from backend.database.auto_trading_repository import AutoTradingRepository

repo = AutoTradingRepository(db)

# Get session statistics
stats = repo.get_session_statistics("session_abc123")
print(f"Session: {stats['session_id']}")
print(f"Total Trades: {stats['total_trades']}")
print(f"Win Rate: {stats['win_rate']}")

# Get recent trades
recent = repo.get_recent_trades("session_abc123", limit=5)
for trade in recent:
    print(f"{trade['ticker']}: {trade['profit_pct']} ({trade['exit_reason']})")

# Get ticker performance
ticker_stats = repo.get_ticker_statistics("session_abc123", "KRW-BTC")
print(f"BTC: {ticker_stats['total_trades']} trades, "
      f"{ticker_stats['win_rate']} win rate, "
      f"{ticker_stats['net_profit_krw']:.0f} KRW")
```

## Complete Example Script

Save as `start_trading.py`:

```python
#!/usr/bin/env python3
"""Complete automated trading startup example"""

import asyncio
import logging
from datetime import datetime
from sqlalchemy.orm import Session

from backend.trading.auto_trading_integration import get_auto_trading_system
from backend.database.database import SessionLocal
from backend.database.auto_trading_repository import AutoTradingRepository

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def monitor_session(system, duration_seconds=300):
    """Monitor a trading session for specified duration"""
    start_time = datetime.now()

    while (datetime.now() - start_time).total_seconds() < duration_seconds:
        try:
            # Get current stats
            stats = system.get_statistics()
            positions = system.get_active_positions()

            if stats:
                elapsed = (datetime.now() - start_time).total_seconds()
                print(f"\n[{elapsed:.0f}s] Trading Status")
                print(f"  Positions: {len(positions)} open")
                print(f"  Trades: {stats['trades']['total']} total")
                print(f"  Win Rate: {stats['trades']['win_rate']}")
                print(f"  Net P/L: {stats['profitability']['net_profit_krw']:.0f} KRW")

            await asyncio.sleep(10)  # Update every 10 seconds

        except Exception as e:
            logger.error(f"Monitor error: {e}")
            await asyncio.sleep(5)


async def main():
    """Main entry point"""
    db = SessionLocal()

    try:
        # Initialize system
        system = get_auto_trading_system(db)
        logger.info("Starting automated trading system...")

        # Start session
        session_id = await system.start_session(
            max_entries_per_coin=2,
            position_size_pct=0.35,
            take_profit_pct=0.01,
            stop_loss_pct=-0.005,
            max_holding_seconds=40
        )
        logger.info(f"✓ Trading session started: {session_id}")

        # Monitor for 5 minutes
        await monitor_session(system, duration_seconds=300)

        # Stop and report
        logger.info("Stopping trading session...")
        summary = await system.stop_session()

        logger.info("=" * 60)
        logger.info("FINAL RESULTS")
        logger.info("=" * 60)
        logger.info(f"Total Trades: {summary['trades']['total']}")
        logger.info(f"Winning Trades: {summary['trades']['winning']}")
        logger.info(f"Losing Trades: {summary['trades']['losing']}")
        logger.info(f"Win Rate: {summary['trades']['win_rate']}")
        logger.info(f"Net Profit: {summary['profitability']['net_profit_krw']:.0f} KRW")
        logger.info(f"Profit Factor: {summary['profitability']['profit_factor']}")
        logger.info("=" * 60)

        # Save to database and print
        repo = AutoTradingRepository(db)
        stats = repo.get_session_statistics(session_id)

        logger.info("\nPer-Pattern Performance:")
        for pattern in ['A', 'B', 'C']:
            p_data = stats['patterns'][pattern]
            logger.info(f"  Pattern {pattern}: {p_data.get('trades', 0)} trades")

    except KeyboardInterrupt:
        logger.info("Trading interrupted by user")
        await system.stop_session()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
```

Run with:
```bash
python start_trading.py
```

## REST API Quick Reference

```bash
# Start trading
curl -X POST http://localhost:8000/api/auto-trading/start

# Get status
curl http://localhost:8000/api/auto-trading/status

# Get statistics
curl http://localhost:8000/api/auto-trading/stats

# Get positions
curl http://localhost:8000/api/auto-trading/positions

# Get history
curl http://localhost:8000/api/auto-trading/history

# Get pattern performance
curl http://localhost:8000/api/auto-trading/patterns

# Pause trading
curl -X POST http://localhost:8000/api/auto-trading/pause

# Resume trading
curl -X POST http://localhost:8000/api/auto-trading/resume

# Stop trading
curl -X POST http://localhost:8000/api/auto-trading/stop
```

## Configuration Guide

### Default Parameters
```python
max_entries_per_coin=2         # Max 2 entries per coin per session
position_size_pct=0.35         # Use 35% of available balance
take_profit_pct=0.01           # Take profit at 1% gain
stop_loss_pct=-0.005           # Stop loss at -0.5% loss
max_holding_seconds=40         # Close after 40 seconds
```

### Pattern Thresholds
- **Pattern A:** 3x volume, 60% fill ratio (150% execution)
- **Pattern B:** 3x volume, -1% to -2% adjustment, re-breakout
- **Pattern C:** -5% drop, 2x volume, 1% V-recovery

### Forbidden Patterns
1. Red candle with 3x volume
2. Spread > 0.3%
3. Low-cap pumps (30%+)
4. Slow rises without volume

## Troubleshooting

### Issue: "No trades generated"
Check:
1. Pattern detection thresholds in debug log
2. Volume analyzer baseline is building (needs 50+ candles)
3. Forbidden filter not blocking all opportunities

### Issue: "Connection timeout"
Check:
1. Upbit API credentials in `.env`
2. Internet connection
3. Upbit WebSocket endpoint status

### Issue: "Database error"
Check:
1. Database migration ran: `python -m backend.database.init_db`
2. Database connection string in `.env`
3. SQLAlchemy session cleanup in finally block

## Next Steps

1. **Paper Trade:** Start with simulated positions to verify logic
2. **Monitor Patterns:** Adjust thresholds based on 100+ trades
3. **Backtest:** Use historical data to optimize parameters
4. **Scale Up:** Gradually increase position size as confidence grows
5. **Deploy:** Move to production with proper monitoring

---

**Happy Trading!** 🚀

For detailed documentation, see [IMPLEMENTATION_GUIDE.md](IMPLEMENTATION_GUIDE.md)
