"""
Pattern C: 급락 후 반등 (하루 3~10회)

Entry Conditions:
- Price drop: >= -2% from recent high
- Recovery volume: >= 1.8x baseline during recovery
- Recovery amount: >= 0.3% from drop low
- Recovery time: Within 15 seconds

Configuration (config.yaml):
    patterns:
      pattern_c:
        drop_threshold: -0.02               # -2% drop
        volume_threshold: 1.8               # 1.8x baseline volume
        recovery_threshold: 0.003           # 0.3% recovery
        recovery_time: 15                   # seconds
"""

import logging
from typing import Dict, Optional, Tuple
from datetime import datetime
from collections import defaultdict

from .base_pattern import BasePattern, PatternSignal

logger = logging.getLogger(__name__)


class PatternC(BasePattern):
    """Pattern C detector - Drop recovery pattern"""

    def __init__(self, ws_client, volume_analyzer, config: Dict):
        """
        Initialize Pattern C

        Args:
            ws_client: UpbitWebSocketClient instance
            volume_analyzer: VolumeAnalyzer instance
            config: Pattern C configuration from config.yaml
        """
        super().__init__("C", config)
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer

        # Track drop start (time, price)
        self.drop_start: Dict[str, Tuple[datetime, float]] = {}
        # Track drop low (time, price)
        self.drop_low: Dict[str, Tuple[datetime, float]] = {}

        logger.info(f"[Pattern C] Initialized with config: {config}")

    async def detect(
        self,
        ticker: str,
        current_price: float,
        recent_price_high: float = None,
        recent_volume: float = None,
        **kwargs
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern C: 급락 후 반등

        Args:
            ticker: Cryptocurrency ticker (e.g., KRW-BTC)
            current_price: Current market price
            recent_price_high: Recent high price (for drop calculation)
            recent_volume: Recent volume during recovery
            **kwargs: Additional parameters (ignored)

        Returns:
            PatternSignal if detected, None otherwise
        """
        # Require high/volume data
        if recent_price_high is None:
            logger.debug(f"[PATTERN_C] {ticker}: Missing required data")
            return None

        try:
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume
            if baseline <= 0:
                logger.debug(f"[PATTERN_C] {ticker}: No baseline established")
                return None

            # Drop check
            drop_amount = (current_price - recent_price_high) / recent_price_high if recent_price_high > 0 else 0
            drop_threshold = self.config.get("drop_threshold", -0.02)

            if drop_amount < drop_threshold:
                # Not dropped enough yet, or starting new drop
                if ticker not in self.drop_start:
                    self.drop_start[ticker] = (datetime.now(), recent_price_high)
                    self.drop_low[ticker] = (datetime.now(), current_price)
                    logger.debug(f"[PATTERN_C] {ticker}: Drop detected ({drop_amount:.2%})")
                else:
                    # Update low if current price is lower
                    low_time, low_price = self.drop_low[ticker]
                    if current_price < low_price:
                        self.drop_low[ticker] = (datetime.now(), current_price)
                return None

            # In drop, update low
            if ticker in self.drop_low:
                low_time, low_price = self.drop_low[ticker]
                if current_price < low_price:
                    self.drop_low[ticker] = (datetime.now(), current_price)

            # Recovery check
            if ticker in self.drop_low:
                low_time, low_price = self.drop_low[ticker]

                # Check recovery amount
                recovery_amount = (current_price - low_price) / low_price if low_price > 0 else 0
                recovery_threshold = self.config.get("recovery_threshold", 0.003)

                if recovery_amount < recovery_threshold:
                    logger.debug(
                        f"[PATTERN_C] {ticker}: Not recovered yet ({recovery_amount:.2%} < {recovery_threshold:.2%})"
                    )
                    return None

                # Check recovery time
                recovery_time_sec = (datetime.now() - low_time).total_seconds()
                recovery_time_max = self.config.get("recovery_time", 15)

                if recovery_time_sec > recovery_time_max:
                    logger.debug(f"[PATTERN_C] {ticker}: Recovery too slow ({recovery_time_sec:.0f}s > {recovery_time_max}s)")
                    del self.drop_start[ticker]
                    del self.drop_low[ticker]
                    return None

                # Check volume during recovery
                if recent_volume is not None:
                    volume_ratio = recent_volume / baseline
                    volume_threshold = self.config.get("volume_threshold", 1.8)

                    if volume_ratio < volume_threshold:
                        logger.debug(
                            f"[PATTERN_C] {ticker}: Volume {volume_ratio:.2f}x < {volume_threshold:.2f}x"
                        )
                        return None

                    # All checks passed
                    confidence = min(1.0, volume_ratio / 5.0)
                    del self.drop_start[ticker]
                    del self.drop_low[ticker]

                    logger.info(
                        f"[PATTERN_C] {ticker}: DETECTED - Drop {drop_amount:.2%}, Recovery {recovery_amount:.2%}, Vol {volume_ratio:.1f}x"
                    )

                    return PatternSignal(
                        ticker=ticker,
                        pattern_type="C",
                        entry_price=current_price,
                        signal_timestamp=datetime.now(),
                        confidence=confidence,
                        indicators={
                            "drop_amount": drop_amount,
                            "recovery_amount": recovery_amount,
                            "volume_ratio": volume_ratio if recent_volume else 0,
                            "drop_low": low_price,
                        },
                        reason=f"Drop {drop_amount:.2%}, Recovery {recovery_amount:.2%}, Vol {volume_ratio:.1f}x" if recent_volume else f"Drop {drop_amount:.2%}, Recovery {recovery_amount:.2%}",
                    )

        except Exception as e:
            logger.error(f"[PATTERN_C] {ticker}: Detection error: {str(e)}")
            return None

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """Reset drop/recovery tracking state"""
        if ticker:
            if ticker in self.drop_start:
                del self.drop_start[ticker]
            if ticker in self.drop_low:
                del self.drop_low[ticker]
        else:
            self.drop_start.clear()
            self.drop_low.clear()

    def get_state_info(self) -> Dict:
        """Get state information"""
        state = super().get_state_info()
        state["drop_starts"] = {
            k: (v[0].isoformat(), v[1]) for k, v in self.drop_start.items()
        }
        state["drop_lows"] = {
            k: (v[0].isoformat(), v[1]) for k, v in self.drop_low.items()
        }
        return state
