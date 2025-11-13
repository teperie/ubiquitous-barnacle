# Auto Trading API Reference

## Base URL
```
http://localhost:8000/api/auto-trading
```

## Authentication
Currently no authentication (will be added in future releases).

## Content-Type
All requests and responses use `application/json`.

---

## Endpoints

### 1. Start Auto Trading

**POST** `/start`

Start a new automated trading session.

#### Request Headers
```
Content-Type: application/json
```

#### Request Body
| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| name | string | Yes | - | Name of the trading session |
| strategy_type | string | No | "scalping" | Trading strategy: `scalping`, `swing`, or `safe` |
| amount_per_trade | number | No | 50000 | Amount in KRW per trade (5,000 - 1,000,000) |
| max_daily_trades | integer | No | 10 | Maximum number of trades per day (1-100) |
| max_daily_loss | number | No | -200000 | Maximum daily loss in KRW before stopping |
| frequency | string | No | "30m" | Trading frequency: `1m`, `5m`, `15m`, `30m`, `1h`, `4h`, `1d` |
| min_confidence | number | No | 70.0 | Minimum confidence score (0-100) |
| auto_stop_loss | number | No | -1.0 | Auto stop-loss percentage (-0.5 to -10.0) |
| auto_take_profit | number | No | 2.0 | Auto take-profit percentage (0.5 to 50.0) |
| enabled_coins | array | No | null | List of coins to trade (null = all coins) |
| disabled_coins | array | No | null | List of coins to exclude |
| diversification_limit | number | No | 0.3 | Maximum position size per coin (0.0-1.0) |

#### Example Request
```bash
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Trading Bot",
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "max_daily_trades": 10,
    "frequency": "30m",
    "min_confidence": 70,
    "enabled_coins": ["BTC", "ETH", "AVAX"]
  }'
```

#### Response (200 OK)
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "config": {
    "name": "My Trading Bot",
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "frequency": "30m",
    "min_confidence": 70.0,
    "max_daily_trades": 10,
    "max_daily_loss": -200000
  },
  "message": "자동 매매 'My Trading Bot' 시작됨 (전략: scalping, 빈도: 30m, 거래당: 50,000원)"
}
```

#### Error Responses

**400 Bad Request** - Invalid input
```json
{
  "detail": "Session name is required"
}
```

Possible errors:
- "Session name is required"
- "Invalid strategy type. Must be one of: scalping, swing, safe"
- "Amount per trade must be at least 5,000 KRW"
- "Amount per trade must not exceed 1,000,000 KRW"
- "Max daily trades must be positive"
- "Min confidence must be between 0 and 100"
- "Invalid frequency. Must be one of: 1m, 5m, 15m, 30m, 1h, 4h, 1d"

**500 Internal Server Error**
```json
{
  "detail": "자동 매매 시작 중 오류: {error details}"
}
```

---

### 2. Get Auto Trading Status

**GET** `/status/{session_id}`

Get detailed status and statistics for a trading session.

#### Path Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| session_id | string | Yes | Unique session identifier (UUID format) |

#### Example Request
```bash
curl http://localhost:8000/api/auto-trading/status/550e8400-e29b-41d4-a716-446655440000
```

#### Response (200 OK)
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "My Trading Bot",
  "status": "running",
  "statistics": {
    "status": "running",
    "total_trades": 5,
    "daily_trades": 2,
    "total_profit": 125000,
    "total_loss": -15000,
    "daily_profit": 100000,
    "daily_loss": -10000,
    "roi": 11.0,
    "daily_roi": 9.0,
    "active_positions": ["BTC", "ETH"],
    "error_count": 0,
    "last_trade_time": "2024-11-14T10:30:00",
    "start_time": "2024-11-14T09:00:00"
  },
  "config": {
    "strategy_type": "scalping",
    "amount_per_trade": 50000,
    "frequency": "30m",
    "min_confidence": 70.0,
    "max_daily_trades": 10,
    "max_daily_loss": -200000
  }
}
```

#### Statistics Explanation
| Field | Type | Description |
|-------|------|-------------|
| total_trades | integer | Total number of trades executed |
| daily_trades | integer | Number of trades today |
| total_profit | number | Total profit in KRW |
| total_loss | number | Total loss in KRW (negative value) |
| daily_profit | number | Daily profit in KRW |
| daily_loss | number | Daily loss in KRW (negative value) |
| roi | number | Return on Investment percentage (total) |
| daily_roi | number | Daily ROI percentage |
| active_positions | array | List of coins currently held |
| error_count | integer | Number of errors encountered |
| last_trade_time | string | ISO 8601 timestamp of last trade |
| start_time | string | ISO 8601 timestamp when session started |

#### Error Responses

**404 Not Found** - Session not found
```json
{
  "detail": "Session 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**500 Internal Server Error**
```json
{
  "detail": "상태 조회 중 오류: {error details}"
}
```

---

### 3. Pause Auto Trading

**POST** `/pause/{session_id}`

Pause a running trading session. Positions are kept; no new trades are executed.

#### Path Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| session_id | string | Yes | Unique session identifier (UUID format) |

#### Example Request
```bash
curl -X POST http://localhost:8000/api/auto-trading/pause/550e8400-e29b-41d4-a716-446655440000
```

#### Response (200 OK)
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "paused",
  "message": "자동 매매 일시중지됨"
}
```

#### Error Responses

**404 Not Found**
```json
{
  "detail": "Session 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**500 Internal Server Error**
```json
{
  "detail": "일시중지 중 오류: {error details}"
}
```

---

### 4. Resume Auto Trading

**POST** `/resume/{session_id}`

Resume a paused trading session.

#### Path Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| session_id | string | Yes | Unique session identifier (UUID format) |

#### Example Request
```bash
curl -X POST http://localhost:8000/api/auto-trading/resume/550e8400-e29b-41d4-a716-446655440000
```

#### Response (200 OK)
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "message": "자동 매매 재개됨"
}
```

#### Error Responses

**404 Not Found**
```json
{
  "detail": "Session 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**500 Internal Server Error**
```json
{
  "detail": "재개 중 오류: {error details}"
}
```

---

### 5. Stop Auto Trading

**POST** `/stop/{session_id}`

Stop a trading session. All positions are liquidated and the session is closed.

#### Path Parameters
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| session_id | string | Yes | Unique session identifier (UUID format) |

#### Example Request
```bash
curl -X POST http://localhost:8000/api/auto-trading/stop/550e8400-e29b-41d4-a716-446655440000
```

#### Response (200 OK)
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "stopped",
  "total_trades": 5,
  "total_profit": 125000,
  "total_loss": -15000,
  "roi": 11.0,
  "message": "자동 매매 중지됨"
}
```

#### Error Responses

**404 Not Found**
```json
{
  "detail": "Session 550e8400-e29b-41d4-a716-446655440000 not found"
}
```

**500 Internal Server Error**
```json
{
  "detail": "중지 중 오류: {error details}"
}
```

---

### 6. List All Auto Trading Sessions

**GET** `/sessions`

Get a list of all auto trading sessions (running, paused, and stopped).

#### Query Parameters
None

#### Example Request
```bash
curl http://localhost:8000/api/auto-trading/sessions
```

#### Response (200 OK)
```json
{
  "sessions": [
    {
      "session_id": "550e8400-e29b-41d4-a716-446655440000",
      "name": "My Trading Bot",
      "status": "running",
      "total_trades": 5,
      "total_profit": 125000,
      "total_loss": -15000,
      "roi": 11.0,
      "active_positions": 2
    },
    {
      "session_id": "660e8400-e29b-41d4-a716-446655440001",
      "name": "Scalping Bot",
      "status": "stopped",
      "total_trades": 20,
      "total_profit": 500000,
      "total_loss": -50000,
      "roi": 22.5,
      "active_positions": 0
    }
  ],
  "total": 2
}
```

#### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| sessions | array | List of session objects |
| total | integer | Total number of sessions |

#### Session Object Fields

| Field | Type | Description |
|-------|------|-------------|
| session_id | string | Unique session identifier |
| name | string | Session name |
| status | string | Session status: `idle`, `running`, `paused`, `stopped`, `error`, `completed` |
| total_trades | integer | Total trades executed |
| total_profit | number | Total profit in KRW |
| total_loss | number | Total loss in KRW |
| roi | number | Return on Investment percentage |
| active_positions | integer | Number of active positions (coins held) |

#### Error Responses

**500 Internal Server Error**
```json
{
  "detail": "세션 조회 중 오류: {error details}"
}
```

---

## Status Codes

| Code | Meaning | When It Occurs |
|------|---------|---------------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid input parameters |
| 404 | Not Found | Session not found |
| 500 | Internal Server Error | Server error during processing |

---

## Data Types

### Strategy Type
- `scalping` - High-frequency, quick trades
- `swing` - Medium-term positions
- `safe` - Conservative, low-risk trades

### Status
- `idle` - Session created but not started
- `running` - Session actively trading
- `paused` - Session temporarily paused
- `stopped` - Session ended
- `error` - Error state
- `completed` - Session completed successfully

### Frequency
- `1m` - Every 1 minute
- `5m` - Every 5 minutes
- `15m` - Every 15 minutes
- `30m` - Every 30 minutes
- `1h` - Every 1 hour
- `4h` - Every 4 hours
- `1d` - Every 1 day

---

## Examples

### Example 1: Complete Trading Session Flow

```bash
# 1. Start trading
SESSION=$(curl -s -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Session",
    "strategy_type": "scalping",
    "amount_per_trade": 50000
  }' | jq -r .session_id)

echo "Started session: $SESSION"

# 2. Wait and check status
sleep 30
curl http://localhost:8000/api/auto-trading/status/$SESSION | jq .

# 3. Pause trading
curl -X POST http://localhost:8000/api/auto-trading/pause/$SESSION

# 4. Wait 1 minute
sleep 60

# 5. Resume trading
curl -X POST http://localhost:8000/api/auto-trading/resume/$SESSION

# 6. Wait and check final status
sleep 30
curl http://localhost:8000/api/auto-trading/status/$SESSION | jq .

# 7. Stop trading
curl -X POST http://localhost:8000/api/auto-trading/stop/$SESSION | jq .
```

### Example 2: Monitor Multiple Sessions

```bash
#!/bin/bash

# Get all sessions
SESSIONS=$(curl -s http://localhost:8000/api/auto-trading/sessions | jq -r '.sessions[].session_id')

echo "Monitoring sessions..."

for SESSION in $SESSIONS; do
  echo "\n=== Session: $SESSION ==="
  curl -s http://localhost:8000/api/auto-trading/status/$SESSION | jq '{
    status: .status,
    trades: .statistics.total_trades,
    profit: .statistics.total_profit,
    roi: .statistics.roi
  }'
done
```

### Example 3: Create Custom Trading Strategies

```bash
# Aggressive Scalping
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Aggressive Scalping",
    "strategy_type": "scalping",
    "amount_per_trade": 100000,
    "frequency": "1m",
    "min_confidence": 60,
    "auto_stop_loss": -0.5,
    "auto_take_profit": 1.0,
    "max_daily_trades": 50
  }'

# Conservative Swing
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Conservative Swing",
    "strategy_type": "swing",
    "amount_per_trade": 50000,
    "frequency": "4h",
    "min_confidence": 80,
    "auto_stop_loss": -5.0,
    "auto_take_profit": 10.0,
    "max_daily_trades": 2,
    "enabled_coins": ["BTC", "ETH"]
  }'

# Safe Stacking
curl -X POST http://localhost:8000/api/auto-trading/start \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Safe Stacking",
    "strategy_type": "safe",
    "amount_per_trade": 25000,
    "frequency": "1d",
    "min_confidence": 85,
    "auto_stop_loss": -8.0,
    "auto_take_profit": 15.0,
    "max_daily_trades": 1,
    "disabled_coins": ["SHIB", "DOGE", "PEPE"]
  }'
```

---

## Rate Limiting

Currently no rate limiting is implemented. Rate limiting will be added in future releases.

---

## Pagination

Currently no pagination is implemented. The sessions endpoint returns all sessions.

---

## Versioning

Current API version: v1 (not explicitly versioned in URL)

Future versions will use `/api/v2/auto-trading/...`

---

## Error Handling

All errors include a detail message:

```json
{
  "detail": "Error description here"
}
```

Common error patterns:
- **400 Bad Request**: Input validation failed
- **404 Not Found**: Resource doesn't exist
- **500 Server Error**: Unexpected server error

---

## WebSocket (Future)

WebSocket support for real-time updates is planned:
```
ws://localhost:8000/ws/auto-trading/{session_id}
```

---

## Rate Limits (Future)

Future versions will implement:
- 100 requests per minute per IP
- 10 concurrent sessions per user
- Session duration limits

---

## Changelog

### Version 1.0 (Current)
- Initial release
- 6 REST endpoints
- Session management
- Multiple trading strategies
- Risk management features
- Event-driven architecture

### Planned Features
- WebSocket real-time updates
- Database persistence
- User authentication
- Rate limiting
- API key management
- Advanced analytics
- Performance metrics
- Backtest simulation
- Multiple exchange support

---

## Support

For API issues or questions:
1. Check [AUTO_TRADING_QUICK_START.md](AUTO_TRADING_QUICK_START.md)
2. Check [AUTO_TRADING_IMPLEMENTATION.md](AUTO_TRADING_IMPLEMENTATION.md)
3. Run test suite: `python test_auto_trading_api.py`
4. View logs: `data/logs/trading.log`
