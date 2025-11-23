"""
WebSocket Automated Trading System
Real-time trading with Pattern A, B, C detection
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque

from backend.utils.config import get_config

logger = logging.getLogger(__name__)


class TradeStatus(Enum):
    """Trade status"""
    PENDING = "PENDING"  # Waiting for entry signal
    ENTERED = "ENTERED"  # Position opened
    TP_HIT = "TP_HIT"  # Take profit hit
    SL_HIT = "SL_HIT"  # Stop loss hit
    TIME_EXIT = "TIME_EXIT"  # Max hold time exceeded
    MANUAL_EXIT = "MANUAL_EXIT"  # Manually closed
    CANCELLED = "CANCELLED"  # Entry cancelled


class OrderType(Enum):
    """Order types"""
    MARKET_BUY = "MARKET_BUY"
    MARKET_SELL = "MARKET_SELL"
    LIMIT_BUY = "LIMIT_BUY"
    LIMIT_SELL = "LIMIT_SELL"


class OrderStatus(Enum):
    """Order status"""
    PENDING = "PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


@dataclass
class Order:
    """Order record"""
    order_id: str
    ticker: str
    order_type: OrderType
    side: str  # BUY or SELL
    price: float
    volume: float
    status: OrderStatus = OrderStatus.PENDING
    filled_volume: float = 0.0
    avg_price: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class Position:
    """Open position record"""
    position_id: str
    ticker: str
    entry_price: float
    entry_amount_krw: float  # KRW invested
    volume: float  # Coin quantity
    entry_time: datetime

    # Exit parameters
    take_profit_price: float
    stop_loss_price: float
    max_hold_time_seconds: int  # 10-40 seconds

    # Pattern info
    pattern_type: str  # A, B, or C
    pattern_confidence: float  # 0.0 - 1.0
    entry_indicators: Dict = field(default_factory=dict)

    # Status tracking
    status: TradeStatus = TradeStatus.PENDING
    exit_reason: Optional[str] = None
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None

    # Performance
    current_price: float = 0.0
    profit_krw: float = 0.0
    profit_pct: float = 0.0
    hold_seconds: float = 0.0

    @property
    def is_active(self) -> bool:
        """Position is open and monitoring"""
        return self.status in [TradeStatus.PENDING, TradeStatus.ENTERED]

    @property
    def is_closed(self) -> bool:
        """Position is closed"""
        return self.status in [
            TradeStatus.TP_HIT, TradeStatus.SL_HIT,
            TradeStatus.TIME_EXIT, TradeStatus.MANUAL_EXIT, TradeStatus.CANCELLED
        ]

    def update_price(self, current_price: float, current_time: datetime) -> None:
        """Update current price and metrics"""
        self.current_price = current_price
        self.hold_seconds = (current_time - self.entry_time).total_seconds()

        if self.entry_price > 0:
            self.profit_krw = (current_price - self.entry_price) * self.volume
            self.profit_pct = ((current_price - self.entry_price) / self.entry_price) * 100

    def should_exit_tp(self) -> bool:
        """Check if take profit is hit"""
        return self.current_price >= self.take_profit_price

    def should_exit_sl(self) -> bool:
        """Check if stop loss is hit"""
        return self.current_price <= self.stop_loss_price

    def should_exit_time(self) -> bool:
        """Check if max hold time exceeded"""
        return self.hold_seconds >= self.max_hold_time_seconds


@dataclass
class AccountState:
    """Real-time account state from WebSocket"""
    available_balance: float = 0.0  # Available KRW
    locked_balance: float = 0.0  # Locked in orders
    total_balance: float = 0.0
    coin_holdings: Dict[str, float] = field(default_factory=dict)  # ticker -> amount

    def update_from_myasset(self, myasset_data: Dict) -> None:
        """Update from myAsset WebSocket data"""
        if not myasset_data or "assets" not in myasset_data:
            return

        # Clear previous coin holdings and rebuild from myAsset
        self.coin_holdings.clear()

        for asset in myasset_data["assets"]:
            currency = asset.get("currency", "")
            balance = asset.get("balance", 0.0)
            locked = asset.get("locked", 0.0)
            total_amount = balance + locked

            if currency == "KRW":
                self.available_balance = balance
                self.locked_balance = locked
                self.total_balance = total_amount
                logger.debug(
                    f"[ACCOUNT_UPDATE] Balance: Available={self.available_balance:,.0f} KRW | "
                    f"Locked={self.locked_balance:,.0f} KRW | Total={self.total_balance:,.0f} KRW"
                )
            else:
                # Store only available balance (balance, not locked) for selling
                # Locked coins are in pending orders and cannot be sold
                if balance > 0:
                    ticker = f"KRW-{currency}"
                    self.coin_holdings[ticker] = balance
                    logger.debug(f"[ACCOUNT_UPDATE] Coin: {ticker}={balance:.6f} (Available, locked={locked:.6f})")

    def get_coin_amount(self, ticker: str) -> float:
        """Get amount of a specific coin from myAsset data"""
        return self.coin_holdings.get(ticker, 0.0)

    def get_all_holdings(self) -> Dict[str, float]:
        """Get all coin holdings"""
        return self.coin_holdings.copy()


class WebSocketAutomatedTrader:
    """Core automated trading engine"""

    def __init__(self, ws_client, upbit_api_client):
        """
        Initialize trader

        Args:
            ws_client: UpbitWebSocketClient instance
            upbit_api_client: Upbit REST API client for order placement
        """
        self.ws_client = ws_client
        self.api_client = upbit_api_client

        # Account state (will be populated from Upbit API)
        self.account = AccountState()

        # Positions
        self.positions: Dict[str, Position] = {}  # position_id -> Position
        self.ticker_positions: Dict[str, List[str]] = defaultdict(list)  # ticker -> [position_ids]

        # Orders
        self.orders: Dict[str, Order] = {}  # order_id -> Order

        # Session tracking
        self.session_id: Optional[str] = None
        self.session_start_time: Optional[datetime] = None
        self.session_entry_count: Dict[str, int] = defaultdict(int)  # ticker -> entry count

        # Configuration (load from config.yaml)
        trading_config = get_config("trading", {})

        # Helper function to ensure list values for tuple conversion
        def ensure_list(value, default):
            """Ensure value is a list (not a single scalar)"""
            if isinstance(value, (list, tuple)):
                return value
            return default

        self.config = {
            "mode": trading_config.get("mode", "simulation"),  # simulation or real
            "position_size_pct": trading_config.get("position_size_pct", 0.35),
            "take_profit_pct": tuple(ensure_list(trading_config.get("take_profit_pct"), [0.005, 0.015])),
            "stop_loss_pct": tuple(ensure_list(trading_config.get("stop_loss_pct"), [-0.007, -0.003])),
            "min_hold_time_seconds": trading_config.get("min_hold_time_seconds", 10),
            "max_hold_time_seconds": trading_config.get("max_hold_time_seconds", 40),
            "max_entries_per_coin": trading_config.get("max_entries_per_coin", 2),
            "trading_window_start": trading_config.get("trading_window_start", 9),
            "trading_window_end": trading_config.get("trading_window_end", 17),
        }

        logger.debug(f"[AutoTrader] Config loaded: take_profit_pct={self.config['take_profit_pct']}, stop_loss_pct={self.config['stop_loss_pct']}")

        # Monitoring
        self.is_running = False
        self.lock = asyncio.Lock()

        logger.info("[AutoTrader] Initialized")

    async def start_session(self, session_id: str, config: Dict = None) -> None:
        """Start automated trading session"""
        async with self.lock:
            self.session_id = session_id
            self.session_start_time = datetime.now()
            self.is_running = True

            if config:
                self.config.update(config)

            logger.info(f"[AutoTrader-{session_id}] Session started")

    async def stop_session(self) -> None:
        """Stop automated trading session"""
        async with self.lock:
            # Close all open positions
            for position_id in list(self.positions.keys()):
                position = self.positions[position_id]
                if position.is_active:
                    await self.exit_position(position_id, "SESSION_ENDED")

            self.is_running = False
            logger.info(f"[AutoTrader-{self.session_id}] Session stopped")

    def can_trade(self) -> bool:
        """Check if trading is allowed (session running + trading hours)"""
        if not self.is_running:
            return False

        current_hour = datetime.now().hour
        if current_hour < self.config["trading_window_start"] or \
           current_hour >= self.config["trading_window_end"]:
            return False

        return True

    def can_enter_ticker(self, ticker: str) -> bool:
        """Check if can enter position for this ticker"""
        entry_count = self.session_entry_count.get(ticker, 0)
        if entry_count >= self.config["max_entries_per_coin"]:
            logger.warning(f"[AutoTrader] {ticker}: Max entries ({self.config['max_entries_per_coin']}) reached")
            return False

        return True

    def calculate_position_size(self) -> float:
        """Calculate position size based on available balance"""
        position_size = self.account.available_balance * self.config["position_size_pct"]

        logger.info(
            f"[POSITION_SIZE] Calculated: {position_size:,.0f} KRW "
            f"(Balance: {self.account.available_balance:,.0f} KRW × {self.config['position_size_pct']*100:.0f}%)"
        )
        return position_size

    def calculate_tp_sl_prices(
        self,
        entry_price: float,
        pattern_type: str = "A"
    ) -> Tuple[float, float]:
        """Calculate take profit and stop loss prices"""
        try:
            tp_min, tp_max = self.config["take_profit_pct"]
            sl_min, sl_max = self.config["stop_loss_pct"]
        except (ValueError, TypeError) as e:
            logger.error(
                f"[AutoTrader] Config error - take_profit_pct={self.config['take_profit_pct']}, "
                f"stop_loss_pct={self.config['stop_loss_pct']}: {e}"
            )
            raise

        # Default to middle of range (can be adjusted per pattern)
        tp_pct = (tp_min + tp_max) / 2  # 1.0%
        sl_pct = (sl_min + sl_max) / 2  # -0.5%

        take_profit = entry_price * (1 + tp_pct)
        stop_loss = entry_price * (1 + sl_pct)

        return take_profit, stop_loss

    async def enter_position(
        self,
        ticker: str,
        pattern_type: str,
        entry_price: float,
        pattern_confidence: float = 0.8,
        entry_indicators: Dict = None
    ) -> Optional[str]:
        """
        Enter new position

        Returns:
            position_id if successful, None if failed
        """
        if not self.can_trade():
            logger.warning("[AutoTrader] Not in trading hours")
            return None

        if not self.can_enter_ticker(ticker):
            logger.warning(f"[AutoTrader] Cannot enter {ticker}: Max entries reached")
            return None

        async with self.lock:
            try:
                # Validate entry_price first
                if not entry_price or entry_price <= 0:
                    logger.error(
                        f"[AutoTrader] Invalid entry price for {ticker}: {entry_price} | "
                        f"Pattern: {pattern_type} | Skipping entry"
                    )
                    return None

                position_size_krw = self.calculate_position_size()

                # Check minimum order amount (Upbit typically requires 5,000 KRW minimum)
                min_order_krw = 5000
                if position_size_krw < min_order_krw:
                    logger.warning(
                        f"[AutoTrader] Position size too small for {ticker}: "
                        f"{position_size_krw:,.0f} KRW < {min_order_krw:,.0f} KRW minimum"
                    )
                    return None

                if position_size_krw <= 0:
                    logger.warning("[AutoTrader] Insufficient balance")
                    return None

                # Calculate expected volume accounting for Upbit trading fee (0.05%)
                # The fee is deducted from the KRW amount before buying coins
                # So actual_coins = (position_size_krw - fee) / entry_price
                trading_fee_pct = get_config("trading", {}).get("trading_fee", 0.0005)  # 0.05%
                position_size_after_fee = position_size_krw * (1 - trading_fee_pct)
                volume = position_size_after_fee / entry_price

                # Validate calculated volume
                if volume <= 0 or volume > 1000000:  # Sanity check - crypto positions shouldn't be > 1M coins
                    logger.error(
                        f"[AutoTrader] Invalid calculated volume for {ticker}: {volume:.6f} | "
                        f"Position size: {position_size_krw:,.0f} KRW | Entry price: {entry_price:.0f} | "
                        f"Skipping entry"
                    )
                    return None

                take_profit, stop_loss = self.calculate_tp_sl_prices(entry_price, pattern_type)

                # Create position record
                position_id = f"POS-{ticker}-{int(datetime.now().timestamp() * 1000)}"
                position = Position(
                    position_id=position_id,
                    ticker=ticker,
                    entry_price=entry_price,
                    entry_amount_krw=position_size_krw,
                    volume=volume,
                    entry_time=datetime.now(),
                    take_profit_price=take_profit,
                    stop_loss_price=stop_loss,
                    max_hold_time_seconds=self.config["max_hold_time_seconds"],
                    pattern_type=pattern_type,
                    pattern_confidence=pattern_confidence,
                    entry_indicators=entry_indicators or {}
                )

                # Place market buy order via REST API
                try:
                    logger.info(
                        f"[ORDER_DETAILS] {ticker} | "
                        f"Size={position_size_krw:,.0f} KRW | Volume={volume:.6f} (after {trading_fee_pct*100:.2f}% fee) | "
                        f"Price={entry_price:,.0f} | Confidence={pattern_confidence:.2f}"
                    )
                    logger.info(
                        f"[ACCOUNT_STATE] Available={self.account.available_balance:,.0f} KRW | "
                        f"Locked={self.account.locked_balance:,.0f} KRW | "
                        f"Total={self.account.total_balance:,.0f} KRW"
                    )

                    # Place buy order (real or simulation mode)
                    if self.config["mode"] == "real":
                        logger.info(f"[MODE] REAL TRADING - Placing actual order")
                        order_result = self.api_client.buy_market_order(ticker, position_size_krw)
                        if order_result:
                            logger.info(f"[BUY] Order placed successfully: {ticker} {position_size_krw:.0f} KRW")
                        else:
                            logger.error(f"[BUY] Order failed for {ticker}: API returned None")
                    else:
                        logger.info(f"[MODE] SIMULATION MODE - Mock order created")
                        # Create mock order for simulation
                        order_result = {
                            "uuid": f"sim-{position_id}",
                            "side": "bid",
                            "state": "done",
                            "trades": [{"amount": volume, "price": entry_price}]
                        }
                        logger.info(f"[BUY] Simulation: {ticker} {position_size_krw:.0f} KRW (Mock order)")

                    if order_result and order_result.get("uuid"):
                        order_uuid = order_result.get("uuid")
                        order_side = order_result.get("side", "unknown")
                        order_state = order_result.get("state", "unknown")
                        order_trades = order_result.get("trades", [])
                        order_trades_count = len(order_trades)

                        # Extract actual filled volume from trades
                        actual_filled_volume = sum([float(t.get("amount", 0)) for t in order_trades])
                        actual_filled_amount = sum([float(t.get("funds", 0)) for t in order_trades])

                        logger.info(
                            f"[BUY_RESPONSE] Order placed: {position_id} | "
                            f"UUID={order_uuid} | State={order_state} | "
                            f"Side={order_side} | Trades={order_trades_count}"
                        )

                        # Log detailed trade data
                        for i, trade in enumerate(order_trades):
                            logger.debug(
                                f"[BUY_TRADE] Trade {i+1}/{order_trades_count}: "
                                f"Amount={trade.get('amount', 0)} | Funds={trade.get('funds', 0)} | Price={trade.get('price', 0)}"
                            )

                        # Update position with actual filled volume
                        if actual_filled_volume > 0:
                            position.volume = actual_filled_volume
                            expected_volume = volume
                            volume_diff = actual_filled_volume - expected_volume
                            logger.info(
                                f"[FILL] Extracted volume from trades: {actual_filled_volume:.6f} coins | "
                                f"Amount paid: {actual_filled_amount:,.0f} KRW | "
                                f"Expected volume (after fee): {expected_volume:.6f} | "
                                f"Difference: {volume_diff:+.6f}"
                            )
                        else:
                            logger.warning(
                                f"[FILL] No volume in trades array! Trades count: {order_trades_count} | "
                                f"Using calculated volume {volume:.6f}"
                            )

                        # Note: Account balance will be updated via myAsset WebSocket in real-time
                        # No need for REST API polling after buy order

                        # Verify actual coin holding and update position volume
                        # First try myAsset data from WebSocket, then fallback to REST API
                        try:
                            actual_holding = self.account.get_coin_amount(ticker)

                            # If not in myAsset yet (WebSocket might not have fired), use REST API
                            if actual_holding <= 0:
                                actual_holding = self.api_client.get_amount(ticker)
                                logger.debug(
                                    f"[VERIFY_HOLDING] {ticker}: Got from REST API (myAsset not updated yet)"
                                )
                            else:
                                logger.debug(
                                    f"[VERIFY_HOLDING] {ticker}: Got from myAsset WebSocket"
                                )

                            logger.info(
                                f"[VERIFY_HOLDING] {ticker}: Position volume={position.volume:.6f} | "
                                f"Actual holding={actual_holding:.6f}"
                            )

                            if actual_holding > 0 and abs(actual_holding - position.volume) > 0.0001:  # Allow small floating point differences
                                diff_pct = abs(actual_holding - position.volume) / position.volume * 100 if position.volume > 0 else 0
                                logger.warning(
                                    f"[VERIFY] {ticker} holding mismatch ({diff_pct:.1f}% difference)! "
                                    f"Position: {position.volume:.6f} | Actual: {actual_holding:.6f}"
                                )
                                # Update to actual holding if it's significantly more than calculated (API filled more)
                                if actual_holding > position.volume:
                                    position.volume = actual_holding
                                    logger.info(f"[VERIFY] Upgraded position volume to actual holding: {actual_holding:.6f}")
                                # Or if calculated is > actual but actual is still > 50% of calculated
                                elif actual_holding > position.volume * 0.5:
                                    position.volume = actual_holding
                                    logger.info(f"[VERIFY] Updated position volume to actual holding: {actual_holding:.6f}")
                                else:
                                    logger.error(
                                        f"[VERIFY] {ticker} - Actual holding too low! Only got {actual_holding:.6f} "
                                        f"instead of {position.volume:.6f}"
                                    )
                            elif actual_holding <= 0:
                                logger.error(
                                    f"[VERIFY] {ticker} - Buy order reported success but no coins received! "
                                    f"Position volume: {position.volume:.6f} | Actual: {actual_holding:.6f}"
                                )
                        except Exception as e:
                            logger.warning(f"[VERIFY] Could not verify actual holding for {ticker}: {str(e)}")

                        position.status = TradeStatus.ENTERED
                        self.positions[position_id] = position
                        self.ticker_positions[ticker].append(position_id)
                        self.session_entry_count[ticker] += 1

                        logger.info(
                            f"[AutoTrader] Entered {ticker} (Pattern {pattern_type}): "
                            f"Entry={entry_price:.0f}, TP={take_profit:.0f}, SL={stop_loss:.0f} | "
                            f"Size={position_size_krw:.0f} KRW | Vol={volume:.6f}"
                        )
                        logger.info(
                            f"[AutoTrader] Position registered: {position_id} | "
                            f"Active positions for {ticker}: {len(self.ticker_positions[ticker])} | "
                            f"Session entries for {ticker}: {self.session_entry_count[ticker]}"
                        )

                        return position_id
                    else:
                        logger.error(
                            f"[AutoTrader] Order failed for {ticker}: No UUID in response | "
                            f"Response: {order_result} | Position ID: {position_id}"
                        )
                        logger.debug(
                            f"[AutoTrader] Failed position details: "
                            f"Size={position_size_krw:.0f} KRW | Price={entry_price:.0f} | "
                            f"Pattern={pattern_type} | Confidence={pattern_confidence:.2f}"
                        )
                        return None

                except Exception as e:
                    logger.error(
                        f"[AutoTrader] Order execution error for {ticker}: {str(e)} | "
                        f"Position ID: {position_id} | Size: {position_size_krw:.0f} KRW",
                        exc_info=True
                    )
                    logger.debug(
                        f"[AutoTrader] Order error details: {type(e).__name__}: {str(e)}"
                    )
                    return None

            except Exception as e:
                logger.error(
                    f"[AutoTrader] Entry error for {ticker}: {type(e).__name__}: {str(e)}",
                    exc_info=True
                )
                return None

    async def exit_position(
        self,
        position_id: str,
        exit_reason: str,
        exit_price: Optional[float] = None
    ) -> bool:
        """
        Exit position

        Args:
            position_id: Position to exit
            exit_reason: Exit reason (TP, SL, TIME_EXIT, MANUAL_EXIT)
            exit_price: Exit price (if None, use market price)

        Returns:
            True if successful
        """
        async with self.lock:
            if position_id not in self.positions:
                logger.warning(f"[AutoTrader] Position {position_id} not found")
                return False

            position = self.positions[position_id]

            try:
                # Sell order (real or simulation mode)
                if self.config["mode"] == "real":
                    # Check actual holdings before selling
                    # First try myAsset data from WebSocket, then fallback to REST API
                    actual_holding = self.account.get_coin_amount(position.ticker)

                    if actual_holding <= 0:
                        # Not in myAsset yet, try REST API
                        actual_holding = self.api_client.get_amount(position.ticker)
                        logger.debug(f"[SELL_CHECK] {position.ticker}: Got from REST API")
                    else:
                        logger.debug(f"[SELL_CHECK] {position.ticker}: Got from myAsset WebSocket")

                    logger.info(
                        f"[SELL_CHECK] {position.ticker} | Position Volume: {position.volume:.6f} | Actual Holding: {actual_holding:.6f}"
                    )

                    if actual_holding <= 0:
                        logger.error(
                            f"[SELL] ABORT - No coins to sell for {position.ticker} | "
                            f"Position Volume: {position.volume:.6f} | Actual: {actual_holding:.6f}"
                        )
                        # Mark position as failed to sell
                        position.exit_time = datetime.now()
                        position.exit_reason = "SELL_FAILED"
                        position.status = TradeStatus.MANUAL_EXIT
                        return False

                    # Use actual holding amount for selling
                    # Account for Upbit trading fee (0.05%) when calculating sellable volume
                    # Fee is deducted from proceeds, so we need to reduce sell volume accordingly
                    trading_fee_pct = get_config("trading", {}).get("trading_fee", 0.0005)  # 0.05%
                    # Adjust volume down by fee percentage to ensure we have enough to cover fees
                    sell_volume = actual_holding * (1 - trading_fee_pct)
                    logger.info(
                        f"[MODE] REAL TRADING - Placing sell order | "
                        f"Ticker={position.ticker} | Sell Volume={sell_volume:.6f} (adjusted for {trading_fee_pct*100:.2f}% fee from {actual_holding:.6f}) | Price={position.current_price:.0f}"
                    )
                    order_result = self.api_client.sell_market_order(position.ticker, sell_volume)
                    if order_result:
                        logger.info(f"[SELL] Order placed successfully: {position.ticker} {sell_volume:.6f} @ {position.current_price:.0f}")
                    else:
                        logger.error(
                            f"[SELL] Order failed for {position.ticker}: API returned None | "
                            f"Position: {position_id} | Position Volume: {position.volume:.6f} | Actual Holding: {actual_holding:.6f} | Entry Price: {position.entry_price:.0f}"
                        )
                else:
                    logger.info(f"[MODE] SIMULATION MODE - Mock sell order created")
                    # Create mock order for simulation
                    order_result = {
                        "uuid": f"sim-sell-{position_id}",
                        "side": "ask",
                        "state": "done",
                        "trades": [{"amount": position.volume, "price": position.current_price or position.entry_price}]
                    }
                    logger.info(f"[SELL] Simulation: {position.ticker} {position.volume:.6f} @ {position.current_price:.0f} (Mock order)")

                if order_result and order_result.get("uuid"):
                    position.exit_time = datetime.now()
                    position.exit_reason = exit_reason
                    # Use provided exit_price, fallback to current price, then entry price
                    position.exit_price = exit_price or position.current_price or position.entry_price

                    # Validate exit price
                    if not position.exit_price or position.exit_price <= 0:
                        logger.error(
                            f"[AutoTrader] Exit price invalid for {position.ticker}: {position.exit_price} | "
                            f"Using entry price {position.entry_price} as fallback"
                        )
                        position.exit_price = position.entry_price

                    # Map exit reason to status
                    if "TP" in exit_reason:
                        position.status = TradeStatus.TP_HIT
                    elif "SL" in exit_reason:
                        position.status = TradeStatus.SL_HIT
                    elif "TIME" in exit_reason:
                        position.status = TradeStatus.TIME_EXIT
                    else:
                        position.status = TradeStatus.MANUAL_EXIT

                    # Calculate final P&L
                    position.profit_krw = (position.exit_price - position.entry_price) * position.volume
                    position.profit_pct = ((position.exit_price - position.entry_price) / position.entry_price) * 100

                    logger.info(
                        f"[AutoTrader] Exited {position.ticker} ({exit_reason}): "
                        f"Entry={position.entry_price:.0f}, Exit={position.exit_price:.0f}, "
                        f"P&L={position.profit_pct:+.2f}%"
                    )

                    # Note: Account balance will be updated via myAsset WebSocket in real-time
                    # No need for REST API polling after sell order

                    # Remove from active positions (closed position)
                    ticker = position.ticker
                    if ticker in self.ticker_positions:
                        self.ticker_positions[ticker] = [
                            pid for pid in self.ticker_positions[ticker] if pid != position_id
                        ]
                        logger.debug(f"[AutoTrader] Removed {position_id} from ticker positions. Remaining: {len(self.ticker_positions[ticker])}")

                    # Keep in self.positions but mark as closed (for analytics)
                    logger.info(f"[AutoTrader] Position {position_id} closed and archived")

                    return True
                else:
                    logger.error(f"[AutoTrader] Exit order failed for {position_id}")
                    return False

            except Exception as e:
                logger.error(f"[AutoTrader] Exit error: {str(e)}")
                return False

    async def monitor_positions(self) -> None:
        """Monitor open positions and trigger exits"""
        while self.is_running:
            try:
                current_time = datetime.now()

                async with self.lock:
                    for position_id in list(self.positions.keys()):
                        position = self.positions[position_id]

                        if not position.is_active:
                            continue

                        # Update price from latest ticker
                        latest_price = self.ws_client.get_latest_price(position.ticker)
                        if latest_price:
                            position.update_price(latest_price, current_time)

                        # Check exit conditions
                        if position.should_exit_tp():
                            await self.exit_position(position_id, "TP_HIT")
                        elif position.should_exit_sl():
                            await self.exit_position(position_id, "SL_HIT")
                        elif position.should_exit_time():
                            await self.exit_position(position_id, "TIME_EXIT")

                await asyncio.sleep(0.1)  # 100ms monitoring interval

            except Exception as e:
                logger.error(f"[AutoTrader] Monitoring error: {str(e)}")
                await asyncio.sleep(1)

    def get_session_stats(self) -> Dict:
        """Get session statistics"""
        total_trades = len([p for p in self.positions.values() if p.is_closed])
        winning_trades = len([p for p in self.positions.values() if p.is_closed and p.profit_pct > 0])
        total_pnl = sum([p.profit_krw for p in self.positions.values() if p.is_closed])

        return {
            "session_id": self.session_id,
            "is_running": self.is_running,
            "total_positions": len(self.positions),
            "open_positions": len([p for p in self.positions.values() if p.is_active]),
            "closed_positions": total_trades,
            "winning_trades": winning_trades,
            "win_rate": (winning_trades / total_trades * 100) if total_trades > 0 else 0,
            "total_pnl_krw": total_pnl,
            "entry_counts": dict(self.session_entry_count),
        }


# Global instance
_trader: Optional[WebSocketAutomatedTrader] = None


def get_automated_trader(ws_client, api_client) -> WebSocketAutomatedTrader:
    """Get or create global trader instance"""
    global _trader
    if _trader is None:
        _trader = WebSocketAutomatedTrader(ws_client, api_client)
    return _trader
