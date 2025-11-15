# Volume Surge Scalping Strategy Guide

## Overview

The **Volume Surge Scalping Strategy** is an automated trading strategy designed to identify and exploit high-volume surging cryptocurrencies for short-term profits. This strategy targets coins that experience sudden volume spikes and price momentum, executing quick scalping trades with tight profit targets.

## Strategy Logic

### Buy Conditions (All must be satisfied)

1. **Volume Surge (3x multiplier)**
   - Current volume is 3x or more the average volume
   - Detects sudden interest and liquidity in the coin

2. **Price Momentum (1%+ surge)**
   - Price has risen 1% or more from recent low
   - Indicates upward movement beginning

3. **RSI Momentum (RSI > 50)**
   - Relative Strength Index above 50
   - Shows stronger buying than selling pressure

4. **MACD Positive (MACD > 0)**
   - MACD line above signal line
   - Indicates positive momentum direction

### Sell Conditions

- **Take Profit**: +2% gain from buy price
- **Stop Loss**: -1% loss from buy price
- **Time Limit**: Maximum 2 hours holding period (optional)

## Implementation Details

### Strategy File
- **Location**: `packages/server/backend/strategies/volume_surge_scalping.py`
- **Class**: `VolumeSurgeScalpingStrategy`
- **Inherits from**: `BaseStrategy`

### Key Parameters

```python
{
    "volume_multiplier": 3.0,              # 평균 거래량 대비 배수
    "volume_period": 20,                   # 평균 거래량 계산 기간
    "rsi_period": 14,                      # RSI 계산 기간
    "rsi_momentum_threshold": 50,          # RSI 상승 모멘텀 기준
    "price_surge_percent": 1.0,            # 최소 가격 상승률
    "lookback_period": 60,                 # 최근 저점 확인 기간
    "take_profit_percent": 2.0,            # 익절 수익률
    "stop_loss_percent": -1.0,             # 손절 손실률
    "macd_fast": 12,                       # MACD 빠른 선
    "macd_slow": 26,                       # MACD 느린 선
    "macd_signal": 9                       # MACD 신호선
}
```

## API Usage

### 1. Start Volume Surge Scalping

**Endpoint**: `POST /api/strategies/volume-surge-scalping/start`

**Request Body**:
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

**Parameters**:
- `amount_per_trade` (float): KRW amount per trade (default: 50,000)
- `max_daily_trades` (int): Maximum trades per day (default: 100)
- `take_profit_percent` (float): Profit target % (default: 2.0)
- `stop_loss_percent` (float): Loss limit % (default: -1.0)
- `volume_multiplier` (float): Volume threshold (default: 3.0x)
- `enabled_coins` (list|null): Specific coins to trade (null = all coins)

**Response**:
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

### 2. Check Session Status

**Endpoint**: `GET /api/strategies/volume-surge-scalping/status/{session_id}`

**Response**:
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

### 3. Stop Trading Session

**Endpoint**: `POST /api/strategies/volume-surge-scalping/stop/{session_id}`

**Response**:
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

## Integration with Auto Trading

The strategy is fully integrated with the auto-trading system:

1. **Automatic Coin Detection**: Scans all available coins for volume surge conditions
2. **Real-time Monitoring**: Checks indicators every 1 minute
3. **Position Management**: Automatically closes positions at profit targets or stop loss
4. **Risk Management**: Limits daily trades and enforces max daily loss
5. **Detailed Logging**: Records all trades with entry/exit prices and reasons

## Example Scenarios

### Scenario 1: Basic Usage

```bash
# Start trading with default settings
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/start \
  -H "Content-Type: application/json" \
  -d '{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 2.0,
    "stop_loss_percent": -1.0,
    "volume_multiplier": 3.0
  }'

# Response will return session_id, e.g., "abc123def456"

# Check status
curl -X GET http://localhost:8000/api/strategies/volume-surge-scalping/status/abc123def456

# Stop after 2 hours
curl -X POST http://localhost:8000/api/strategies/volume-surge-scalping/stop/abc123def456
```

### Scenario 2: Aggressive Trading (Higher Risk)

```json
{
    "amount_per_trade": 100000,
    "max_daily_trades": 500,
    "take_profit_percent": 1.5,
    "stop_loss_percent": -0.5,
    "volume_multiplier": 2.0
}
```

**Characteristics**:
- Larger position sizes (100K vs 50K)
- Lower profit target (1.5% vs 2%)
- Tighter stop loss (0.5% vs 1%)
- Lower volume threshold (2x vs 3x)
- More frequent trades

### Scenario 3: Conservative Trading (Lower Risk)

```json
{
    "amount_per_trade": 30000,
    "max_daily_trades": 50,
    "take_profit_percent": 3.0,
    "stop_loss_percent": -1.5,
    "volume_multiplier": 4.0
}
```

**Characteristics**:
- Smaller position sizes (30K vs 50K)
- Higher profit target (3% vs 2%)
- Wider stop loss (1.5% vs 1%)
- Higher volume threshold (4x vs 3x)
- Fewer, higher-confidence trades

### Scenario 4: Specific Coins Only

```json
{
    "amount_per_trade": 50000,
    "max_daily_trades": 100,
    "take_profit_percent": 2.0,
    "stop_loss_percent": -1.0,
    "volume_multiplier": 3.0,
    "enabled_coins": ["KRW-BTC", "KRW-ETH", "KRW-XRP"]
}
```

## Technical Indicators Used

### RSI (Relative Strength Index)
- Period: 14 days
- Momentum threshold: 50
- Interpretation: RSI > 50 indicates buying momentum

### MACD (Moving Average Convergence Divergence)
- Fast EMA: 12 periods
- Slow EMA: 26 periods
- Signal line: 9 periods
- Trigger: MACD > 0 (bullish signal)

### Volume Analysis
- Average period: 20 periods
- Trigger: Current volume > 3x average
- Detects sudden interest spike

### Price Action
- Lookback: 60 periods
- Trigger: Price > recent low + 1%
- Identifies entry opportunities

## Risk Management

### Daily Loss Limit
- Default: -200,000 KRW per day
- Once reached, no new trades until next day
- Prevents cascading losses

### Max Daily Trades
- Default: 100 trades per day
- Prevents over-trading
- Adjustable by configuration

### Position Size Control
- Fixed amount per trade (e.g., 50,000 KRW)
- Diversification limit: 30% per coin
- Prevents concentration risk

### Automatic Exit Strategy
- Take profit: +2% (locks in gains)
- Stop loss: -1% (limits downside)
- Time exit: 2 hours max holding
- Entry signal reversal: Exit if buy conditions no longer met

## Monitoring and Logging

The strategy logs detailed information for each action:

```
[자동매매] Starting Volume Surge Scalping
[시장분석] Analyzing 50 coins...
[매수신호] KRW-BTC - Buy triggered (volume 3.5x, RSI 55, MACD +0.002)
[거래실행] Buying 50 KRW-BTC worth of BTC at 144,750,000 KRW
[모니터링] KRW-BTC position: avg 144,750,000, current 147,125,000 (+1.64%)
[익절신호] KRW-BTC - Take profit hit (+2.05%)
[거래실행] Selling for 147,750,000 KRW (profit: 5,000 KRW)
```

## Performance Optimization

### Recommended Settings for Different Market Conditions

**Bull Market (Trending Up)**
```json
{
    "volume_multiplier": 2.5,
    "rsi_momentum_threshold": 45,
    "take_profit_percent": 2.5
}
```

**Sideways Market (Consolidating)**
```json
{
    "volume_multiplier": 3.5,
    "price_surge_percent": 1.5,
    "take_profit_percent": 1.5
}
```

**Bear Market (Trending Down)**
```json
{
    "volume_multiplier": 4.0,
    "price_surge_percent": 2.0,
    "take_profit_percent": 1.0,
    "stop_loss_percent": -0.5
}
```

## Troubleshooting

### No Trades Executing
1. Check if volume surge conditions are being met in the market
2. Verify enabled_coins configuration
3. Check API keys and authentication
4. Review logs for error messages

### Too Many Losing Trades
1. Increase volume_multiplier (e.g., 4.0)
2. Increase rsi_momentum_threshold (e.g., 55)
3. Decrease max_daily_trades to avoid over-trading
4. Review market conditions - strategy performs better in volatile markets

### Trades Closing Too Quickly
1. Increase take_profit_percent (e.g., 3.0)
2. Increase lookback_period for better entry points
3. Decrease price_surge_percent to be more selective

## Files Modified/Created

### Created Files
- `backend/strategies/volume_surge_scalping.py` - Strategy implementation
- `test_volume_surge_strategy.py` - Comprehensive test suite

### Modified Files
- `backend/strategies/strategy_manager.py` - Registered new strategy
- `backend/web/routes/strategies.py` - Added 3 new API endpoints

## Next Steps

1. **Backtest**: Run historical backtests to validate performance
2. **Paper Trade**: Test with simulated money first
3. **Live Trade**: Start with small amounts and gradually increase
4. **Monitor**: Review performance metrics regularly
5. **Optimize**: Adjust parameters based on results

## Support

For issues or questions:
1. Check the test file: `test_volume_surge_strategy.py`
2. Review logs in the application
3. Consult the [Strategy Architecture Document](../docs/strategy_architecture.md)
