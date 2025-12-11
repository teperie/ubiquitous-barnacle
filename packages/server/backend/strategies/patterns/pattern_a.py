"""
Pattern A: 초단타 매수 추격형 (하루 수십 회)

Entry Conditions:
- Volume spike: >= 1.5x baseline (완화된 기준)
- Execution strength: >= 45% BID ratio (완화됨)
- Price surge: >= 0.1% within 5 seconds (완화됨)
- Cooldown: 10 seconds between entries (완화됨)

Configuration (config.yaml):
    patterns:
      pattern_a:
        volume_threshold: 1.2       # 1.2x baseline volume
        fill_ratio: 0.45            # 45% BID execution strength
        price_surge: 0.0012         # 0.1% price movement threshold
        cooldown_seconds: 5         # Cooldown between entries
"""

import logging
from typing import Dict, Optional, List
from datetime import datetime
from collections import defaultdict

from .base_pattern import BasePattern, PatternSignal

logger = logging.getLogger(__name__)


class PatternA(BasePattern):
    """Pattern A detector - High frequency scalping pattern"""

    def __init__(self, ws_client, volume_analyzer, config: Dict):
        """
        Initialize Pattern A

        Args:
            ws_client: UpbitWebSocketClient instance
            volume_analyzer: VolumeAnalyzer instance
            config: Pattern A configuration from config.yaml
        """
        super().__init__("A", config)
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer

        # Last entry timestamp for each ticker (cooldown tracking)
        self.last_entry: Dict[str, datetime] = {}

        logger.info(f"[Pattern A] Initialized with config: {config}")

    async def detect(
        self,
        ticker: str,
        current_price: float,
        recent_ticks: List = None,
        **kwargs
    ) -> Optional[PatternSignal]:
        """
        Detect Pattern A: 초단타 매수 추격형

        Args:
            ticker: Cryptocurrency ticker (e.g., KRW-BTC)
            current_price: Current market price
            recent_ticks: Latest ticks from WebSocket
            **kwargs: Additional parameters (ignored)

        Returns:
            PatternSignal if detected, None otherwise
        """
        # Cooldown check (prevent duplicate entries)
        last_entry = self.last_entry.get(ticker)
        cooldown_seconds = self.config.get("cooldown_seconds", 5)
        if last_entry and (datetime.now() - last_entry).total_seconds() < cooldown_seconds:
            logger.debug(f"[PATTERN_A] {ticker}: Cooldown in effect ({cooldown_seconds}s)")
            return None

        # Require minimum 1 raw tick for detection (works during startup)
        if not recent_ticks or len(recent_ticks) < 1:
            logger.debug(f"[PATTERN_A] {ticker}: No ticks available")
            return None

        try:
            # Calculate metrics from raw ticks
            current_volume = sum(t.trade_volume for t in recent_ticks)
            baseline = self.volume_analyzer.get_volume_metrics(ticker).baseline_volume

            # If baseline is not yet established, use current volume as approximation
            if baseline <= 0:
                baseline = current_volume * 0.8
                logger.debug(f"[PATTERN_A] {ticker}: Using estimated baseline {baseline:.0f}")

            volume_ratio = current_volume / baseline if baseline > 0 else 1.0
            volume_threshold = self.config.get("volume_threshold", 1.2)

            # Volume check
            if volume_ratio < volume_threshold:
                logger.debug(
                    f"[PATTERN_A] {ticker}: Volume {volume_ratio:.2f}x < {volume_threshold:.2f}x"
                )
                return None

            # Fill ratio check (execution strength - BID ratio)
            bid_volume = sum(t.trade_volume for t in recent_ticks if t.ask_bid == "BID")
            fill_ratio = bid_volume / current_volume if current_volume > 0 else 0
            fill_ratio_threshold = self.config.get("fill_ratio", 0.45)

            if fill_ratio < fill_ratio_threshold:
                logger.debug(
                    f"[PATTERN_A] {ticker}: Fill ratio {fill_ratio:.2%} < {fill_ratio_threshold:.2%}"
                )
                return None

            # Price surge check
            first_price = recent_ticks[0].trade_price
            price_surge = (current_price - first_price) / first_price if first_price > 0 else 0
            price_surge_threshold = self.config.get("price_surge", 0.0012)

            if price_surge < price_surge_threshold:
                logger.debug(
                    f"[PATTERN_A] {ticker}: Price surge {price_surge:.4f} < {price_surge_threshold:.4f}"
                )
                return None

            # All checks passed
            confidence = min(1.0, volume_ratio / 5.0)  # 5x volume = max confidence
            self.last_entry[ticker] = datetime.now()

            logger.info(
                f"[PATTERN_A] {ticker}: DETECTED - Vol {volume_ratio:.1f}x, Fill {fill_ratio:.1%}, Price +{price_surge:.2%}"
            )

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
                reason=f"Vol {volume_ratio:.1f}x, Fill {fill_ratio:.1%}, Price +{price_surge:.2%}",
            )

        except Exception as e:
            logger.error(f"[PATTERN_A] {ticker}: Detection error: {str(e)}")
            return None

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """Reset cooldown state for a ticker"""
        if ticker:
            if ticker in self.last_entry:
                del self.last_entry[ticker]
        else:
            self.last_entry.clear()

    def get_state_info(self) -> Dict:
        """Get state information"""
        state = super().get_state_info()
        state["last_entries"] = {
            k: v.isoformat() for k, v in self.last_entry.items()
        }
        return state
