"""
Configuration management for CodeAssist.

Uses pydantic-settings to load configuration from config.yaml with
environment variable overrides.
"""

import os
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class CodeAssistConfig(BaseSettings):
    """
    Configuration for CodeAssist CLI.

    Supports loading from config.yaml and environment variable overrides.
    Environment variables are prefixed with CODEASSIST_ (e.g., CODEASSIST_PROVIDER).
    """

    # LLM Provider Configuration
    provider: str = Field(
        default="ollama",
        description="LLM provider (ollama, openai, anthropic, together, etc.)",
    )
    model_name: str = Field(
        default="llama3",
        description="Model name to use for completions",
    )
    api_key: Optional[str] = Field(
        default=None,
        description="API key for the provider (optional for Ollama)",
    )
    base_url: Optional[str] = Field(
        default="http://localhost:11434",
        description="Base URL for the API endpoint",
    )

    # Context Settings
    context_max_tokens: int = Field(
        default=8000,
        description="Maximum tokens for context window",
    )
    exclude_patterns: list[str] = Field(
        default_factory=lambda: [
            "__pycache__",
            "*.pyc",
            ".git",
            "node_modules",
            "venv",
            "*.md",
            ".env",
            "*.log",
        ],
        description="Patterns to exclude from context indexing",
    )

    # ChromaDB Settings
    chroma_db_path: str = Field(
        default="./chroma_db",
        description="Path to ChromaDB storage directory",
    )

    # Logging Settings
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )
    log_file: str = Field(
        default="./logs/codeassist.log",
        description="Path to log file",
    )

    model_config = SettingsConfigDict(
        env_prefix="CODEASSIST_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "CodeAssistConfig":
        """
        Load configuration from a YAML file.

        Args:
            config_path: Path to config.yaml file. If None, looks in current directory.

        Returns:
            CodeAssistConfig instance with loaded configuration.
        """
        if config_path is None:
            # Look for config.yaml in current directory
            config_path = "config.yaml"

        config_file = Path(config_path)

        if config_file.exists():
            return cls(_env_file=config_file)  # type: ignore[call-arg]
        else:
            # Return default config
            return cls()

    def get_model_string(self) -> str:
        """
        Get the full model string for LiteLLM.

        Returns:
            Model string in format 'provider/model_name'
        """
        return f"{self.provider}/{self.model_name}"

    def get_completion_kwargs(self) -> dict:
        """
        Get kwargs for litellm.completion() call.

        Returns:
            Dictionary of arguments for completion API.
        """
        kwargs = {
            "model": self.get_model_string(),
            "api_base": self.base_url if self.base_url else None,
        }

        if self.api_key:
            kwargs["api_key"] = self.api_key

        return kwargs


# Global config instance (lazy-loaded)
_config: Optional[CodeAssistConfig] = None


def get_config(config_path: Optional[str] = None) -> CodeAssistConfig:
    """
    Get or create the global configuration instance.

    Args:
        config_path: Optional path to config file.

    Returns:
        CodeAssistConfig instance.
    """
    global _config
    if _config is None:
        _config = CodeAssistConfig.load(config_path)
    return _config


def reset_config() -> None:
    """Reset the global config instance (useful for testing)."""
    global _config
    _config = None
