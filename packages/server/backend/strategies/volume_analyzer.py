"""
Volume Analyzer - Real-time Volume Baseline Calculation and Spike Detection
"""

import logging
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict, deque

from backend.utils.config import get_config

logger = logging.getLogger(__name__)


class VolumeMetrics:
    """Calculated volume metrics for a ticker"""

    def __init__(self):
        self.baseline_volume = 0.0  # Average volume for comparison
        self.current_volume = 0.0  # Latest candle volume
        self.volume_ratio = 0.0  # current / baseline
        self.is_spike = False  # volume_ratio >= 3.0
        self.spike_strength = 0.0  # How strong the spike is (>1.0 means spike)
        self.last_update = datetime.now()


class VolumeAnalyzer:
    """
    Real-time volume analysis for pattern detection

    Responsibilities:
    - Calculate rolling baseline volume from 24h data
    - Detect volume spikes (3x baseline for Pattern A)
    - Track volume trends across multiple timeframes
    - Identify volume confirmation for pattern entries
    """

    def __init__(self):
        """Initialize volume analyzer"""
        # Volume metrics per ticker
        self.volume_metrics: Dict[str, VolumeMetrics] = defaultdict(VolumeMetrics)

        # Configuration (load from config.yaml)
        volume_config = get_config("volume", {})
        self.spike_threshold = volume_config.get("spike_threshold", 3.0)
        self.baseline_window = volume_config.get("baseline_window", 300)
        self.min_baseline_samples = volume_config.get("min_baseline_samples", 50)

        # Historical volume buffers for baseline calculation
        # ticker -> deque of (timestamp, volume) tuples
        self.volume_history: Dict[str, deque] = defaultdict(
            lambda: deque(maxlen=self.baseline_window)
        )

        logger.info("[VolumeAnalyzer] Initialized")

    def update_volume(self, ticker: str, volume: float, timestamp: datetime = None) -> None:
        """
        Update volume for ticker

        Args:
            ticker: Pair code
            volume: Latest candle accumulated volume
            timestamp: Candle timestamp (default: now)
        """
        if timestamp is None:
            timestamp = datetime.now()

        # Store in history
        self.volume_history[ticker].append((timestamp, volume))

        # Update metrics
        metrics = self.volume_metrics[ticker]
        metrics.current_volume = volume
        metrics.baseline_volume = self._calculate_baseline(ticker)
        metrics.volume_ratio = (
            volume / metrics.baseline_volume if metrics.baseline_volume > 0 else 0
        )
        metrics.is_spike = metrics.volume_ratio >= self.spike_threshold
        metrics.spike_strength = metrics.volume_ratio  # >= 1.0 means above baseline
        metrics.last_update = datetime.now()

    def get_volume_metrics(self, ticker: str) -> VolumeMetrics:
        """Get latest volume metrics for ticker"""
        return self.volume_metrics[ticker]

    def is_volume_spike(self, ticker: str) -> bool:
        """Check if current volume is spike (>= 3x baseline)"""
        metrics = self.volume_metrics.get(ticker)
        return metrics.is_spike if metrics else False

    def get_volume_ratio(self, ticker: str) -> float:
        """Get current volume ratio (current / baseline)"""
        metrics = self.volume_metrics.get(ticker)
        return metrics.volume_ratio if metrics else 0.0

    def _calculate_baseline(self, ticker: str) -> float:
        """
        Calculate baseline volume from history

        Uses rolling window average of past 5 minutes (300 1-second candles)
        or all available data if fewer than 5 minutes.
        """
        history = self.volume_history.get(ticker)
        if not history or len(history) < self.min_baseline_samples:
            return 0.0

        # Use last N samples (up to baseline_window)
        samples = list(history)[-self.baseline_window:]

        if not samples:
            return 0.0

        # Calculate average volume
        volumes = [v for _, v in samples]
        avg_volume = sum(volumes) / len(volumes) if volumes else 0.0

        return avg_volume

    def get_volume_history(self, ticker: str, minutes: int = 5) -> List[float]:
        """
        Get volume history for ticker

        Args:
            ticker: Pair code
            minutes: How many minutes back

        Returns:
            List of volumes from past N minutes
        """
        history = self.volume_history.get(ticker)
        if not history:
            return []

        now = datetime.now()
        cutoff_time = now - timedelta(minutes=minutes)

        # Filter to only recent samples
        recent = [
            v for t, v in history
            if t >= cutoff_time
        ]

        return recent

    def get_statistics(self, ticker: str) -> Dict:
        """Get volume statistics for ticker"""
        metrics = self.volume_metrics.get(ticker)
        if not metrics:
            return {}

        history = self.get_volume_history(ticker, minutes=5)

        return {
            "ticker": ticker,
            "current_volume": metrics.current_volume,
            "baseline_volume": metrics.baseline_volume,
            "volume_ratio": metrics.volume_ratio,
            "is_spike": metrics.is_spike,
            "history_samples": len(history),
            "max_volume_5m": max(history) if history else 0,
            "min_volume_5m": min(history) if history else 0,
            "avg_volume_5m": sum(history) / len(history) if history else 0,
        }


class VolumeConfirmation:
    """
    Validates volume confirmation for pattern entries

    Pattern A: Volume spike (3x) + execution strength
    Pattern B: 1-minute volume, then adjustment, then re-breakout
    Pattern C: Volume explosion (2x) + V-recovery
    """

    def __init__(self, volume_analyzer: VolumeAnalyzer):
        self.analyzer = volume_analyzer

    def confirm_pattern_a(
        self,
        ticker: str,
        execution_strength: float,  # 150-200% = 1.5-2.0
    ) -> Dict:
        """
        Confirm Pattern A entry

        Requirements:
        - Volume >= 3x baseline
        - Execution strength >= 150% (BID dominance)

        Returns:
            {
                'confirmed': bool,
                'volume_ratio': float,
                'execution_strength': float,
                'confidence': float (0.0-1.0)
            }
        """
        metrics = self.analyzer.get_volume_metrics(ticker)

        volume_confirmed = metrics.volume_ratio >= 3.0
        execution_confirmed = execution_strength >= 1.5

        confirmed = volume_confirmed and execution_confirmed
        confidence = 0.0

        if confirmed:
            # Calculate confidence based on how strong the signal is
            volume_strength = min(metrics.volume_ratio / 5.0, 1.0)  # 5x = max confidence
            execution_strength_norm = min(execution_strength / 2.0, 1.0)  # 200% = max confidence
            confidence = (volume_strength + execution_strength_norm) / 2.0

        return {
            'confirmed': confirmed,
            'volume_ratio': metrics.volume_ratio,
            'execution_strength': execution_strength,
            'confidence': confidence,
            'reason': (
                f"Vol {metrics.volume_ratio:.1f}x (need 3x), "
                f"Exec {execution_strength:.1%} (need 150%)"
            )
        }

    def confirm_pattern_b(
        self,
        ticker: str,
        minute_volume_ratio: float,  # 1-minute volume / baseline
    ) -> Dict:
        """
        Confirm Pattern B entry

        Requirements:
        - 1-minute volume >= 3x baseline
        - Must confirm re-breakout with current volume

        Returns:
            {
                'confirmed': bool,
                'volume_ratio': float,
                'confidence': float
            }
        """
        metrics = self.analyzer.get_volume_metrics(ticker)

        volume_confirmed = minute_volume_ratio >= 3.0
        rebreak_confirmed = metrics.volume_ratio >= 1.5  # Re-breakout volume

        confirmed = volume_confirmed and rebreak_confirmed
        confidence = 0.0

        if confirmed:
            volume_strength = min(minute_volume_ratio / 5.0, 1.0)
            rebreak_strength = min(metrics.volume_ratio / 3.0, 1.0)
            confidence = (volume_strength + rebreak_strength) / 2.0

        return {
            'confirmed': confirmed,
            'minute_volume_ratio': minute_volume_ratio,
            'current_volume_ratio': metrics.volume_ratio,
            'confidence': confidence,
            'reason': (
                f"MinVol {minute_volume_ratio:.1f}x (need 3x), "
                f"RebreakVol {metrics.volume_ratio:.1f}x (need 1.5x)"
            )
        }

    def confirm_pattern_c(
        self,
        ticker: str,
    ) -> Dict:
        """
        Confirm Pattern C entry

        Requirements:
        - Volume explosion (2x baseline) during recovery
        - Current volume >= 2x baseline

        Returns:
            {
                'confirmed': bool,
                'volume_ratio': float,
                'confidence': float
            }
        """
        metrics = self.analyzer.get_volume_metrics(ticker)

        volume_confirmed = metrics.volume_ratio >= 2.0  # 200% = 2x

        confidence = 0.0
        if volume_confirmed:
            volume_strength = min(metrics.volume_ratio / 4.0, 1.0)  # 4x = max
            confidence = volume_strength

        return {
            'confirmed': volume_confirmed,
            'volume_ratio': metrics.volume_ratio,
            'confidence': confidence,
            'reason': f"Vol {metrics.volume_ratio:.1f}x (need 2x for V-recovery)"
        }


# Global instances
_analyzer: Optional[VolumeAnalyzer] = None
_confirmation: Optional[VolumeConfirmation] = None


def get_volume_analyzer() -> VolumeAnalyzer:
    """Get or create global volume analyzer"""
    global _analyzer
    if _analyzer is None:
        _analyzer = VolumeAnalyzer()
    return _analyzer


def get_volume_confirmation() -> VolumeConfirmation:
    """Get or create global volume confirmation"""
    global _confirmation
    if _confirmation is None:
        analyzer = get_volume_analyzer()
        _confirmation = VolumeConfirmation(analyzer)
    return _confirmation
