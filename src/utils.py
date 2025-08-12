"""
Utility functions for PO-SO Compare
"""

import re
import logging
from typing import Any, Optional, Union
from decimal import Decimal, InvalidOperation
from pathlib import Path


def safe_float_conversion(value: Any, default: float = 0.0) -> float:
    """
    Safely convert value to float with error handling
    
    Args:
        value: Value to convert
        default: Default value if conversion fails
    
    Returns:
        Float value or default
    """
    if value is None:
        return default
    
    try:
        if isinstance(value, (int, float)):
            return float(value)
        
        if isinstance(value, str):
            # Clean common formatting from string
            cleaned = value.replace(',', '').replace('$', '').strip()
            
            # Handle percentage values
            if cleaned.endswith('%'):
                cleaned = cleaned[:-1]
                return float(cleaned) / 100 if cleaned else default
            
            return float(cleaned) if cleaned else default
        
        return float(value)
    except (ValueError, TypeError) as e:
        logging.debug(f"Failed to convert '{value}' to float: {e}")
        return default


def safe_decimal_conversion(value: Any, default: str = '0') -> Decimal:
    """
    Safely convert value to Decimal for precise calculations
    
    Args:
        value: Value to convert
        default: Default value as string
    
    Returns:
        Decimal value or default
    """
    try:
        if value is None:
            return Decimal(default)
        
        if isinstance(value, Decimal):
            return value
        
        if isinstance(value, str):
            # Clean common formatting
            cleaned = value.replace(',', '').replace('$', '').strip()
            return Decimal(cleaned) if cleaned else Decimal(default)
        
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as e:
        logging.debug(f"Failed to convert '{value}' to Decimal: {e}")
        return Decimal(default)


def clean_text(text: str) -> str:
    """
    Clean and normalize text
    
    Args:
        text: Text to clean
    
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def extract_sku_from_text(text: str) -> Optional[str]:
    """
    Extract SKU/item code from text
    
    Args:
        text: Text containing potential SKU
    
    Returns:
        Extracted SKU or None
    """
    if not text:
        return None
    
    # Common SKU patterns
    patterns = [
        r'^([A-Z0-9]+-[A-Z0-9]+)',  # Format: ABC123-XYZ
        r'^([A-Z]{2,}\d+[A-Z]*-[A-Z0-9]+)',  # Format: EM819MN-P
        r'^(\d{3,}-\d{3,})',  # Format: 123-456
        r'^([A-Z0-9]{4,})',  # Format: ABCD1234
    ]
    
    for pattern in patterns:
        match = re.match(pattern, text.strip())
        if match:
            return match.group(1)
    
    return None


def normalize_company_name(name: str, aliases: dict) -> str:
    """
    Normalize company name using aliases
    
    Args:
        name: Company name to normalize
        aliases: Dictionary of company aliases
    
    Returns:
        Normalized company name
    """
    if not name:
        return ""
    
    name_lower = name.lower().strip()
    
    for canonical_name, alias_list in aliases.items():
        for alias in alias_list:
            if alias.lower() in name_lower or name_lower in alias.lower():
                return canonical_name
    
    return name


def validate_file_path(file_path: Union[str, Path], must_exist: bool = True) -> Path:
    """
    Validate and convert file path
    
    Args:
        file_path: Path to validate
        must_exist: Whether file must exist
    
    Returns:
        Valid Path object
    
    Raises:
        FileNotFoundError: If file doesn't exist and must_exist is True
        ValueError: If path is invalid
    """
    try:
        path = Path(file_path) if not isinstance(file_path, Path) else file_path
        
        if must_exist and not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        
        return path
    except Exception as e:
        raise ValueError(f"Invalid file path: {file_path}. Error: {e}")


def format_currency(amount: Union[float, Decimal], symbol: str = '$') -> str:
    """
    Format amount as currency string
    
    Args:
        amount: Amount to format
        symbol: Currency symbol
    
    Returns:
        Formatted currency string
    """
    try:
        # Convert to Decimal for precise formatting
        decimal_amount = Decimal(str(amount))
        
        # Format with 2 decimal places and thousands separator
        formatted = f"{decimal_amount:,.2f}"
        
        return f"{symbol}{formatted}"
    except (InvalidOperation, ValueError):
        return f"{symbol}0.00"


def calculate_percentage_difference(value1: float, value2: float) -> float:
    """
    Calculate percentage difference between two values
    
    Args:
        value1: First value
        value2: Second value
    
    Returns:
        Percentage difference (0-100)
    """
    if value1 == value2:
        return 0.0
    
    if value1 == 0 and value2 == 0:
        return 0.0
    
    # Use average as base for percentage calculation
    avg = (abs(value1) + abs(value2)) / 2
    
    if avg == 0:
        return 100.0
    
    diff = abs(value1 - value2)
    return (diff / avg) * 100


def is_numeric_string(text: str) -> bool:
    """
    Check if string represents a numeric value
    
    Args:
        text: String to check
    
    Returns:
        True if string is numeric
    """
    if not text:
        return False
    
    # Remove common formatting
    cleaned = text.replace(',', '').replace('$', '').replace('%', '').strip()
    
    try:
        float(cleaned)
        return True
    except ValueError:
        return False