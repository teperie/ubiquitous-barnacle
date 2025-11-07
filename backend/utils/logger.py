"""Logging configuration"""
import sys
from pathlib import Path
from loguru import logger
from backend.utils.config import get_config


def setup_logger():
    """Configure logger with file and console output"""

    # Remove default handler
    logger.remove()

    # Get logging configuration
    log_level = get_config("logging.level", "INFO")
    log_format = get_config("logging.format",
                           "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}")
    log_to_file = get_config("logging.log_to_file", True)
    log_file = get_config("logging.log_file", "./data/logs/trading.log")
    rotation = get_config("logging.rotation", "100 MB")
    retention = get_config("logging.retention", "30 days")

    # Console handler
    logger.add(
        sys.stdout,
        format=log_format,
        level=log_level,
        colorize=True
    )

    # File handler
    if log_to_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        logger.add(
            log_file,
            format=log_format,
            level=log_level,
            rotation=rotation,
            retention=retention,
            compression="zip"
        )

    logger.info(f"Logger initialized with level: {log_level}")
    return logger


# Initialize logger
app_logger = setup_logger()


def get_logger(name: str = None):
    """Get logger instance"""
    if name:
        return logger.bind(name=name)
    return logger
