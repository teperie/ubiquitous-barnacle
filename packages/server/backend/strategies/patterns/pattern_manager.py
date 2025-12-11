"""
Pattern Manager - Auto-discovery and management of pattern detectors

This module dynamically loads and manages pattern detectors.
Each pattern should:
1. Inherit from BasePattern
2. Be placed in patterns/pattern_x.py file
3. Have a class named PatternX (e.g., PatternA, PatternB, etc.)

The manager will automatically discover and load all patterns.
"""

import logging
import importlib
from typing import Dict, Optional, List
from pathlib import Path

from .base_pattern import BasePattern, PatternSignal

logger = logging.getLogger(__name__)


class PatternManager:
    """Manages multiple pattern detectors"""

    def __init__(self, ws_client, volume_analyzer, patterns_config: Dict):
        """
        Initialize pattern manager with auto-discovery

        Args:
            ws_client: UpbitWebSocketClient instance
            volume_analyzer: VolumeAnalyzer instance
            patterns_config: Patterns configuration from config.yaml (patterns section)
        """
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer
        self.patterns_config = patterns_config or {}

        # Registered patterns: pattern_type -> pattern_instance
        self.patterns: Dict[str, BasePattern] = {}

        # Auto-discover and load patterns
        self._discover_and_load_patterns()

        logger.info(f"[PatternManager] Loaded {len(self.patterns)} pattern(s): {list(self.patterns.keys())}")

    def _discover_and_load_patterns(self) -> None:
        """Auto-discover and load all pattern modules"""
        patterns_dir = Path(__file__).parent

        # List all pattern_*.py files
        pattern_files = sorted(patterns_dir.glob("pattern_*.py"))

        for pattern_file in pattern_files:
            if pattern_file.name == "pattern_manager.py":
                continue  # Skip self

            module_name = pattern_file.stem  # e.g., "pattern_a"
            pattern_letter = module_name.replace("pattern_", "").upper()  # e.g., "A"

            try:
                # Dynamically import module
                full_module_name = f"backend.strategies.patterns.{module_name}"
                module = importlib.import_module(full_module_name)

                # Find pattern class (PatternA, PatternB, etc.)
                class_name = f"Pattern{pattern_letter}"
                if not hasattr(module, class_name):
                    logger.warning(f"[PatternManager] Pattern class {class_name} not found in {module_name}")
                    continue

                pattern_class = getattr(module, class_name)

                # Get config for this pattern (pattern_a, pattern_b, etc.)
                config_key = f"pattern_{pattern_letter.lower()}"
                pattern_config = self.patterns_config.get(config_key, {})

                # Instantiate pattern
                pattern_instance = pattern_class(
                    self.ws_client,
                    self.volume_analyzer,
                    pattern_config
                )

                # Register pattern
                self.patterns[pattern_letter] = pattern_instance
                logger.info(f"[PatternManager] Loaded Pattern {pattern_letter} from {module_name}")

            except ImportError as e:
                logger.error(f"[PatternManager] Failed to import {module_name}: {str(e)}")
            except Exception as e:
                logger.error(f"[PatternManager] Failed to load pattern from {module_name}: {str(e)}")

    async def detect_all(
        self,
        ticker: str,
        current_price: float,
        **kwargs
    ) -> List[PatternSignal]:
        """
        Detect all pattern types

        Args:
            ticker: Cryptocurrency ticker
            current_price: Current market price
            **kwargs: Pattern-specific parameters

        Returns:
            List of detected pattern signals
        """
        signals = []

        for pattern_type, pattern in self.patterns.items():
            try:
                signal = await pattern.detect(ticker, current_price, **kwargs)
                if signal:
                    signals.append(signal)
            except Exception as e:
                logger.error(f"[PatternManager] Pattern {pattern_type} detection error: {str(e)}")

        return signals

    async def detect_pattern(
        self,
        pattern_type: str,
        ticker: str,
        current_price: float,
        **kwargs
    ) -> Optional[PatternSignal]:
        """
        Detect specific pattern type

        Args:
            pattern_type: Pattern type (A, B, C, etc.)
            ticker: Cryptocurrency ticker
            current_price: Current market price
            **kwargs: Pattern-specific parameters

        Returns:
            PatternSignal if detected, None otherwise
        """
        pattern = self.patterns.get(pattern_type)
        if not pattern:
            logger.warning(f"[PatternManager] Pattern {pattern_type} not found")
            return None

        try:
            return await pattern.detect(ticker, current_price, **kwargs)
        except Exception as e:
            logger.error(f"[PatternManager] Pattern {pattern_type} detection error: {str(e)}")
            return None

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """Reset internal state for all patterns"""
        for pattern in self.patterns.values():
            pattern.reset_state(ticker)

    def get_loaded_patterns(self) -> List[str]:
        """Get list of loaded pattern types"""
        return list(self.patterns.keys())

    def get_state_info(self) -> Dict:
        """Get state information for all patterns"""
        return {
            pattern_type: pattern.get_state_info()
            for pattern_type, pattern in self.patterns.items()
        }

    def get_pattern(self, pattern_type: str) -> Optional[BasePattern]:
        """Get pattern instance by type"""
        return self.patterns.get(pattern_type)
