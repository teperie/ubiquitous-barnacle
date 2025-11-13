# Upbit Trading Bot - API Reference

**Version**: 1.0.1
**Base URL**: `http://localhost:8000`
**API Version**: v1
**Authentication**: Bearer Token (if required in future versions)

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [Market Endpoints](#market-endpoints)
4. [Trading Endpoints](#trading-endpoints)
5. [Strategy Endpoints](#strategy-endpoints)
6. [Portfolio Endpoints](#portfolio-endpoints)
7. [Backtest Endpoints](#backtest-endpoints)
8. [Notification Endpoints](#notification-endpoints)
9. [WebSocket Endpoints](#websocket-endpoints)
10. [Error Handling](#error-handling)
11. [Data Types](#data-types)

---

## Overview

The Upbit Trading Bot API provides endpoints for:
- Real-time market data and price monitoring
- Automated trading execution (buy/sell orders)
- Strategy management and configuration
- Portfolio tracking and performance analysis
- Backtesting and strategy validation
- Real-time notifications via WebSocket

### Key Features

- **RESTful API** - Standard HTTP methods (GET, POST, PUT, DELETE)
- **Real-time Updates** - WebSocket support for live data
- **Simulation Mode** - Test strategies without real money
- **Strategy Customization** - Easy to add new trading strategies
- **Data Persistence** - SQLite database for historical records

### API Response Format

All responses are returned in JSON format:

```json
{
  "success": true,
  "data": {},
  "message": "Operation successful",
  "timestamp": "2025-11-08T15:30:00.000Z"
}
```

---

## Authentication

Currently, the API does not require authentication. Future versions may require API tokens.

For secure deployment:
1. Use environment variables for API keys
2. Enable JWT tokens in `.env`
3. Use HTTPS in production

---

## Market Endpoints

### Get Current Price

```http
GET /api/market/current-price/{ticker}
```

Get the current price of a cryptocurrency.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| ticker | string | Yes | Ticker symbol (e.g., "KRW-BTC", "KRW-ETH") |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "ticker": "KRW-BTC",
    "price": 154013000,
    "timestamp": "2025-11-08T15:30:00Z"
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/market/current-price/KRW-BTC
```

---

### Get Tickers

```http
GET /api/market/tickers
```

Get list of available tickers with current prices.

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| limit | integer | 100 | Maximum number of tickers to return |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "tickers": [
      {
        "ticker": "KRW-BTC",
        "price": 154013000,
        "change_percent": 2.45,
        "timestamp": "2025-11-08T15:30:00Z"
      },
      {
        "ticker": "KRW-ETH",
        "price": 3850000,
        "change_percent": 1.23,
        "timestamp": "2025-11-08T15:30:00Z"
      }
    ],
    "count": 2
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/market/tickers?limit=10"
```

---

### Get OHLCV Data

```http
GET /api/market/ohlcv/{ticker}
```

Get historical OHLCV (Open, High, Low, Close, Volume) candlestick data.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| ticker | string | Yes | Ticker symbol (e.g., "KRW-BTC") |

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| interval | string | "day" | Candlestick interval: "minute", "minute3", "minute5", "minute15", "minute30", "minute60", "day", "week", "month" |
| count | integer | 100 | Number of candles to return |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "ticker": "KRW-BTC",
    "interval": "day",
    "candles": [
      {
        "open": 153000000,
        "high": 155000000,
        "low": 152000000,
        "close": 154013000,
        "volume": 2500.0,
        "timestamp": "2025-11-08T00:00:00Z"
      }
    ]
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/market/ohlcv/KRW-BTC?interval=day&count=50"
```

---

## Trading Endpoints

### Execute Buy Order

```http
POST /api/trading/buy
```

Execute a market buy order.

**Request Body:**
```json
{
  "ticker": "KRW-BTC",
  "amount": 10000,
  "strategy_name": "scalping_KRW-BTC",
  "order_type": "market"
}
```

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| ticker | string | Yes | Ticker to buy (e.g., "KRW-BTC") |
| amount | float | Yes | Amount in KRW to spend |
| strategy_name | string | No | Name of strategy executing this trade |
| order_type | string | No | Order type: "market" (default) or "limit" |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "order_id": "uuid-1234",
    "ticker": "KRW-BTC",
    "side": "buy",
    "price": 154013000,
    "quantity": 0.0649,
    "amount": 10000,
    "status": "completed",
    "timestamp": "2025-11-08T15:30:00Z"
  }
}
```

**Errors:**
- `400 Bad Request` - Invalid parameters
- `409 Conflict` - Insufficient balance in simulation mode
- `500 Internal Server Error` - Trading engine error

**Example:**
```bash
curl -X POST http://localhost:8000/api/trading/buy \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "KRW-BTC",
    "amount": 10000,
    "strategy_name": "scalping_KRW-BTC"
  }'
```

---

### Execute Sell Order

```http
POST /api/trading/sell
```

Execute a market sell order.

**Request Body:**
```json
{
  "ticker": "KRW-BTC",
  "strategy_name": "scalping_KRW-BTC"
}
```

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| ticker | string | Yes | Ticker to sell |
| quantity | float | No | Quantity to sell (default: sell all) |
| strategy_name | string | No | Name of strategy executing this trade |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "order_id": "uuid-5678",
    "ticker": "KRW-BTC",
    "side": "sell",
    "price": 156100000,
    "quantity": 0.0649,
    "amount": 10131500,
    "status": "completed",
    "profit": 2300000,
    "profit_percent": 23.0,
    "timestamp": "2025-11-08T15:32:00Z"
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/trading/sell \
  -H "Content-Type: application/json" \
  -d '{
    "ticker": "KRW-BTC",
    "strategy_name": "scalping_KRW-BTC"
  }'
```

---

### Get Trade History

```http
GET /api/trading/trades
```

Get historical trade records.

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| ticker | string | None | Filter by ticker |
| strategy | string | None | Filter by strategy name |
| limit | integer | 50 | Maximum number of trades to return |
| offset | integer | 0 | Pagination offset |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "trades": [
      {
        "id": "trade-001",
        "ticker": "KRW-BTC",
        "side": "buy",
        "price": 154013000,
        "quantity": 0.0649,
        "amount": 10000,
        "strategy": "scalping_KRW-BTC",
        "status": "completed",
        "timestamp": "2025-11-08T15:31:00Z"
      }
    ],
    "count": 1,
    "total": 1
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/trading/trades?ticker=KRW-BTC&limit=10"
```

---

### Get Account Balance

```http
GET /api/trading/balance
```

Get current account balance and holdings.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "krw": 990000.0,
    "btc": 0.0649,
    "eth": 0,
    "total_assets_krw": 1000000.0,
    "timestamp": "2025-11-08T15:30:00Z"
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/trading/balance
```

---

## Strategy Endpoints

### List All Strategies

```http
GET /api/strategies/
```

Get list of available strategies.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "strategies": [
      {
        "name": "Scalping Strategy",
        "key": "scalping",
        "description": "High-frequency trading strategy",
        "active": true,
        "parameters": {
          "rsi_period": 14,
          "rsi_oversold": 30,
          "volume_multiplier": 1.5
        }
      }
    ],
    "count": 8
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/strategies/
```

---

### Create Strategy Instance

```http
POST /api/strategies/create
```

Create a new strategy instance for trading.

**Request Body:**
```json
{
  "strategy_key": "scalping",
  "ticker": "KRW-BTC",
  "params": {
    "rsi_period": 14,
    "rsi_oversold": 30,
    "volume_multiplier": 1.5,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.5
  }
}
```

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| strategy_key | string | Yes | Strategy type (e.g., "scalping", "trend_following") |
| ticker | string | Yes | Target ticker (e.g., "KRW-BTC") |
| params | object | No | Custom parameters for the strategy |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "name": "Scalping Strategy",
    "ticker": "KRW-BTC",
    "params": {
      "rsi_period": 14,
      "rsi_oversold": 30,
      "volume_multiplier": 1.5,
      "take_profit_percent": 1.5,
      "stop_loss_percent": -0.5
    },
    "last_signal": "hold",
    "last_check_time": null,
    "indicators": {}
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/strategies/create \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_key": "scalping",
    "ticker": "KRW-BTC",
    "params": {}
  }'
```

---

### Check Strategy Signal

```http
GET /api/strategies/{strategy_name}/signal
```

Check the current trading signal from a strategy.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| strategy_name | string | Yes | Strategy instance name (e.g., "scalping_KRW-BTC") |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "strategy": "scalping_KRW-BTC",
    "ticker": "KRW-BTC",
    "signal": "buy",
    "reason": "RSI oversold + Volume spike",
    "confidence": 0.85,
    "indicators": {
      "rsi": 28.5,
      "volume": 2500.0,
      "volume_avg": 1925.0,
      "current_price": 153800000.0,
      "recent_low": 146679000.0,
      "recent_high": 168401000.0
    },
    "timestamp": "2025-11-08T15:31:00Z"
  }
}
```

**Signal Types:**
- `buy` - Buy signal detected
- `sell` - Sell signal detected
- `hold` - No action needed

**Example:**
```bash
curl http://localhost:8000/api/strategies/scalping_KRW-BTC/signal
```

---

### Update Strategy Parameters

```http
PUT /api/strategies/{strategy_name}
```

Update parameters of an existing strategy.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| strategy_name | string | Yes | Strategy instance name |

**Request Body:**
```json
{
  "params": {
    "rsi_period": 14,
    "take_profit_percent": 2.0
  }
}
```

**Response (200):**
```json
{
  "success": true,
  "data": {
    "name": "Scalping Strategy",
    "ticker": "KRW-BTC",
    "params": {
      "rsi_period": 14,
      "take_profit_percent": 2.0
    }
  }
}
```

**Example:**
```bash
curl -X PUT http://localhost:8000/api/strategies/scalping_KRW-BTC \
  -H "Content-Type: application/json" \
  -d '{"params": {"take_profit_percent": 2.0}}'
```

---

### Delete Strategy

```http
DELETE /api/strategies/{strategy_name}
```

Remove a strategy instance.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| strategy_name | string | Yes | Strategy instance name |

**Response (200):**
```json
{
  "success": true,
  "message": "Strategy deleted successfully"
}
```

**Example:**
```bash
curl -X DELETE http://localhost:8000/api/strategies/scalping_KRW-BTC
```

---

## Portfolio Endpoints

### Get Portfolio Status

```http
GET /api/portfolio/status
```

Get current portfolio information and asset allocation.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "total_asset": 1000000.0,
    "krw_balance": 990000.0,
    "holdings": [
      {
        "ticker": "KRW-BTC",
        "quantity": 0.0649,
        "avg_buy_price": 154013000.0,
        "current_price": 156100000.0,
        "current_value": 10131500.0,
        "unrealized_profit": 2300000.0,
        "unrealized_profit_percent": 23.0
      }
    ],
    "timestamp": "2025-11-08T15:30:00Z"
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/portfolio/status
```

---

### Get Portfolio Performance

```http
GET /api/portfolio/performance
```

Get performance summary and metrics.

**Response (200):**
```json
{
  "success": true,
  "data": {
    "total_return": 2300000.0,
    "total_return_percent": 0.23,
    "win_rate": 75.0,
    "loss_rate": 25.0,
    "max_drawdown": -0.05,
    "sharpe_ratio": 1.2,
    "num_trades": 4,
    "num_wins": 3,
    "num_losses": 1
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/portfolio/performance
```

---

### Get Portfolio History

```http
GET /api/portfolio/history
```

Get portfolio snapshots over time.

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| limit | integer | 100 | Maximum snapshots to return |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "snapshots": [
      {
        "timestamp": "2025-11-08T15:00:00Z",
        "total_asset": 1000000.0,
        "krw_balance": 990000.0,
        "holdings": []
      }
    ]
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/portfolio/history?limit=30"
```

---

## Backtest Endpoints

### Run Backtest

```http
POST /api/backtest/run
```

Run a backtest simulation with historical data.

**Request Body:**
```json
{
  "strategy_name": "scalping_KRW-BTC",
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "initial_capital": 1000000
}
```

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| strategy_name | string | Yes | Strategy to backtest |
| start_date | string | Yes | Start date (YYYY-MM-DD) |
| end_date | string | Yes | End date (YYYY-MM-DD) |
| initial_capital | float | No | Starting capital (default: 1,000,000 KRW) |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "backtest_id": "backtest-123",
    "strategy": "scalping_KRW-BTC",
    "period": "2024-01-01 to 2024-12-31",
    "initial_capital": 1000000.0,
    "final_capital": 1230000.0,
    "total_return": 230000.0,
    "total_return_percent": 23.0,
    "win_rate": 68.0,
    "loss_rate": 32.0,
    "num_trades": 45,
    "num_wins": 30,
    "num_losses": 15,
    "max_drawdown": -0.15,
    "sharpe_ratio": 1.45,
    "equity_curve": [...]
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/backtest/run \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_name": "scalping_KRW-BTC",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }'
```

---

### Get Backtest Results

```http
GET /api/backtest/results/{backtest_id}
```

Get results of a specific backtest.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| backtest_id | string | Yes | Backtest ID from run response |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "backtest_id": "backtest-123",
    "strategy": "scalping_KRW-BTC",
    "total_return_percent": 23.0,
    "sharpe_ratio": 1.45,
    "max_drawdown": -0.15,
    "trades": [...]
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/backtest/results/backtest-123
```

---

### Get Backtest History

```http
GET /api/backtest/history
```

Get all backtests performed.

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| strategy | string | None | Filter by strategy name |
| limit | integer | 50 | Maximum results to return |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "backtests": [
      {
        "backtest_id": "backtest-123",
        "strategy": "scalping_KRW-BTC",
        "date": "2025-11-08",
        "total_return_percent": 23.0,
        "sharpe_ratio": 1.45
      }
    ],
    "count": 1
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/backtest/history?limit=10"
```

---

## Notification Endpoints

### Get Notifications

```http
GET /api/notifications
```

Get alert and notification history.

**Query Parameters:**
| Name | Type | Default | Description |
|------|------|---------|-------------|
| limit | integer | 50 | Maximum notifications to return |
| unread | boolean | false | Filter to unread only |

**Response (200):**
```json
{
  "success": true,
  "data": {
    "notifications": [
      {
        "id": "notif-001",
        "type": "trade_executed",
        "title": "Buy Order Executed",
        "message": "Successfully bought 0.0649 BTC at 154,013,000 KRW",
        "read": false,
        "timestamp": "2025-11-08T15:31:00Z"
      }
    ],
    "count": 1,
    "unread_count": 1
  }
}
```

**Example:**
```bash
curl "http://localhost:8000/api/notifications?limit=10&unread=true"
```

---

### Mark Notification as Read

```http
POST /api/notifications/{notification_id}/read
```

Mark a specific notification as read.

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| notification_id | string | Yes | Notification ID |

**Response (200):**
```json
{
  "success": true,
  "message": "Notification marked as read"
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/notifications/notif-001/read
```

---

### Clear Notifications

```http
DELETE /api/notifications
```

Clear all notifications.

**Response (200):**
```json
{
  "success": true,
  "message": "All notifications cleared"
}
```

**Example:**
```bash
curl -X DELETE http://localhost:8000/api/notifications
```

---

## WebSocket Endpoints

### Real-time Updates Connection

```
ws://localhost:8000/api/ws
```

Connect to WebSocket for real-time updates.

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws');

ws.onopen = () => {
  console.log('Connected');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Received:', data);
};
```

**Message Types:**

#### Heartbeat
Server sends every 30 seconds to keep connection alive:
```json
{
  "type": "heartbeat",
  "message": "Connection alive"
}
```

#### Price Update
```json
{
  "type": "price_update",
  "ticker": "KRW-BTC",
  "price": 154013000,
  "timestamp": "2025-11-08T15:30:00Z"
}
```

#### Trade Executed
```json
{
  "type": "trade_executed",
  "side": "buy",
  "ticker": "KRW-BTC",
  "price": 154013000,
  "quantity": 0.0649,
  "timestamp": "2025-11-08T15:31:00Z"
}
```

#### Strategy Signal
```json
{
  "type": "strategy_signal",
  "strategy": "scalping_KRW-BTC",
  "signal": "buy",
  "reason": "RSI oversold + Volume spike",
  "timestamp": "2025-11-08T15:31:00Z"
}
```

#### Notification
```json
{
  "type": "notification",
  "title": "Buy Order Executed",
  "message": "Successfully bought 0.0649 BTC",
  "timestamp": "2025-11-08T15:31:00Z"
}
```

---

## Error Handling

All errors are returned in a consistent format:

```json
{
  "success": false,
  "error": {
    "code": "INSUFFICIENT_BALANCE",
    "message": "Insufficient balance for this trade",
    "details": {}
  },
  "timestamp": "2025-11-08T15:30:00Z"
}
```

### HTTP Status Codes

| Status | Meaning | Example |
|--------|---------|---------|
| 200 | OK | Request successful |
| 400 | Bad Request | Invalid parameters |
| 404 | Not Found | Strategy not found |
| 409 | Conflict | Insufficient balance |
| 500 | Server Error | Internal error |

### Common Error Codes

| Code | Message | Resolution |
|------|---------|-----------|
| `INVALID_TICKER` | Ticker not found | Check ticker format |
| `INSUFFICIENT_BALANCE` | Not enough KRW to buy | Ensure account has sufficient balance |
| `STRATEGY_NOT_FOUND` | Strategy does not exist | Create strategy first |
| `INVALID_AMOUNT` | Amount must be positive | Use amount > 0 |
| `TRADING_ERROR` | Error during trade execution | Check logs for details |

---

## Data Types

### Ticker
- Format: "KRW-{COIN_CODE}"
- Examples: "KRW-BTC", "KRW-ETH", "KRW-XRP"

### Price
- Type: Number (float)
- Unit: KRW (Korean Won)

### Quantity
- Type: Number (float)
- Unit: Coin amount

### Timestamp
- Format: ISO 8601 (e.g., "2025-11-08T15:30:00Z")
- Timezone: UTC

### Strategy Parameters

Common parameters across strategies:
```json
{
  "rsi_period": 14,
  "rsi_oversold": 30,
  "volume_multiplier": 1.5,
  "take_profit_percent": 1.5,
  "stop_loss_percent": -0.5
}
```

---

## Rate Limiting

Currently, no rate limiting is implemented. For production use, implement:
- 100 requests per minute per IP
- WebSocket connection limit: 10 per IP

---

## CORS

The API supports CORS requests from any origin during development:

```
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS
Access-Control-Allow-Headers: Content-Type, Authorization
```

For production, restrict to known origins.

---

## Version History

### v1.0.1 (Current)
- Added WebSocket heartbeat mechanism
- Improved connection stability
- Complete API documentation

### v1.0.0
- Initial release
- Basic trading endpoints
- Strategy management
- Portfolio tracking

---

## Quick Start Examples

### 1. Get Current Price
```bash
curl http://localhost:8000/api/market/current-price/KRW-BTC
```

### 2. Create Strategy
```bash
curl -X POST http://localhost:8000/api/strategies/create \
  -H "Content-Type: application/json" \
  -d '{"strategy_key":"scalping","ticker":"KRW-BTC"}'
```

### 3. Check Signal
```bash
curl http://localhost:8000/api/strategies/scalping_KRW-BTC/signal
```

### 4. Execute Buy
```bash
curl -X POST http://localhost:8000/api/trading/buy \
  -H "Content-Type: application/json" \
  -d '{"ticker":"KRW-BTC","amount":10000,"strategy_name":"scalping_KRW-BTC"}'
```

### 5. Check Balance
```bash
curl http://localhost:8000/api/trading/balance
```

---

## Support

For issues or questions:
1. Check logs: `data/logs/trading.log`
2. Review FastAPI docs: http://localhost:8000/docs
3. See main README: [README.md](../README.md)

---

**Last Updated**: 2025-11-08
**License**: MIT
