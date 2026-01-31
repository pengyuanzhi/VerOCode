"""
Logging configuration for VerOCode Analyzer
"""

import logging
import sys
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler

# Console instance for rich output
_console = Console()


def get_logger(name: str, level: int = logging.INFO, rich: bool = True) -> logging.Logger:
    """
    Get a configured logger instance

    Args:
        name: Logger name
        level: Logging level (default: INFO)
        rich: Use RichHandler for colored output (default: True)

    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)

    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger

    logger.setLevel(level)

    if rich:
        # Use RichHandler for colored output
        handler = RichHandler(
            console=_console,
            show_time=True,
            show_path=False,
            rich_tracebacks=True,
            tracebacks_show_locals=True,
        )
        handler.setFormatter(logging.Formatter("%(message)s", datefmt="[%X]"))
    else:
        # Standard handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )

    logger.addHandler(handler)
    return logger


def set_log_level(level: int, logger_name: Optional[str] = None) -> None:
    """
    Set the log level for a logger

    Args:
        level: Logging level
        logger_name: Logger name (None for root logger)
    """
    if logger_name:
        logger = logging.getLogger(logger_name)
    else:
        logger = logging.getLogger()
    logger.setLevel(level)
