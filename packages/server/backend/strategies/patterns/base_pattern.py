"""
Base Pattern Interface - All patterns must inherit from this class
Provides common structure and lifecycle management for pattern detection
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class PatternSignal:
    """Pattern detection signal - standardized output format"""
    ticker: str
    pattern_type: str  # A, B, C, or custom pattern name
    entry_price: float
    signal_timestamp: datetime
    confidence: float  # 0.0 - 1.0
    indicators: Dict  # Pattern-specific indicators
    reason: str

    def __repr__(self):
        return f"Pattern {self.pattern_type} @ {self.entry_price:.0f} ({self.confidence:.1%} conf)"


class BasePattern(ABC):
    """
    Abstract base class for all patterns

    To create a new pattern:
    1. Create a new file in this directory: patterns/pattern_x.py
    2. Implement this class with your detection logic
    3. The PatternManager will auto-discover and register it

    Example:
        from patterns.base_pattern import BasePattern, PatternSignal

        class PatternD(BasePattern):
            def __init__(self, ws_client, volume_analyzer, config):
                super().__init__("D", config)
                self.ws_client = ws_client
                self.volume_analyzer = volume_analyzer

            async def detect(self, ticker, current_price, **kwargs):
                # Your detection logic here
                return PatternSignal(...)
    """

    def __init__(self, pattern_type: str, config: Dict):
        """
        Initialize pattern

        Args:
            pattern_type: Single character (A, B, C, D, etc.)
            config: Pattern-specific configuration from config.yaml
        """
        self.pattern_type = pattern_type
        self.config = config
        logger.info(f"[Pattern {pattern_type}] Initialized")

    @abstractmethod
    async def detect(
        self,
        ticker: str,
        current_price: float,
        **kwargs
    ) -> Optional[PatternSignal]:
        """
        Detect pattern signal

        Args:
            ticker: Cryptocurrency ticker (e.g., KRW-BTC)
            current_price: Current market price
            **kwargs: Pattern-specific parameters from detector

        Returns:
            PatternSignal if pattern detected, None otherwise
        """
        pass

    @abstractmethod
    def reset_state(self, ticker: Optional[str] = None) -> None:
        """
        Reset internal state for a ticker

        Args:
            ticker: Specific ticker to reset, or None to reset all
        """
        pass

    def get_state_info(self) -> Dict:
        """
        Get internal state information for debugging/monitoring

        Returns:
            Dictionary with state info
        """
        return {
            "pattern_type": self.pattern_type,
            "config": self.config,
        }
