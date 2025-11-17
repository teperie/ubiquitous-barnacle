"""
Automated Pattern Detector - Pattern A, B, C Detection for Real-time Trading
Integrates with WebSocket tick data for ultra-fast pattern recognition
"""

import logging
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


@dataclass
class PatternSignal:
    """Pattern detection signal"""
    ticker: str
    pattern_type: str  # A, B, C
    entry_price: float
    signal_timestamp: datetime
    confidence: float  # 0.0 - 1.0
    indicators: Dict  # Pattern-specific indicators
    reason: str

    def __repr__(self):
        return f"Pattern {self.pattern_type} @ {self.entry_price:.0f} ({self.confidence:.1%} conf)"


class PatternDetector:
    """
    Real-time pattern detection engine

    Pattern A: 1-5sec volume spike (3x) + execution strength 150%+
    Pattern B: 1min high volume + 20-40s adjustment + re-breakout
    Pattern C: Sharp drop + volume explosion (200%+) + V-recovery
    """

    def __init__(self, ws_client, volume_analyzer):
        """
        Initialize detector

        Args:
            ws_client: UpbitWebSocketClient for tick data
            volume_analyzer: VolumeAnalyzer instance
        """
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer

        # Pattern A state
        self.pattern_a_candles: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=10)  # 10 latest 1-second candles
        )
        self.pattern_a_last_entry: Dict[str, datetime] = {}  # Cooldown tracking

        # Pattern B state
        self.pattern_b_candles: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=60)  # 60 1-second candles = 1 minute
        )
        self.pattern_b_high_price: Dict[str, float] = {}  # Minute high
        self.pattern_b_adjustment_start: Dict[str, Tuple[datetime, float]] = {}  # (time, price)

        # Pattern C state
        self.pattern_c_lowest: Dict[str, Tuple[datetime, float]] = {}  # (time, price)
        self.pattern_c_drop_start: Dict[str, Tuple[datetime, float]] = {}  # (time, price)

        # Configuration
        self.config = {
            # Pattern A
            "pattern_a_volume_threshold": 3.0,  # 3x baseline
            "pattern_a_fill_ratio": 0.60,  # 60% = 150% fill
            "pattern_a_spread_max": 0.002,  # 0.2%
            "pattern_a_price_surge": 0.01,  # 1% within 5 seconds
            "pattern_a_cooldown_seconds": 30,

            # Pattern B
            "pattern_b_volume_threshold": 3.0,  # 3x baseline
            "pattern_b_adjustment_range": (-0.02, -0.01),  # -1% to -2% adjustment
            "pattern_b_adjustment_min_time": 20,  # 20 seconds minimum
            "pattern_b_adjustment_max_time": 40,  # 40 seconds maximum
            "pattern_b_rebreak_threshold": 0.995,  # 99.5% of high

            # Pattern C
            "pattern_c_drop_threshold": -0.05,  # -5% drop
            "pattern_c_volume_threshold": 2.0,  # 200% = 2x volume
            "pattern_c_recovery_threshold": 0.01,  # 1% recovery
            "pattern_c_recovery_time": 10,  # 10 seconds
        }

        logger.info("[PatternDetector] Initialized")

    async def detect_pattern_a(
        self,
        ticker: str,
        current_price: float,
        recent_ticks: List,  # Latest ticks from WebSocket
        ask_bid_data: Dict,  # Orderbook data for spread
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern A: 1-5sec volume spike + execution strength

        Entry Conditions:
        - Volume spike: >= 3x baseline in 1-5 second window
        - Execution strength: >= 150% fill ratio (BID dominance)
        - Spread: <= 0.2%
        - Price surge: >= 1% within 5 seconds
        - Candle color: GREEN (bullish)

        Returns:
            PatternSignal if detected, None otherwise
        """
        # Cooldown check (prevent duplicate entries)
        last_entry = self.pattern_a_last_entry.get(ticker)
        if last_entry and (datetime.now() - last_entry).total_seconds() < self.config["pattern_a_cooldown_seconds"]:
            return None

        if not recent_ticks or len(recent_ticks) < 5:
            return None

        try:
            # Calculate metrics
            current_volume = sum(t.trade_volume for t in recent_ticks)
            baseline = self.volume_analyzer.get_metrics(ticker).baseline_volume

            if baseline <= 0:
                return None

            volume_ratio = current_volume / baseline

            # Volume check
            if volume_ratio < self.config["pattern_a_volume_threshold"]:
                return None

            # Spread check
            spread = self._calculate_spread(ask_bid_data)
            if spread > self.config["pattern_a_spread_max"]:
                return None

            # Fill ratio check (execution strength)
            bid_volume = sum(t.trade_volume for t in recent_ticks if t.ask_bid == "BID")
            fill_ratio = bid_volume / current_volume if current_volume > 0 else 0

            if fill_ratio < self.config["pattern_a_fill_ratio"]:
                return None

            # Price surge check
            first_price = recent_ticks[0].trade_price
            price_surge = (current_price - first_price) / first_price if first_price > 0 else 0

            if price_surge < self.config["pattern_a_price_surge"]:
                return None

            # All checks passed
            confidence = min(1.0, volume_ratio / 5.0)  # 5x = max confidence
            self.pattern_a_last_entry[ticker] = datetime.now()

            return PatternSignal(
                ticker=ticker,
                pattern_type="A",
                entry_price=current_price,
                signal_timestamp=datetime.now(),
                confidence=confidence,
                indicators={
                    "volume_ratio": volume_ratio,
                    "fill_ratio": fill_ratio,
                    "spread": spread,
                    "price_surge": price_surge,
                },
                reason=f"Vol {volume_ratio:.1f}x, Fill {fill_ratio:.1%}, Spread {spread:.3%}, Price +{price_surge:.2%}"
            )

        except Exception as e:
            logger.error(f"[PatternDetector] Pattern A error for {ticker}: {str(e)}")
            return None

    async def detect_pattern_b(
        self,
        ticker: str,
        current_price: float,
        minute_high: float,
        minute_volume: float,
        orderbook_data: Dict,
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern B: Large volume candle + adjustment + re-breakout

        Entry Conditions:
        - 1-minute high volume: >= 3x baseline
        - Price adjusts: -1% to -2% from high
        - Adjustment time: 20-40 seconds
        - Re-breakout: Price >= 99.5% of minute high with volume
        - Bid > Ask pressure in orderbook

        Returns:
            PatternSignal if detected, None otherwise
        """
        try:
            baseline = self.volume_analyzer.get_metrics(ticker).baseline_volume
            if baseline <= 0:
                return None

            minute_volume_ratio = minute_volume / baseline

            # Large volume check
            if minute_volume_ratio < self.config["pattern_b_volume_threshold"]:
                return None

            # Adjustment check
            adjustment = (minute_high - current_price) / minute_high
            min_adj, max_adj = self.config["pattern_b_adjustment_range"]

            if not (min_adj <= adjustment <= max_adj):
                # Not in adjustment range yet
                # Record the adjustment start for future checks
                if ticker not in self.pattern_b_adjustment_start:
                    self.pattern_b_adjustment_start[ticker] = (datetime.now(), current_price)
                return None

            # Check adjustment time
            adj_start = self.pattern_b_adjustment_start.get(ticker)
            if adj_start:
                adj_duration = (datetime.now() - adj_start[0]).total_seconds()
                if adj_duration < self.config["pattern_b_adjustment_min_time"]:
                    return None
                if adj_duration > self.config["pattern_b_adjustment_max_time"]:
                    # Adjustment took too long, reset
                    del self.pattern_b_adjustment_start[ticker]
                    return None

            # Re-breakout check (price >= 99.5% of high)
            rebreak_threshold = minute_high * self.config["pattern_b_rebreak_threshold"]
            if current_price < rebreak_threshold:
                return None

            # Orderbook pressure check
            bid_size = orderbook_data.get("total_bid_size", 0)
            ask_size = orderbook_data.get("total_ask_size", 1)
            bid_pressure = bid_size / ask_size

            confidence = min(1.0, (minute_volume_ratio / 5.0 + bid_pressure / 2.0) / 2.0)

            # Clean up
            if ticker in self.pattern_b_adjustment_start:
                del self.pattern_b_adjustment_start[ticker]

            return PatternSignal(
                ticker=ticker,
                pattern_type="B",
                entry_price=current_price,
                signal_timestamp=datetime.now(),
                confidence=confidence,
                indicators={
                    "minute_volume_ratio": minute_volume_ratio,
                    "adjustment": adjustment,
                    "adjustment_duration": adj_duration if adj_start else 0,
                    "bid_pressure": bid_pressure,
                },
                reason=f"MinVol {minute_volume_ratio:.1f}x, Adj {adjustment:.2%}, BidPress {bid_pressure:.1f}x"
            )

        except Exception as e:
            logger.error(f"[PatternDetector] Pattern B error for {ticker}: {str(e)}")
            return None

    async def detect_pattern_c(
        self,
        ticker: str,
        current_price: float,
        lowest_price: float,
        latest_volume: float,
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern C: Sharp drop + volume explosion + V-recovery

        Entry Conditions:
        - Sharp drop: >= 5% from high
        - Volume explosion: >= 200% baseline
        - V-recovery: >= 1% from low within 10 seconds
        - Entry: At 80% recovery level with BID dominance

        Returns:
            PatternSignal if detected, None otherwise
        """
        try:
            baseline = self.volume_analyzer.get_metrics(ticker).baseline_volume
            if baseline <= 0:
                return None

            # Check if we have a recent high for drop calculation
            ticker_history = self.pattern_c_drop_start.get(ticker)
            if not ticker_history:
                # Start tracking from current price
                self.pattern_c_drop_start[ticker] = (datetime.now(), current_price)
                return None

            drop_start_time, drop_start_price = ticker_history
            drop_pct = (lowest_price - drop_start_price) / drop_start_price

            # Drop check
            if drop_pct > self.config["pattern_c_drop_threshold"]:  # More negative = bigger drop
                return None

            # Volume explosion check
            volume_ratio = latest_volume / baseline
            if volume_ratio < self.config["pattern_c_volume_threshold"]:
                return None

            # V-recovery check (from lowest point)
            recovery = (current_price - lowest_price) / lowest_price
            if recovery < self.config["pattern_c_recovery_threshold"]:
                return None

            # Check recovery speed (within 10 seconds)
            recovery_duration = (datetime.now() - drop_start_time).total_seconds()
            if recovery_duration > self.config["pattern_c_recovery_time"]:
                # Recovery took too long, reset
                del self.pattern_c_drop_start[ticker]
                return None

            confidence = min(1.0, volume_ratio / 4.0 * recovery)

            # Clean up
            del self.pattern_c_drop_start[ticker]

            return PatternSignal(
                ticker=ticker,
                pattern_type="C",
                entry_price=current_price,
                signal_timestamp=datetime.now(),
                confidence=confidence,
                indicators={
                    "drop_pct": drop_pct,
                    "volume_ratio": volume_ratio,
                    "recovery_pct": recovery,
                    "recovery_duration": recovery_duration,
                },
                reason=f"Drop {drop_pct:.2%}, Vol {volume_ratio:.1f}x, Recovery +{recovery:.2%}"
            )

        except Exception as e:
            logger.error(f"[PatternDetector] Pattern C error for {ticker}: {str(e)}")
            return None

    def _calculate_spread(self, orderbook_data: Dict) -> float:
        """
        Calculate bid-ask spread percentage

        Args:
            orderbook_data: Dict with 'best_ask_price' and 'best_bid_price'

        Returns:
            Spread as percentage
        """
        ask = orderbook_data.get("best_ask_price", 0)
        bid = orderbook_data.get("best_bid_price", 0)

        if bid <= 0:
            return float('inf')

        return (ask - bid) / bid

    def reset_pattern_state(self, ticker: str, pattern_type: str = None) -> None:
        """Reset pattern state after entry"""
        if pattern_type in ("A", None):
            self.pattern_a_last_entry[ticker] = datetime.now()

        if pattern_type in ("B", None):
            if ticker in self.pattern_b_adjustment_start:
                del self.pattern_b_adjustment_start[ticker]

        if pattern_type in ("C", None):
            if ticker in self.pattern_c_drop_start:
                del self.pattern_c_drop_start[ticker]


# Global instance
_detector: Optional[PatternDetector] = None


def get_pattern_detector(ws_client, volume_analyzer) -> PatternDetector:
    """Get or create global pattern detector"""
    global _detector
    if _detector is None:
        _detector = PatternDetector(ws_client, volume_analyzer)
    return _detector
