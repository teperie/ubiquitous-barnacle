"""
Pattern Detection Framework - Modular pattern detection system

Each pattern is self-contained and can be easily added/modified.
The PatternManager handles auto-discovery and execution.

Quick Start for Adding a New Pattern:
===================================

1. Create patterns/pattern_d.py with:

    from patterns.base_pattern import BasePattern, PatternSignal

    class PatternD(BasePattern):
        def __init__(self, ws_client, volume_analyzer, config):
            super().__init__("D", config)
            # Your initialization

        async def detect(self, ticker, current_price, **kwargs):
            # Your detection logic
            return PatternSignal(...) or None

        def reset_state(self, ticker=None):
            # Reset internal state

2. Add config to config.yaml:

    patterns:
      pattern_d:
        your_param: value
        another_param: 123

3. Done! PatternManager will auto-discover and load it.

Usage:
======

    manager = PatternManager(ws_client, volume_analyzer, patterns_config)

    # Detect all patterns
    signals = await manager.detect_all(ticker, current_price, recent_ticks=ticks)

    # Detect specific pattern
    signal = await manager.detect_pattern("A", ticker, current_price, recent_ticks=ticks)
"""

from .base_pattern import BasePattern, PatternSignal
from .pattern_a import PatternA
from .pattern_b import PatternB
from .pattern_c import PatternC
from .pattern_manager import PatternManager

__all__ = [
    "BasePattern",
    "PatternSignal",
    "PatternA",
    "PatternB",
    "PatternC",
    "PatternManager",
]
