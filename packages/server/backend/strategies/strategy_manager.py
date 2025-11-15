"""Strategy Manager - Loads and manages trading strategies"""
import importlib
import inspect
from typing import Dict, List, Optional, Type
from pathlib import Path
from backend.strategies.base_strategy import BaseStrategy
from backend.strategies.volatility_breakout import VolatilityBreakoutStrategy
from backend.strategies.ma_crossover import MACrossoverStrategy
from backend.strategies.rsi_strategy import RSIStrategy
from backend.strategies.bollinger_bands import BollingerBandsStrategy
from backend.strategies.custom_template import CustomTemplateStrategy
from backend.strategies.real_strategies import (
    ScalpingStrategy,
    TrendFollowingStrategy,
    BreakoutStrategy
)
from backend.strategies.volume_surge_scalping import VolumeSurgeScalpingStrategy
from backend.strategies.ultra_fast_scalping import UltraFastScalpingStrategy
from backend.api.upbit_client import get_upbit_client
from backend.utils.logger import get_logger
from backend.utils.config import config_manager

logger = get_logger(__name__)


class StrategyManager:
    """Manages loading, creation, and execution of trading strategies"""

    def __init__(self):
        self.strategies: Dict[str, BaseStrategy] = {}
        self.strategy_classes: Dict[str, Type[BaseStrategy]] = {}
        self.upbit_client = get_upbit_client()

        # Register built-in strategies
        self._register_builtin_strategies()

    def _register_builtin_strategies(self):
        """Register built-in strategy classes"""
        self.strategy_classes = {
            # 기본 전략
            "volatility_breakout": VolatilityBreakoutStrategy,
            "ma_crossover": MACrossoverStrategy,
            "rsi_strategy": RSIStrategy,
            "bollinger_bands": BollingerBandsStrategy,
            "custom_template": CustomTemplateStrategy,
            # 실전 전략
            "scalping": ScalpingStrategy,
            "trend_following": TrendFollowingStrategy,
            "breakout": BreakoutStrategy,
            # 고급 전략 (스켈핑 전문)
            "volume_surge_scalping": VolumeSurgeScalpingStrategy,
            "ultra_fast_scalping": UltraFastScalpingStrategy
        }
        logger.info(f"Registered {len(self.strategy_classes)} built-in strategies")

    def load_custom_strategy(self, module_path: str, class_name: str, strategy_key: str):
        """
        Load a custom strategy from a Python file

        Args:
            module_path: Path to Python file (e.g., 'strategies.my_strategy')
            class_name: Name of strategy class
            strategy_key: Key to register strategy under
        """
        try:
            module = importlib.import_module(module_path)
            strategy_class = getattr(module, class_name)

            # Verify it's a BaseStrategy subclass
            if not issubclass(strategy_class, BaseStrategy):
                logger.error(f"{class_name} is not a BaseStrategy subclass")
                return False

            self.strategy_classes[strategy_key] = strategy_class
            logger.info(f"Loaded custom strategy: {strategy_key} from {module_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to load custom strategy {class_name} from {module_path}: {e}")
            return False

    def create_strategy(
        self,
        strategy_key: str,
        ticker: str,
        params: Dict = None,
        instance_name: str = None
    ) -> Optional[BaseStrategy]:
        """
        Create a strategy instance

        Args:
            strategy_key: Strategy type key
            ticker: Market ticker
            params: Strategy parameters
            instance_name: Unique name for this instance (defaults to f"{strategy_key}_{ticker}")

        Returns:
            Strategy instance or None if failed
        """
        if strategy_key not in self.strategy_classes:
            logger.error(f"Strategy {strategy_key} not found")
            return None

        try:
            strategy_class = self.strategy_classes[strategy_key]
            strategy = strategy_class(
                ticker=ticker,
                params=params,
                upbit_client=self.upbit_client
            )

            # Use custom name or default
            name = instance_name or f"{strategy_key}_{ticker}"
            self.strategies[name] = strategy

            logger.info(f"Created strategy: {name}")
            return strategy

        except Exception as e:
            logger.error(f"Failed to create strategy {strategy_key}: {e}")
            return None

    def load_strategies_from_config(self):
        """Load strategies from config/strategies.yaml"""
        try:
            config = config_manager.load_config("strategies")
            strategies_config = config.get('strategies', {})

            for strategy_key, strategy_conf in strategies_config.items():
                if not strategy_conf.get('enabled', False):
                    continue

                params = strategy_conf.get('params', {})
                ticker = params.get('target_ticker', 'KRW-BTC')

                # Create strategy instance
                self.create_strategy(
                    strategy_key=strategy_key,
                    ticker=ticker,
                    params=params,
                    instance_name=f"{strategy_key}_{ticker}"
                )

            logger.info(f"Loaded {len(self.strategies)} strategies from config")

        except Exception as e:
            logger.error(f"Failed to load strategies from config: {e}")

    def get_strategy(self, name: str) -> Optional[BaseStrategy]:
        """Get strategy instance by name"""
        return self.strategies.get(name)

    def get_all_strategies(self) -> Dict[str, BaseStrategy]:
        """Get all loaded strategies"""
        return self.strategies

    def remove_strategy(self, name: str) -> bool:
        """Remove a strategy instance"""
        if name in self.strategies:
            del self.strategies[name]
            logger.info(f"Removed strategy: {name}")
            return True
        return False

    def check_all_signals(self) -> Dict[str, Dict]:
        """
        Check signals for all loaded strategies

        Returns:
            Dict mapping strategy name to signal info
        """
        results = {}

        for name, strategy in self.strategies.items():
            try:
                signal, reason, indicators = strategy.check_signal()
                results[name] = {
                    "strategy": name,
                    "ticker": strategy.ticker,
                    "signal": signal,
                    "reason": reason,
                    "indicators": indicators,
                    "timestamp": strategy.last_check_time.isoformat() if strategy.last_check_time else None
                }
            except Exception as e:
                logger.error(f"Error checking signal for {name}: {e}")
                results[name] = {
                    "strategy": name,
                    "ticker": strategy.ticker,
                    "signal": "error",
                    "reason": str(e),
                    "indicators": {},
                    "timestamp": None
                }

        return results

    def get_available_strategies(self) -> List[str]:
        """Get list of available strategy types"""
        return list(self.strategy_classes.keys())

    def get_strategy_info(self) -> List[Dict]:
        """Get information about all loaded strategies"""
        return [strategy.get_info() for strategy in self.strategies.values()]


# Global instance
_strategy_manager_instance: Optional[StrategyManager] = None


def get_strategy_manager() -> StrategyManager:
    """Get or create global strategy manager instance"""
    global _strategy_manager_instance
    if _strategy_manager_instance is None:
        _strategy_manager_instance = StrategyManager()
    return _strategy_manager_instance
