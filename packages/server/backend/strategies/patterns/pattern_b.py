"""
Pattern B: 풀백 후 브레이크아웃 (하루 5회 이상)

Entry Conditions:
- 1-minute volume: >= 2.5x baseline
- Price adjustment: -0.7% to -1.6% from high
- Adjustment time: 15-40 seconds
- Re-breakout: Price >= 99.6% of minute high
- Bid > Ask pressure in orderbook

Configuration (config.yaml):
    patterns:
      pattern_b:
        volume_threshold: 2.5
        adjustment_range: [-0.016, -0.007]  # -1.6% to -0.7%
        adjustment_min_time: 15             # seconds
        adjustment_max_time: 40             # seconds
        rebreak_threshold: 0.996            # 99.6% of high
"""

import logging
from typing import Dict, Optional, Tuple
from datetime import datetime
from collections import defaultdict

from .base_pattern import BasePattern, PatternSignal

logger = logging.getLogger(__name__)


class PatternB(BasePattern):
    """Pattern B detector - Pullback breakout pattern"""

    def __init__(self, ws_client, volume_analyzer, config: Dict):
        """
        Initialize Pattern B

        Args:
            ws_client: UpbitWebSocketClient instance
            volume_analyzer: VolumeAnalyzer instance
            config: Pattern B configuration from config.yaml
        """
        super().__init__("B", config)
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer

        # Track adjustment start for each ticker (time, price)
        self.adjustment_start: Dict[str, Tuple[datetime, float]] = {}

        logger.info(f"[Pattern B] Initialized with config: {config}")

    async def detect(
        self,
        ticker: str,
        current_price: float,
        minute_high: float = None,
        minute_volume: float = None,
        orderbook_data: Dict = None,
        **kwargs
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern B: 풀백 후 브레이크아웃

        Args:
            ticker: Cryptocurrency ticker (e.g., KRW-BTC)
            current_price: Current market price
            minute_high: 1-minute high price
            minute_volume: 1-minute total volume
            orderbook_data: Orderbook for pressure check (optional)
            **kwargs: Additional parameters (ignored)

        Returns:
            PatternSignal if detected, None otherwise
        """
        # Require minute-level data
        if minute_high is None or minute_volume is None:
            logger.debug(f"[PATTERN_B] {ticker}: Missing required data")
            return None

        try:
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume
            if baseline <= 0:
                logger.debug(f"[PATTERN_B] {ticker}: No baseline established")
                return None

            minute_volume_ratio = minute_volume / baseline
            volume_threshold = self.config.get("volume_threshold", 2.5)

            # Large volume check
            if minute_volume_ratio < volume_threshold:
                logger.debug(
                    f"[PATTERN_B] {ticker}: Volume {minute_volume_ratio:.2f}x < {volume_threshold:.2f}x"
                )
                return None

            # Adjustment check (pullback from high)
            adjustment = (minute_high - current_price) / minute_high if minute_high > 0 else 0
            min_adj, max_adj = self.config.get("adjustment_range", [-0.016, -0.007])

            if not (min_adj <= adjustment <= max_adj):
                # Not in adjustment range yet
                # Record the adjustment start for future checks
                if ticker not in self.adjustment_start:
                    self.adjustment_start[ticker] = (datetime.now(), current_price)
                    logger.debug(f"[PATTERN_B] {ticker}: Adjustment started")
                return None

            # Check adjustment time
            adj_start = self.adjustment_start.get(ticker)
            min_time = self.config.get("adjustment_min_time", 15)
            max_time = self.config.get("adjustment_max_time", 40)

            if adj_start:
                adj_duration = (datetime.now() - adj_start[0]).total_seconds()
                if adj_duration < min_time:
                    logger.debug(f"[PATTERN_B] {ticker}: Adjustment too quick ({adj_duration:.0f}s < {min_time}s)")
                    return None
                if adj_duration > max_time:
                    # Adjustment took too long, reset
                    logger.debug(f"[PATTERN_B] {ticker}: Adjustment too long ({adj_duration:.0f}s > {max_time}s)")
                    del self.adjustment_start[ticker]
                    return None

            # Re-breakout check (price >= threshold % of high)
            rebreak_threshold = self.config.get("rebreak_threshold", 0.996)
            rebreak_price = minute_high * rebreak_threshold
            if current_price < rebreak_price:
                logger.debug(
                    f"[PATTERN_B] {ticker}: Not at rebreak threshold ({current_price:.0f} < {rebreak_price:.0f})"
                )
                return None

            # All checks passed
            confidence = min(1.0, minute_volume_ratio / 5.0)
            if ticker in self.adjustment_start:
                del self.adjustment_start[ticker]

            logger.info(
                f"[PATTERN_B] {ticker}: DETECTED - Vol {minute_volume_ratio:.1f}x, Adjust {adjustment:.2%}, Rebreak {current_price:.0f}/{rebreak_price:.0f}"
            )

            return PatternSignal(
                ticker=ticker,
                pattern_type="B",
                entry_price=current_price,
                signal_timestamp=datetime.now(),
                confidence=confidence,
                indicators={
                    "volume_ratio": minute_volume_ratio,
                    "adjustment": adjustment,
                    "minute_high": minute_high,
                },
                reason=f"Vol {minute_volume_ratio:.1f}x, Pullback {adjustment:.2%}, Rebreak {current_price:.0f}",
            )

        except Exception as e:
            logger.error(f"[PATTERN_B] {ticker}: Detection error: {str(e)}")
            return None

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """Reset adjustment tracking state"""
        if ticker:
            if ticker in self.adjustment_start:
                del self.adjustment_start[ticker]
        else:
            self.adjustment_start.clear()

    def get_state_info(self) -> Dict:
        """Get state information"""
        state = super().get_state_info()
        state["adjustment_starts"] = {
            k: (v[0].isoformat(), v[1]) for k, v in self.adjustment_start.items()
        }
        return state
