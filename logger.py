import logging
from logging.handlers import RotatingFileHandler
import os
from rich.logging import RichHandler
from constants import LOGS_DIR

def setup_logger(name: str) -> logging.Logger:
    """
    Configures a logger with both Rich terminal output and rotating file storage.
    Ensures logs do not consume infinite disk space.
    """
    if not os.path.exists(LOGS_DIR):
        os.makedirs(LOGS_DIR, exist_ok=True)

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # Prevent duplicate handlers if instantiated multiple times
    if logger.hasHandlers():
        logger.handlers.clear()

    # Formatter for log files
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s"
    )

    # 1. Rotating File Handler (Max 5MB per file, keeps 3 backups)
    log_file = os.path.join(LOGS_DIR, "automation.log")
    file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=3)
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(file_formatter)

    # 2. Rich Console Handler for standard output
    console_handler = RichHandler(rich_tracebacks=True, markup=True)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter("%(message)s")
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

# Expose a default system logger
sys_logger = setup_logger("system")