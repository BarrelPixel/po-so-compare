"""
Logging configuration for PO-SO Compare
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


def setup_logger(
    name: str,
    log_file: Optional[str] = None,
    level: int = logging.INFO,
    format_string: Optional[str] = None
) -> logging.Logger:
    """
    Setup a logger with console and optional file output
    
    Args:
        name: Logger name
        log_file: Optional log file path
        level: Logging level
        format_string: Custom format string
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    # Avoid adding handlers multiple times
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # Default format
    if format_string is None:
        format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    formatter = logging.Formatter(format_string)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        # Create log directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get or create a logger
    
    Args:
        name: Logger name
    
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


class LogContext:
    """Context manager for temporary log level changes"""
    
    def __init__(self, logger: logging.Logger, level: int):
        self.logger = logger
        self.new_level = level
        self.original_level = logger.level
    
    def __enter__(self):
        self.logger.setLevel(self.new_level)
        return self.logger
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logger.setLevel(self.original_level)


def setup_application_logging(
    log_dir: str = "logs",
    debug: bool = False
) -> None:
    """
    Setup logging for the entire application
    
    Args:
        log_dir: Directory for log files
        debug: Enable debug logging
    """
    level = logging.DEBUG if debug else logging.INFO
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Main application logger
    app_log = Path(log_dir) / f"po_so_compare_{timestamp}.log"
    setup_logger(
        'po_so_compare',
        log_file=str(app_log),
        level=level,
        format_string='%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    
    # PDF parser logger
    pdf_log = Path(log_dir) / f"pdf_extraction_{timestamp}.log"
    setup_logger(
        'pdf_parser',
        log_file=str(pdf_log),
        level=level
    )
    
    # Comparator logger
    compare_log = Path(log_dir) / f"comparison_{timestamp}.log"
    setup_logger(
        'comparator',
        log_file=str(compare_log),
        level=level
    )
    
    # Set third-party library logging levels
    logging.getLogger('pdfplumber').setLevel(logging.WARNING)
    logging.getLogger('PIL').setLevel(logging.WARNING)