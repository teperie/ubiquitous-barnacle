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

    def update_from_myasset(self, myasset_data: Dict) -> None:
        """Update from myAsset WebSocket data"""
        if not myasset_data or "assets" not in myasset_data:
            return

        for asset in myasset_data["assets"]:
            if asset.get("currency") == "KRW":
                self.available_balance = asset.get("balance", 0.0)
                self.locked_balance = asset.get("locked", 0.0)
                self.total_balance = self.available_balance + self.locked_balance
                break

        # TEST MODE: If balance is 0, set mock balance for testing
        if self.available_balance <= 0:
            self.available_balance = 1_000_000  # Mock 1M KRW for testing
            self.total_balance = self.available_balance + self.locked_balance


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

        # Account state
        self.account = AccountState()
        # TEST MODE: Set mock balance for testing when no API balance available
        self.account.available_balance = 1_000_000  # Mock 1M KRW for testing
        self.account.total_balance = 1_000_000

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
        self.config = {
            "position_size_pct": trading_config.get("position_size_pct", 0.35),
            "take_profit_pct": tuple(trading_config.get("take_profit_pct", [0.005, 0.015])),
            "stop_loss_pct": tuple(trading_config.get("stop_loss_pct", [-0.007, -0.003])),
            "min_hold_time_seconds": trading_config.get("min_hold_time_seconds", 10),
            "max_hold_time_seconds": trading_config.get("max_hold_time_seconds", 40),
            "max_entries_per_coin": trading_config.get("max_entries_per_coin", 2),
            "trading_window_start": trading_config.get("trading_window_start", 9),
            "trading_window_end": trading_config.get("trading_window_end", 17),
        }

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

        logger.debug(f"[AutoTrader] Position size: {position_size:.0f} KRW (balance: {self.account.available_balance:.0f})")
        return position_size

    def calculate_tp_sl_prices(
        self,
        entry_price: float,
        pattern_type: str = "A"
    ) -> Tuple[float, float]:
        """Calculate take profit and stop loss prices"""
        tp_min, tp_max = self.config["take_profit_pct"]
        sl_min, sl_max = self.config["stop_loss_pct"]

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
                position_size_krw = self.calculate_position_size()
                if position_size_krw <= 0:
                    logger.warning("[AutoTrader] Insufficient balance")
                    return None

                volume = position_size_krw / entry_price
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
                    logger.debug(
                        f"[AutoTrader] Placing buy order: {ticker} | "
                        f"Size={position_size_krw:.0f} KRW | Volume={volume:.6f} | "
                        f"Price={entry_price:.0f} | Confidence={pattern_confidence:.2f}"
                    )
                    logger.debug(
                        f"[AutoTrader] Account state before order: "
                        f"Available={self.account.available_balance:.0f} KRW | "
                        f"Locked={self.account.locked_balance:.0f} KRW | "
                        f"Total={self.account.total_balance:.0f} KRW"
                    )

                    # TEST MODE: Comment out actual buy order
                    # order_result = await self.api_client.buy_market_order(ticker, position_size_krw)
                    # For testing, create a mock successful order result
                    order_result = {
                        "uuid": f"mock-{position_id}",
                        "side": "bid",
                        "state": "done",
                        "trades": [{"amount": volume, "price": entry_price}]
                    }
                    logger.debug(f"[AutoTrader] Order result (MOCK): {order_result}")

                    if order_result and order_result.get("uuid"):
                        order_uuid = order_result.get("uuid")
                        order_side = order_result.get("side", "unknown")
                        order_state = order_result.get("state", "unknown")
                        order_trades_count = len(order_result.get("trades", []))

                        logger.debug(
                            f"[AutoTrader] Order placed successfully: {position_id} | "
                            f"UUID={order_uuid} | State={order_state} | "
                            f"Side={order_side} | Trades={order_trades_count}"
                        )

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
                logger.error(f"[AutoTrader] Entry error: {str(e)}")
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
                # Sell at market (if exit_price provided, use limit order instead)
                order_result = await self.api_client.sell_market_order(position.ticker, position.volume)

                if order_result and order_result.get("uuid"):
                    position.exit_time = datetime.now()
                    position.exit_reason = exit_reason
                    position.exit_price = exit_price or position.current_price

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
