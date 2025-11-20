"""Configuration management - Load from YAML"""
import os
from pathlib import Path
from typing import Any, Dict
import yaml


class ConfigManager:
    """Manages YAML configuration files"""

    def __init__(self):
        self.base_dir = Path(__file__).parent.parent.parent
        self.config_dir = self.base_dir / "config"
        self._config_cache: Dict[str, Any] = {}

    def load_config(self, config_name: str = "config") -> Dict[str, Any]:
        """Load configuration from YAML file"""
        if config_name in self._config_cache:
            return self._config_cache[config_name]

        config_path = self.config_dir / f"{config_name}.yaml"

        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        self._config_cache[config_name] = config
        return config

    def get(self, key: str, default: Any = None, config_name: str = "config") -> Any:
        """Get configuration value by dot notation key"""
        config = self.load_config(config_name)
        keys = key.split('.')
        value = config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def reload(self):
        """Clear cache and reload configurations"""
        self._config_cache.clear()


# Global instance
config_manager = ConfigManager()


def get_config(key: str = None, default: Any = None) -> Any:
    """Get configuration value by dot notation key"""
    if key is None:
        return config_manager.load_config()
    return config_manager.get(key, default)
