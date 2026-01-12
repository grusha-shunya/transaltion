"""
Configuration management utilities.
Loads configuration from YAML file and environment variables.
"""

import os
import yaml
from typing import Dict, Any
from pathlib import Path


class Config:
    """Configuration manager."""
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration.
        
        Args:
            config_path: Path to config.yaml file (default: ./config.yaml)
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config.yaml"
        
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from YAML file."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}
        
        # Override with environment variables
        self._override_with_env()
    
    def _override_with_env(self):
        """Override config values with environment variables."""
        # API config
        if os.getenv("API_HOST"):
            self._set_nested("api.host", os.getenv("API_HOST"))
        if os.getenv("API_PORT"):
            self._set_nested("api.port", int(os.getenv("API_PORT")))
        
        # ASR config
        if os.getenv("ASR_MODEL_PATH"):
            self._set_nested("asr.model_path", os.getenv("ASR_MODEL_PATH"))
        if os.getenv("ASR_HINDI_MODEL_PATH"):
            self._set_nested("asr.hindi_model_path", os.getenv("ASR_HINDI_MODEL_PATH"))
        if os.getenv("ASR_MULTILINGUAL_MODEL_PATH"):
            self._set_nested("asr.multilingual_model_path", os.getenv("ASR_MULTILINGUAL_MODEL_PATH"))
        if os.getenv("ASR_MULTILINGUAL_LANGUAGES"):
            # Parse comma-separated list
            langs = [lang.strip() for lang in os.getenv("ASR_MULTILINGUAL_LANGUAGES").split(",")]
            self._set_nested("asr.multilingual_languages", langs)
        if os.getenv("ASR_DEVICE"):
            self._set_nested("asr.device", os.getenv("ASR_DEVICE"))
        
        # Translation config
        if os.getenv("TRANSLATION_MODEL_PATH"):
            self._set_nested("translation.model_path", os.getenv("TRANSLATION_MODEL_PATH"))
        if os.getenv("TRANSLATION_TOKENIZER_NAME"):
            self._set_nested("translation.tokenizer_name", os.getenv("TRANSLATION_TOKENIZER_NAME"))
        
        # TTS config
        if os.getenv("CARTESIA_API_KEY"):
            self._set_nested("tts.api_key", os.getenv("CARTESIA_API_KEY"))
        if os.getenv("CARTESIA_API_VERSION"):
            self._set_nested("tts.api_version", os.getenv("CARTESIA_API_VERSION"))
    
    def _set_nested(self, key_path: str, value: Any):
        """Set nested dictionary value using dot notation."""
        keys = key_path.split('.')
        d = self._config
        for key in keys[:-1]:
            if key not in d:
                d[key] = {}
            d = d[key]
        d[keys[-1]] = value
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated key path (e.g., "api.host")
            default: Default value if key not found
        
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        d = self._config
        for key in keys:
            if isinstance(d, dict) and key in d:
                d = d[key]
            else:
                return default
        return d
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """
        Get entire configuration section.
        
        Args:
            section: Section name (e.g., "api", "asr")
        
        Returns:
            Dictionary with section configuration
        """
        return self._config.get(section, {})


# Global config instance
_config_instance: Config = None


def get_config(config_path: str = None) -> Config:
    """
    Get global configuration instance.
    
    Args:
        config_path: Optional path to config file
    
    Returns:
        Config instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config(config_path)
    return _config_instance

