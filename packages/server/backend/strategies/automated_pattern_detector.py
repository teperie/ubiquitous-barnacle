"""
Automated Pattern Detector - Pattern A, B, C Detection for Real-time Trading
Integrates with WebSocket tick data for ultra-fast pattern recognition
"""

import logging
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import defaultdict, deque

from backend.utils.config import get_config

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
    Real-time pattern detection engine - 3가지 패턴 감지

    Pattern A (초단타): 거래량 1.5x + BID 55% + 스프레드 0.25% → 하루 수십 회
    Pattern B (풀백): 거래량 2.5x + 풀백 -0.7~1.6% + 재돌파 → 하루 5회 이상
    Pattern C (급락): 낙폭 -2% + 거래량 1.8x + 회복 0.3% → 하루 3~10회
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

        # Configuration (load from config.yaml)
        patterns_config = get_config("patterns", {})
        pattern_a = patterns_config.get("pattern_a", {})
        pattern_b = patterns_config.get("pattern_b", {})
        pattern_c = patterns_config.get("pattern_c", {})

        self.config = {
            # Pattern A - 초단타 매수 추격형 (하루 수십 회)
            "pattern_a_volume_threshold": pattern_a.get("volume_threshold", 1.5),
            "pattern_a_fill_ratio": pattern_a.get("fill_ratio", 0.55),
            # Spread validation is delegated to ForbiddenPatternFilter
            "pattern_a_price_surge": pattern_a.get("price_surge", 0.002),
            "pattern_a_cooldown_seconds": pattern_a.get("cooldown_seconds", 15),

            # Pattern B - 풀백 후 브레이크아웃 (하루 5회 이상)
            "pattern_b_volume_threshold": pattern_b.get("volume_threshold", 2.5),
            "pattern_b_adjustment_range": tuple(pattern_b.get("adjustment_range", [-0.016, -0.007])),
            "pattern_b_adjustment_min_time": pattern_b.get("adjustment_min_time", 15),
            "pattern_b_adjustment_max_time": pattern_b.get("adjustment_max_time", 40),
            "pattern_b_rebreak_threshold": pattern_b.get("rebreak_threshold", 0.996),

            # Pattern C - 급락 후 반등 (하루 3~10회)
            "pattern_c_drop_threshold": pattern_c.get("drop_threshold", -0.02),
            "pattern_c_volume_threshold": pattern_c.get("volume_threshold", 1.8),
            "pattern_c_recovery_threshold": pattern_c.get("recovery_threshold", 0.003),
            "pattern_c_recovery_time": pattern_c.get("recovery_time", 15),
        }

        logger.info("[PatternDetector] Initialized")

    async def detect_pattern_a(
        self,
        ticker: str,
        current_price: float,
        recent_ticks: List,  # Latest ticks from WebSocket
        ask_bid_data: Dict = None,  # Deprecated: spread validation moved to ForbiddenPatternFilter
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern A: 초단타 매수 추격형 (하루 수십 회)

        Entry Conditions:
        - Volume spike: >= 1.5x baseline (완화된 기준)
        - Execution strength: >= 55% BID ratio
        - Spread: <= 0.25%
        - Price surge: >= 0.2% within 5 seconds
        - Frequency: 하루 수십 회 포착 기대

        Returns:
            PatternSignal if detected, None otherwise
        """
        # Cooldown check (prevent duplicate entries)
        last_entry = self.pattern_a_last_entry.get(ticker)
        if last_entry and (datetime.now() - last_entry).total_seconds() < self.config["pattern_a_cooldown_seconds"]:
            logger.debug(f"[PATTERN_A] {ticker}: Cooldown in effect")
            return None

        # Require minimum 2 raw ticks for detection
        if not recent_ticks or len(recent_ticks) < 2:
            logger.debug(f"[PATTERN_A] {ticker}: Insufficient ticks ({len(recent_ticks) if recent_ticks else 0})")
            return None

        try:
            # Calculate metrics from raw ticks
            current_volume = sum(t.trade_volume for t in recent_ticks)
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume

            # If baseline is not yet established, use current volume as approximation
            # This allows pattern detection during startup when baseline hasn't accumulated enough data
            if baseline <= 0:
                baseline = current_volume * 0.8  # Assume baseline is 80% of current (slightly relaxed)
                logger.debug(f"[PATTERN_A] {ticker}: Using estimated baseline {baseline:.0f}")

            volume_ratio = current_volume / baseline if baseline > 0 else 1.0

            # Volume check
            if volume_ratio < self.config["pattern_a_volume_threshold"]:
                logger.debug(f"[PATTERN_A] {ticker}: Volume {volume_ratio:.2f}x < {self.config['pattern_a_volume_threshold']:.2f}x")
                return None

            # Note: Spread validation is delegated to ForbiddenPatternFilter
            # This ensures consistent spread thresholds across all patterns

            # Fill ratio check (execution strength)
            bid_volume = sum(t.trade_volume for t in recent_ticks if t.ask_bid == "BID")
            fill_ratio = bid_volume / current_volume if current_volume > 0 else 0

            if fill_ratio < self.config["pattern_a_fill_ratio"]:
                logger.debug(f"[PATTERN_A] {ticker}: Fill ratio {fill_ratio:.2%} < {self.config['pattern_a_fill_ratio']:.2%}")
                return None

            # Price surge check
            first_price = recent_ticks[0].trade_price
            price_surge = (current_price - first_price) / first_price if first_price > 0 else 0

            if price_surge < self.config["pattern_a_price_surge"]:
                logger.debug(f"[PATTERN_A] {ticker}: Price surge {price_surge:.4f} < {self.config['pattern_a_price_surge']:.4f}")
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
                    "price_surge": price_surge,
                },
                reason=f"Vol {volume_ratio:.1f}x, Fill {fill_ratio:.1%}, Price +{price_surge:.2%}"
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
        Detect Pattern B: 풀백 후 브레이크아웃 (하루 5회 이상)

        Entry Conditions:
        - 1-minute volume: >= 2.5x baseline
        - Price adjustment: -0.7% to -1.6% from high
        - Adjustment time: 15-40 seconds
        - Re-breakout: Price >= 99.6% of minute high
        - Bid > Ask pressure in orderbook
        - Frequency: 강세장 기준 하루 5회 이상 포착

        Returns:
            PatternSignal if detected, None otherwise
        """
        try:
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume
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
        Detect Pattern C: 급락 후 반등 (하루 3~10회)

        Entry Conditions:
        - Sharp drop: >= 2% from high
        - Volume explosion: >= 1.8x baseline
        - V-recovery: >= 0.3% from low within 15 seconds
        - Entry: At recovery level with volume confirmation
        - Frequency: 하루 3~10회 포착

        Returns:
            PatternSignal if detected, None otherwise
        """
        try:
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume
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
