# Auto Trading Quick Start Guide

## Prerequisites

1. Python 3.10+
2. Upbit API keys (for real trading)
3. Server running on http://localhost:8000

## Setup

### 1. Install Dependencies
```bash
cd packages/server
pip install -r requirements.txt
```

### 2. Configure Environment
Create or update `.env` file:
```env
# Upbit API Keys (for real trading)
UPBIT_ACCESS_KEY=your_access_key_here
UPBIT_SECRET_KEY=your_secret_key_here

# Trading Settings
TRADING_MODE=real              # or "simulation"
MAX_TRADE_AMOUNT=50000
STOP_LOSS_PERCENT=5.0
TAKE_PROFIT_PERCENT=10.0

# Server
HOST=0.0.0.0
PORT=8000

# Logging
LOG_LEVEL=INFO
```

### 3. Start Server
```bash
python main.py
```

You should see:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete
INFO:     Uvicorn running on http://0.0.0.0:8000
```

## Basic Usage

### Option 1: cURL (Command Line)

#### Start Auto Trading - Scalping Strategy
```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Scalping Bot",
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "max_daily_trades": 10,
    "frequency": "30m",
    "min_confidence": 70
  }'
```

Response:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "config": {
    "name": "My Scalping Bot",
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "frequency": "30m",
    "min_confidence": 70
  },
  "message": "자동 매매 'My Scalping Bot' 시작됨 (전략: scalping, 빈도: 30m, 거래당: 50,000원)"
}
```

Save the `session_id` for later use.

#### Check Status
```bash
curl http://localhost:8000/api/auto-trading/status/550e8400-e29b-41d4-a716-446655440000
```

Response:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "My Scalping Bot",
  "status": "running",
  "statistics": {
    "total_trades": 3,
    "total_profit": 75000,
    "total_loss": -10000,
    "roi": 6.5,
    "active_positions": ["BTC", "ETH"]
  },
  "config": { ... }
}
```

#### Pause Trading
```bash
curl -X POST http://localhost:8000/api/auto-trading/pause/550e8400-e29b-41d4-a716-446655440000
```

#### Resume Trading
```bash
curl -X POST http://localhost:8000/api/auto-trading/resume/550e8400-e29b-41d4-a716-446655440000
```

#### Stop Trading
```bash
curl -X POST http://localhost:8000/api/auto-trading/stop/550e8400-e29b-41d4-a716-446655440000
```

#### List All Sessions
```bash
curl http://localhost:8000/api/auto-trading/sessions
```

### Option 2: Python Script

```python
import requests
import json
import time

BASE_URL = "http://localhost:8000"

# Start auto trading
start_response = requests.post(
    f"{BASE_URL}/api/auto-trading/start",
    json={
        "name": "Python Auto Trading",
        "strategy_type": "swing",
        "amount_per_trade": 100000,
        "max_daily_trades": 5,
        "frequency": "1h",
        "min_confidence": 75
    }
)

session_data = start_response.json()
session_id = session_data["session_id"]
print(f"Started trading session: {session_id}")

# Check status every 30 seconds
for i in range(10):
    time.sleep(30)

    status_response = requests.get(
        f"{BASE_URL}/api/auto-trading/status/{session_id}"
    )
    status = status_response.json()

    print(f"\nStatus Update #{i+1}:")
    print(f"  Status: {status['status']}")
    print(f"  Total Trades: {status['statistics']['total_trades']}")
    print(f"  Total Profit: {status['statistics']['total_profit']:,}")
    print(f"  ROI: {status['statistics']['roi']:.2f}%")
    print(f"  Active Positions: {status['statistics']['active_positions']}")

# Stop trading
stop_response = requests.post(
    f"{BASE_URL}/api/auto-trading/stop/{session_id}"
)
final_stats = stop_response.json()

print(f"\n=== Final Results ===")
print(f"Total Trades: {final_stats['total_trades']}")
print(f"Profit: {final_stats['total_profit']:,}")
print(f"Loss: {final_stats['total_loss']:,}")
print(f"ROI: {final_stats['roi']:.2f}%")
```

## Common Strategies

### Scalping Strategy (Short-term, High Frequency)
```json
{
  "name": "Ultra Scalping",
  "strategy_type": "scalping",
  "amount_per_trade": 30000,
  "max_daily_trades": 20,
  "frequency": "5m",           # Check every 5 minutes
  "min_confidence": 80,         # High confidence
  "auto_stop_loss": -1.0,      # Tight stop-loss
  "auto_take_profit": 1.5      # Quick profit target
}
```

### Swing Trading Strategy (Medium-term, Moderate Frequency)
```json
{
  "name": "Swing Trader",
  "strategy_type": "swing",
  "amount_per_trade": 100000,
  "max_daily_trades": 5,
  "frequency": "30m",          # Check every 30 minutes
  "min_confidence": 70,
  "auto_stop_loss": -3.0,      # Moderate stop-loss
  "auto_take_profit": 5.0      # Larger profit target
}
```

### Safe Strategy (Conservative, Low Frequency)
```json
{
  "name": "Safe Long-term",
  "strategy_type": "safe",
  "amount_per_trade": 50000,
  "max_daily_trades": 2,
  "frequency": "4h",           # Check every 4 hours
  "min_confidence": 75,
  "auto_stop_loss": -5.0,      # Large stop-loss
  "auto_take_profit": 10.0     # Large profit target
}
```

## Testing

### Run Integration Tests
```bash
python test_integration.py
```

Expected output:
```
============================================================
Auto Trading System Integration Tests
============================================================

Test 1: AutoTradingManager Initialization
[PASS] AutoTradingManager initialized with dependencies

Test 2: Session Creation
[PASS] Session created successfully

Test 3: AsyncIO Task Creation
[PASS] AsyncIO task created successfully

Test 4: DI Container Setup
[PASS] DI Container setup successful

Test 5: MarketAnalyzer Methods
[PASS] MarketAnalyzer methods working

============================================================
Test Summary
============================================================
[PASS]: Manager Initialization
[PASS]: Session Creation
[PASS]: AsyncIO Task Creation
[PASS]: DI Container Setup
[PASS]: MarketAnalyzer Methods

Total: 5 | Passed: 5 | Failed: 0

[PASS] All tests passed!
```

### Run API Tests
```bash
python test_auto_trading_api.py
```

## Monitoring

### Real-Time Status Updates
```bash
# Watch status every 5 seconds
while true; do
  curl http://localhost:8000/api/auto-trading/status/{session_id} | jq .
  sleep 5
done
```

### View Logs
```bash
# Server logs in terminal
tail -f data/logs/trading.log

# Or grep for specific session
grep "550e8400" data/logs/trading.log
```

## Configuration Options

### Frequency Options
- `1m` - Every 1 minute (high-frequency scalping)
- `5m` - Every 5 minutes
- `15m` - Every 15 minutes
- `30m` - Every 30 minutes (recommended default)
- `1h` - Every 1 hour
- `4h` - Every 4 hours
- `1d` - Every day

### Min Confidence
- `50` - Very aggressive (risky)
- `70` - Balanced (recommended)
- `85` - Conservative (safer, fewer trades)

### Risk Parameters
- `max_daily_trades`: Limit number of trades per day
- `max_daily_loss`: Stop trading if daily loss exceeds this
- `auto_stop_loss`: Automatic exit if loss reaches this %
- `auto_take_profit`: Automatic exit if profit reaches this %

### Coin Filtering
```json
{
  "enabled_coins": ["BTC", "ETH", "AVAX"],  # Only trade these
  "disabled_coins": ["SHIB", "DOGE"]        # Never trade these
}
```

Use `enabled_coins: null` to trade all coins.

## Troubleshooting

### Server Won't Start
```bash
# Check if port 8000 is already in use
netstat -ano | findstr :8000

# Kill the process using the port
taskkill /PID <PID> /F

# Try again
python main.py
```

### Status Returns 404
- Session ID is invalid or session was deleted
- Check session_id matches the response from start endpoint

### No Trades Being Executed
- Check MarketAnalyzer has analyzed coins (may need sample data)
- Check min_confidence is not too high
- Check frequency interval (may need to wait longer)

### API Request Fails
- Ensure server is running
- Check request format (JSON must be valid)
- Check URL is correct
- Use `curl -v` for verbose output

## API Documentation

Full API documentation available at:
```
http://localhost:8000/docs      # Interactive Swagger UI
http://localhost:8000/redoc     # ReDoc documentation
```

## Best Practices

1. **Start with simulation mode** to test before using real money
   ```bash
   # In .env
   TRADING_MODE=simulation
   ```

2. **Use conservative settings** when starting
   ```json
   {
     "frequency": "30m",
     "min_confidence": 75,
     "auto_stop_loss": -5.0,
     "max_daily_trades": 5
   }
   ```

3. **Monitor regularly** and adjust based on performance
   ```bash
   curl http://localhost:8000/api/auto-trading/status/{session_id}
   ```

4. **Set daily loss limits** to protect capital
   ```json
   {
     "max_daily_loss": -500000    # Stop if lose 500K in a day
   }
   ```

5. **Use coin filtering** to focus on specific assets
   ```json
   {
     "enabled_coins": ["BTC", "ETH"]    # Only these
   }
   ```

6. **Pause before market events** if needed
   ```bash
   curl -X POST http://localhost:8000/api/auto-trading/pause/{session_id}
   ```

## Support

For issues or questions:
1. Check logs: `data/logs/trading.log`
2. Run integration tests: `python test_integration.py`
3. Run API tests: `python test_auto_trading_api.py`
4. Review code: `AUTO_TRADING_IMPLEMENTATION.md`

## Examples

### Example 1: Start Scalping on Major Coins
```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Scalp BTC/ETH",
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "max_daily_trades": 15,
    "frequency": "15m",
    "min_confidence": 75,
    "enabled_coins": ["BTC", "ETH"],
    "auto_stop_loss": -1.0,
    "auto_take_profit": 2.0
  }'
```

### Example 2: Conservative Swing Trading
```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Conservative Swing",
    "strategy_type": "swing",
    "amount_per_trade": 100000,
    "max_daily_trades": 3,
    "max_daily_loss": -300000,
    "frequency": "1h",
    "min_confidence": 80,
    "disabled_coins": ["SHIB", "DOGE", "PEPE"],
    "auto_stop_loss": -4.0,
    "auto_take_profit": 6.0
  }'
```

### Example 3: Safe Long-term Position Building
```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Long-term Safe",
    "strategy_type": "safe",
    "amount_per_trade": 50000,
    "max_daily_trades": 1,
    "max_daily_loss": -200000,
    "frequency": "4h",
    "min_confidence": 85,
    "enabled_coins": ["BTC", "ETH", "AVAX", "SOL"],
    "auto_stop_loss": -8.0,
    "auto_take_profit": 12.0
  }'
```

## Next Steps

1. Read [AUTO_TRADING_IMPLEMENTATION.md](AUTO_TRADING_IMPLEMENTATION.md) for architecture details
2. Run tests to verify setup
3. Start with simulation mode
4. Try the examples above
5. Adjust parameters based on your risk tolerance
6. Deploy to production when confident

Good luck with automated trading!
