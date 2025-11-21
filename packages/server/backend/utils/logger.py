"""
Unified Logging Configuration
Single source for all logging configuration using standard Python logging
"""
import sys
import logging
from pathlib import Path
from backend.utils.config import get_config


class UnifiedLoggerFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""

    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
    }
    RESET = '\033[0m'

    def format(self, record):
        log_level = record.levelname

        # Add color to level name
        if sys.platform != 'win32' or hasattr(sys.stdout, '__class__'):
            # Only add colors if output supports it (not Windows command line by default)
            if log_level in self.COLORS:
                record.levelname = f"{self.COLORS[log_level]}{log_level}{self.RESET}"

        return super().format(record)


def setup_logger():
    """
    Configure unified logger from config.yaml

    Sets up:
    - Console output (stdout)
    - File output (./data/logs/trading.log)
    - Proper log levels from config
    - Consistent formatting
    """
    # Get logging configuration from config.yaml
    log_level_str = get_config("logging.level", "INFO")
    log_format = get_config(
        "logging.format",
        "%(asctime)s | %(levelname)-8s | %(name)s:%(funcName)s:%(lineno)d | %(message)s"
    )
    log_to_file = get_config("logging.log_to_file", True)
    log_file = get_config("logging.log_file", "./data/logs/trading.log")

    # Convert log level string to logging constant
    log_level = getattr(logging, log_level_str.upper(), logging.INFO)

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove any existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Create formatter
    formatter = logging.Formatter(log_format)

    # Console handler (stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler
    if log_to_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # Use RotatingFileHandler for log rotation with delay
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=100*1024*1024,  # 100 MB
            backupCount=5,
            encoding='utf-8',
            delay=True  # Delay file opening until first write
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Log initialization message
    logger = logging.getLogger(__name__)
    logger.info(f"Logger initialized with level: {log_level_str}")

    return root_logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Get a logger instance

    Args:
        name: Logger name (usually __name__ from calling module)

    Returns:
        logging.Logger instance
    """
    return logging.getLogger(name)
