# Volume Surge Scalping Strategy - API Quick Reference

## Overview
Three simple APIs to control automated high-volume surge coin scalping

## 1. START Trading

### Endpoint
```
POST /api/strategies/volume-surge-scalping/start
```

### Request
```json
{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 2.0,
    "stop_loss_percent": -1.0,
    "volume_multiplier": 3.0,
    "enabled_coins": null
}
```

### Response
```json
{
    "success": true,
    "session_id": "a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6",
    "status": "running",
    "config": {
        "amount_per_trade": 50000,
        "max_daily_trades": 100,
        "take_profit": "2.0%",
        "stop_loss": "-1.0%",
        "volume_multiplier": "3.0x",
        "enabled_coins": "All coins"
    }
}
```

### CURL Example
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 2.0,
    "stop_loss_percent": -1.0,
    "volume_multiplier": 3.0
  }'
```

---

## 2. CHECK Status

### Endpoint
```
GET /api/strategies/volume-surge-scalping/status/{session_id}
```

### URL Parameter
- `session_id`: The ID returned from the START endpoint

### Response
```json
{
    "success": true,
    "session_id": "a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6",
    "status": "running",
    "stats": {
        "total_trades": 5,
        "total_profit": 5250.0,
        "total_loss": -500.0,
        "daily_trades": 3,
        "daily_profit": 3150.0,
        "daily_loss": -200.0
    },
    "active_positions": ["KRW-BTC", "KRW-ETH"],
    "start_time": "2025-11-16T04:29:00",
    "error_count": 0
}
```

### CURL Example
```bash
curl -X GET http://localhost:8000/api/strategies/volume-surge-scalping/status/a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6
```

---

## 3. STOP Trading

### Endpoint
```
POST /api/strategies/volume-surge-scalping/stop/{session_id}
```

### URL Parameter
- `session_id`: The ID returned from the START endpoint

### Response
```json
{
    "success": true,
    "session_id": "a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6",
    "status": "stopped",
    "final_stats": {
        "total_trades": 15,
        "total_profit": 15750.0,
        "total_loss": -1500.0,
        "daily_trades": 15,
        "daily_profit": 15750.0,
        "daily_loss": -1500.0
    }
}
```

### CURL Example
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/a1b2c3d4-e5f6-7g8h-i9j0-k1l2m3n4o5p6
```

---

## Parameter Explanations

| Parameter | Type | Default | Range | Description |
|-----------|------|---------|-------|-------------|
| `amount_per_trade` | float | 50,000 | 10,000+ | KRW amount per trade |
| `max_daily_trades` | int | 100 | 1-1000 | Max trades per day |
| `take_profit_percent` | float | 2.0 | 0.5-10.0 | Profit target percentage |
| `stop_loss_percent` | float | -1.0 | -10.0 to -0.1 | Loss limit percentage |
| `volume_multiplier` | float | 3.0 | 1.5-10.0 | Volume threshold multiplier |
| `enabled_coins` | list/null | null | List or null | Specific coins to trade |

---

## Common Scenarios

### Scenario 1: Start with All Coins (Default)
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{"amount_per_trade": 50000}'
```

### Scenario 2: Trade Only Major Coins
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "enabled_coins": ["KRW-BTC", "KRW-ETH", "KRW-USDT"]
  }'
```

### Scenario 3: Aggressive Trading
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 100000,
    "max_daily_trades": 500,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.5,
    "volume_multiplier": 2.0
  }'
```

### Scenario 4: Conservative Trading
```bash
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 30000,
    "max_daily_trades": 50,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 4.0
  }'
```

---

## Response Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad request (invalid parameters) |
| 404 | Session not found |
| 500 | Server error |

---

## Example Workflow

### 1. Start Trading
```bash
SESSION_ID=$(curl -s -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{"amount_per_trade": 50000}' | jq -r '.session_id')

echo "Started trading session: $SESSION_ID"
```

### 2. Monitor Every 5 Minutes
```bash
watch -n 300 'curl -s http://localhost:8000/api/strategies/volume-surge-scalping/status/'$SESSION_ID' | jq'
```

### 3. Stop After 2 Hours
```bash
sleep 7200  # 2 hours
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/$SESSION_ID | jq
```

---

## Integration Example (Python)

```python
import requests
import json
import time

API_BASE = "http://localhost:8000/api/strategies/volume-surge-scalping"

# Start trading
response = requests.post(f"{API_BASE}/start", json={
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 2.0,
    "stop_loss_percent": -1.0,
    "volume_multiplier": 3.0
})

session_id = response.json()["session_id"]
print(f"Started session: {session_id}")

# Monitor status
for i in range(24):  # Check every 5 minutes for 2 hours
    time.sleep(300)
    status = requests.get(f"{API_BASE}/status/{session_id}").json()
    print(f"Trades: {status['stats']['daily_trades']}, Profit: {status['stats']['daily_profit']:+,.0f} KRW")

# Stop trading
result = requests.post(f"{API_BASE}/stop/{session_id}").json()
print(f"Final profit: {result['final_stats']['total_profit']:+,.0f} KRW")
```

---

## Integration Example (JavaScript)

```javascript
const API_BASE = "http://localhost:8000/api/strategies/volume-surge-scalping";

async function startTrading() {
    const response = await fetch(`${API_BASE}/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            amount_per_trade: 50000,
            max_daily_trades: 100,
            take_profit_percent: 2.0,
            stop_loss_percent: -1.0,
            volume_multiplier: 3.0
        })
    });

    const data = await response.json();
    return data.session_id;
}

async function checkStatus(sessionId) {
    const response = await fetch(`${API_BASE}/status/${sessionId}`);
    const data = await response.json();
    console.log(`Daily Profit: ${data.stats.daily_profit} KRW`);
    console.log(`Active Positions: ${data.active_positions.join(', ')}`);
}

async function stopTrading(sessionId) {
    const response = await fetch(`${API_BASE}/stop/${sessionId}`, {
        method: 'POST'
    });

    const data = await response.json();
    console.log(`Final Profit: ${data.final_stats.total_profit} KRW`);
}

// Usage
const sessionId = await startTrading();
setInterval(() => checkStatus(sessionId), 300000); // Check every 5 minutes
```

---

## Debugging Tips

### Issue: 404 Session Not Found
- Make sure you have the correct session_id
- Session might have expired
- Check server logs for errors

### Issue: Empty active_positions
- Trading hasn't triggered yet (no volume surge detected)
- Check market conditions - strategy needs high volume coins
- Try lower volume_multiplier

### Issue: high error_count
- Check API credentials
- Verify Upbit API is accessible
- Check network connectivity

---

## Support

For detailed documentation: See `VOLUME_SURGE_SCALPING_GUIDE.md`
For implementation details: See `IMPLEMENTATION_SUMMARY.md`
For testing examples: See `test_volume_surge_strategy.py`
