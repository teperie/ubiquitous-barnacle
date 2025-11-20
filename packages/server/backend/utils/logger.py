"""Logging configuration using loguru"""
import sys
import logging
from pathlib import Path
from loguru import logger
from backend.utils.config import get_config


# Store the global logger instance
_logger = None


def setup_logger():
    """Configure logger with file and console output using loguru"""
    global _logger

    # Remove default handler
    logger.remove()

    # Get logging configuration from config.yaml
    log_level = get_config("logging.level", "INFO")
    log_format = get_config(
        "logging.format",
        "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}"
    )
    log_to_file = get_config("logging.log_to_file", True)
    log_file = get_config("logging.log_file", "./data/logs/trading.log")
    rotation = get_config("logging.rotation", "100 MB")
    retention = get_config("logging.retention", "30 days")

    # Console handler with color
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

    # Remove default Python logging handlers and redirect to loguru
    logging.root.handlers = [InterceptHandler()]
    logging.root.setLevel(log_level)

    _logger = logger
    return logger


class InterceptHandler(logging.Handler):
    """
    Intercept standard Python logging and redirect to loguru
    This allows all code using standard logging to output through loguru
    """

    def emit(self, record: logging.LogRecord):
        # Get corresponding loguru level
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        # Find caller from where the log was issued
        frame, _ = logging.findCaller()

        # Log through loguru
        logger.opt(depth=6, exception=record.exc_info).log(
            level, record.getMessage()
        )


# Initialize logger on module import
app_logger = setup_logger()


def get_logger(name: str = None) -> logging.Logger:
    """
    Get a logger instance compatible with standard Python logging

    Args:
        name: Logger name (usually __name__ from calling module)

    Returns:
        A logging.Logger configured to use loguru backend
    """
    return logging.getLogger(name)
