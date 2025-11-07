"""Configuration management"""
import os
from pathlib import Path
from typing import Any, Dict, List
import yaml
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings from environment variables"""

    # Upbit API
    upbit_access_key: str = Field(default="", alias="UPBIT_ACCESS_KEY")
    upbit_secret_key: str = Field(default="", alias="UPBIT_SECRET_KEY")

    # Trading
    trading_mode: str = Field(default="simulation", alias="TRADING_MODE")
    max_trade_amount: float = Field(default=50000, alias="MAX_TRADE_AMOUNT")
    stop_loss_percent: float = Field(default=5.0, alias="STOP_LOSS_PERCENT")
    take_profit_percent: float = Field(default=10.0, alias="TAKE_PROFIT_PERCENT")

    # Database
    database_url: str = Field(default="sqlite:///./data/trading.db", alias="DATABASE_URL")

    # Server
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")
    debug: bool = Field(default=True, alias="DEBUG")

    # Security
    secret_key: str = Field(default="change-this-secret-key", alias="SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="ALGORITHM")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_file: str = Field(default="./data/logs/trading.log", alias="LOG_FILE")

    # Strategy
    strategy_check_interval: int = Field(default=60, alias="STRATEGY_CHECK_INTERVAL")

    class Config:
        env_file = ".env"
        case_sensitive = False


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


# Global instances
settings = Settings()
config_manager = ConfigManager()


def get_settings() -> Settings:
    """Get application settings"""
    return settings


def get_config(key: str = None, default: Any = None) -> Any:
    """Get configuration value"""
    if key is None:
        return config_manager.load_config()
    return config_manager.get(key, default)
