"""
Centralized configuration management
"""

import yaml
from pathlib import Path
from typing import Dict, Any, Optional
import logging
from exceptions import ConfigurationError


class ConfigManager:
    """Singleton configuration manager for application settings"""
    
    _instance: Optional['ConfigManager'] = None
    _config: Optional[Dict[str, Any]] = None
    
    def __new__(cls) -> 'ConfigManager':
        """Ensure single instance of ConfigManager"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize configuration manager"""
        if self._config is None:
            self._load_config()
    
    def _load_config(self) -> None:
        """Load configuration from YAML file"""
        config_path = Path(__file__).parent.parent / 'config' / 'conversions.yaml'
        
        try:
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    self._config = yaml.safe_load(f)
                    logging.info(f"Configuration loaded from {config_path}")
            else:
                # Use default configuration if file doesn't exist
                self._config = self._get_default_config()
                logging.warning(f"Configuration file not found at {config_path}, using defaults")
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'unit_conversions': {
                'flooring': {
                    'ctn_to_sqft': {
                        'default': 25.68,
                        'patterns': []
                    }
                }
            },
            'company_aliases': {},
            'tolerances': {
                'quantity': {
                    'default': 0.01,
                    'strict': 0.001,
                    'loose': 0.05
                },
                'price': {
                    'default': 0.01,
                    'strict': 0.001,
                    'loose': 0.05
                }
            },
            'parsing': {
                'table_detection': {
                    'min_columns': 3,
                    'min_rows': 1
                }
            }
        }
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation
        
        Args:
            key_path: Dot-separated path to config value (e.g., 'tolerances.quantity.default')
            default: Default value if key not found
        
        Returns:
            Configuration value or default
        """
        if self._config is None:
            self._load_config()
        
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_unit_conversions(self) -> Dict[str, Any]:
        """Get unit conversion configuration"""
        return self.get('unit_conversions', {})
    
    def get_company_aliases(self) -> Dict[str, list]:
        """Get company name aliases"""
        return self.get('company_aliases', {})
    
    def get_tolerances(self) -> Dict[str, Dict[str, float]]:
        """Get tolerance settings"""
        return self.get('tolerances', {})
    
    def reload(self) -> None:
        """Reload configuration from file"""
        self._config = None
        self._load_config()


# Global configuration instance
config_manager = ConfigManager()