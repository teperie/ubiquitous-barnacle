"""
Forbidden Pattern Filter - Entry Point Validation
Prevents entry into high-risk or unprofitable trading conditions
"""

import logging
from typing import Tuple, Dict, Optional

from backend.utils.config import get_config

logger = logging.getLogger(__name__)


class ForbiddenPatternResult:
    """Result of forbidden pattern check"""

    def __init__(self, is_allowed: bool, reason: str = "", severity: str = "INFO"):
        """
        Args:
            is_allowed: True if entry is allowed
            reason: Explanation of filter result
            severity: LOG level (INFO, WARNING, ERROR)
        """
        self.is_allowed = is_allowed
        self.reason = reason
        self.severity = severity

    def __repr__(self):
        status = "✓ ALLOWED" if self.is_allowed else "✗ FORBIDDEN"
        return f"{status}: {self.reason}"


class ForbiddenPatternFilter:
    """
    Validates entry conditions and rejects high-risk patterns

    Forbidden Conditions (User Specifications):
    1. Red candle volume spikes (distribution signal)
    2. Spread > 0.3% (unprofitable for quick scalping)
    3. Low market cap coins with 30%+ pumps (extreme volatility risk)
    4. Slow rises without volume (no entry/exit liquidity)
    """

    def __init__(self):
        """Initialize filter with user-specified thresholds"""
        # Configuration (load from config.yaml)
        filter_config = get_config("filter", {})

        # Spread validation
        self.max_spread_pct = filter_config.get("max_spread_pct", 0.003)

        # Low cap pump detection
        self.low_cap_threshold_krw = filter_config.get("low_cap_threshold_krw", 1_000_000_000)
        self.low_cap_max_pump_pct = filter_config.get("low_cap_max_pump_pct", 0.30)

        # Red candle volume threshold
        self.red_candle_volume_threshold = filter_config.get("red_candle_volume_threshold", 3.0)

        # Volume analysis
        self.slow_rise_price_change = filter_config.get("slow_rise_price_change", 0.01)
        self.slow_rise_min_volume_ratio = filter_config.get("slow_rise_min_volume_ratio", 0.5)

        logger.info("[ForbiddenFilter] Initialized")

    def check_all(
        self,
        ticker: str,
        current_price: float,
        spread_pct: float,
        candle_color: str,  # "red" or "green"
        candle_volume: float,
        avg_volume_baseline: float,
        market_cap_krw: float,
        daily_change_pct: float,
        market_warning: str  # "NONE", "CAUTION"
    ) -> ForbiddenPatternResult:
        """
        Check all forbidden patterns

        Args:
            ticker: Pair code (e.g., "KRW-BTC")
            current_price: Current price
            spread_pct: Current bid-ask spread as percentage
            candle_color: "red" (close < open) or "green" (close >= open)
            candle_volume: Latest candle accumulated volume
            avg_volume_baseline: Average volume baseline (1min or 24h)
            market_cap_krw: Market cap in KRW (proxy: 24h traded volume)
            daily_change_pct: Daily price change percentage
            market_warning: Market warning status from Upbit

        Returns:
            ForbiddenPatternResult with detailed reason
        """
        # Check each forbidden pattern
        # Return first failure (highest priority first)

        # 1. Check red candle volume spike (distribution signal)
        result = self._check_red_candle_volume(
            ticker, candle_color, candle_volume, avg_volume_baseline
        )
        if not result.is_allowed:
            return result

        # 2. Check spread (too wide for scalping)
        result = self._check_spread(ticker, spread_pct)
        if not result.is_allowed:
            return result

        # 3. Check market state warnings
        result = self._check_market_warning(ticker, market_warning)
        if not result.is_allowed:
            return result

        # 4. Check low cap pump (extreme volatility)
        result = self._check_low_cap_pump(
            ticker, market_cap_krw, daily_change_pct
        )
        if not result.is_allowed:
            return result

        # 5. Check slow rise without volume
        result = self._check_slow_rise_no_volume(
            ticker, daily_change_pct, candle_volume, avg_volume_baseline
        )
        if not result.is_allowed:
            return result

        # All checks passed
        logger.debug(f"[ForbiddenFilter] {ticker}: All checks passed ✓")
        return ForbiddenPatternResult(True, "All forbidden pattern checks passed")

    def _check_red_candle_volume(
        self,
        ticker: str,
        candle_color: str,
        candle_volume: float,
        avg_volume: float
    ) -> ForbiddenPatternResult:
        """
        Check for red candle volume spike (distribution signal)

        Rationale: Red candle (close < open) with high volume typically
        indicates forced selling by market makers/smart money.
        Entry at this point has high probability of hitting stop loss.
        """
        if candle_color != "red":
            return ForbiddenPatternResult(True)

        volume_ratio = candle_volume / avg_volume if avg_volume > 0 else 0

        if volume_ratio >= self.red_candle_volume_threshold:
            reason = (
                f"Red candle volume spike (distribution): "
                f"Volume {volume_ratio:.1f}x baseline - HIGH RISK"
            )
            logger.warning(f"[ForbiddenFilter] {ticker}: REJECTED - {reason}")
            return ForbiddenPatternResult(False, reason, "WARNING")

        return ForbiddenPatternResult(True)

    def _check_spread(self, ticker: str, spread_pct: float) -> ForbiddenPatternResult:
        """
        Check bid-ask spread (must be < 0.3% for scalping profitability)

        Rationale: Scalping with tight TP (0.5-1%) and wide spread
        leaves little margin for profit. Wide spread also indicates
        low liquidity and slippage risk.
        """
        if spread_pct <= self.max_spread_pct:
            return ForbiddenPatternResult(True)

        reason = (
            f"Spread too wide for scalping: "
            f"{spread_pct:.3%} (max allowed {self.max_spread_pct:.3%})"
        )
        logger.warning(f"[ForbiddenFilter] {ticker}: REJECTED - {reason}")
        return ForbiddenPatternResult(False, reason, "WARNING")

    def _check_market_warning(self, ticker: str, market_warning: str) -> ForbiddenPatternResult:
        """
        Check market warning status from Upbit

        Rationale: "CAUTION" status coins have been flagged by exchange
        for extreme volatility or manipulation risk.
        """
        if market_warning != "CAUTION":
            return ForbiddenPatternResult(True)

        reason = f"Market warning flag: {market_warning} - EXCLUDED COIN"
        logger.warning(f"[ForbiddenFilter] {ticker}: REJECTED - {reason}")
        return ForbiddenPatternResult(False, reason, "WARNING")

    def _check_low_cap_pump(
        self,
        ticker: str,
        market_cap_krw: float,
        daily_change_pct: float
    ) -> ForbiddenPatternResult:
        """
        Check for low market cap coins with extreme pumps (>30%)

        Rationale: Low-cap coins pumping 30%+ are likely:
        1. Coordinated pump-and-dump schemes
        2. Extreme volatility without fundamental support
        3. High probability of rapid reversal and liquidation

        Entry near high = extreme gap risk on reversal.
        """
        # Check for low cap with high pump
        if market_cap_krw < self.low_cap_threshold_krw:
            if daily_change_pct > self.low_cap_max_pump_pct:
                reason = (
                    f"Low cap pump detected: "
                    f"MarketCap {market_cap_krw:,.0f} KRW, "
                    f"Daily change +{daily_change_pct:.1%} - "
                    f"EXTREME REVERSAL RISK"
                )
                logger.warning(f"[ForbiddenFilter] {ticker}: REJECTED - {reason}")
                return ForbiddenPatternResult(False, reason, "WARNING")

        return ForbiddenPatternResult(True)

    def _check_slow_rise_no_volume(
        self,
        ticker: str,
        price_change_pct: float,
        candle_volume: float,
        avg_volume: float
    ) -> ForbiddenPatternResult:
        """
        Check for slow rises without volume (insufficient liquidity)

        Rationale: Price rising slowly without volume increase indicates:
        1. No real buying pressure (likely manipulation/scalping trap)
        2. Low liquidity - entry/exit will have massive slippage
        3. Prone to sudden reversals without warning

        Safe entries require VOLUME confirmation of buying strength.
        """
        if price_change_pct < self.slow_rise_price_change:
            # Price not rising much, not a concern
            return ForbiddenPatternResult(True)

        volume_ratio = candle_volume / avg_volume if avg_volume > 0 else 0

        if volume_ratio < self.slow_rise_min_volume_ratio:
            reason = (
                f"Slow rise without volume: "
                f"Price +{price_change_pct:.2%}, "
                f"Volume {volume_ratio:.2f}x baseline - "
                f"NO LIQUIDITY"
            )
            logger.warning(f"[ForbiddenFilter] {ticker}: REJECTED - {reason}")
            return ForbiddenPatternResult(False, reason, "WARNING")

        return ForbiddenPatternResult(True)

    def filter_ticker_list(
        self,
        ticker_data_list: list  # List of dicts with ticker info
    ) -> Tuple[list, Dict]:
        """
        Filter list of tickers, removing forbidden ones

        Args:
            ticker_data_list: List of dicts with keys:
                - ticker: str
                - current_price: float
                - spread_pct: float
                - candle_color: str
                - candle_volume: float
                - avg_volume: float
                - market_cap: float
                - daily_change: float
                - market_warning: str

        Returns:
            (allowed_tickers, rejection_reasons_dict)
        """
        allowed = []
        rejected = {}

        for data in ticker_data_list:
            result = self.check_all(
                ticker=data.get("ticker"),
                current_price=data.get("current_price", 0),
                spread_pct=data.get("spread_pct", 0),
                candle_color=data.get("candle_color", "green"),
                candle_volume=data.get("candle_volume", 0),
                avg_volume_baseline=data.get("avg_volume", 1),
                market_cap_krw=data.get("market_cap", 0),
                daily_change_pct=data.get("daily_change", 0),
                market_warning=data.get("market_warning", "NONE")
            )

            if result.is_allowed:
                allowed.append(data)
            else:
                rejected[data.get("ticker")] = result.reason

        return allowed, rejected


# Global instance
_filter: Optional[ForbiddenPatternFilter] = None


def get_forbidden_filter() -> ForbiddenPatternFilter:
    """Get or create global forbidden filter instance"""
    global _filter
    if _filter is None:
        _filter = ForbiddenPatternFilter()
    return _filter
