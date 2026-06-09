"""Tests for configuration management."""

import os
from pathlib import Path

import pytest

from codeassist.config import CodeAssistConfig, get_config, reset_config


class TestCodeAssistConfig:
    """Test cases for CodeAssistConfig class."""

    def setup_method(self):
        """Reset config before each test."""
        reset_config()

    def teardown_method(self):
        """Clean up after each test."""
        reset_config()

    def test_default_config(self):
        """Test default configuration values."""
        config = CodeAssistConfig()
        
        assert config.provider == "ollama"
        assert config.model_name == "llama3"
        assert config.api_key is None
        assert config.base_url == "http://localhost:11434"
        assert config.context_max_tokens == 8000
        assert config.chroma_db_path == "./chroma_db"
        assert config.log_level == "INFO"

    def test_get_model_string(self):
        """Test model string generation."""
        config = CodeAssistConfig(provider="openai", model_name="gpt-4")
        assert config.get_model_string() == "openai/gpt-4"

    def test_get_completion_kwargs(self):
        """Test completion kwargs generation."""
        config = CodeAssistConfig(
            provider="openai",
            model_name="gpt-4",
            api_key="test-key",
            base_url="https://api.openai.com/v1",
        )
        kwargs = config.get_completion_kwargs()
        
        assert kwargs["model"] == "openai/gpt-4"
        assert kwargs["api_key"] == "test-key"
        assert kwargs["api_base"] == "https://api.openai.com/v1"

    def test_exclude_patterns_default(self):
        """Test default exclude patterns."""
        config = CodeAssistConfig()
        assert "__pycache__" in config.exclude_patterns
        assert "*.pyc" in config.exclude_patterns
        assert ".git" in config.exclude_patterns

    def test_env_variable_override(self, monkeypatch):
        """Test environment variable overrides."""
        monkeypatch.setenv("CODEASSIST_PROVIDER", "anthropic")
        monkeypatch.setenv("CODEASSIST_MODEL_NAME", "claude-3-opus")
        monkeypatch.setenv("CODEASSIST_API_KEY", "sk-test-key")
        
        config = CodeAssistConfig()
        
        assert config.provider == "anthropic"
        assert config.model_name == "claude-3-opus"
        assert config.api_key == "sk-test-key"


class TestGetConfig:
    """Test cases for get_config function."""

    def teardown_method(self):
        """Clean up after each test."""
        reset_config()

    def test_get_config_singleton(self):
        """Test that get_config returns same instance."""
        config1 = get_config()
        config2 = get_config()
        assert config1 is config2

    def test_get_config_reset(self):
        """Test that reset_config allows new instance."""
        config1 = get_config()
        reset_config()
        config2 = get_config()
        assert config1 is not config2


class TestConfigLoad:
    """Test cases for loading config from file."""

    def teardown_method(self):
        """Clean up after each test."""
        reset_config()

    def test_load_nonexistent_file(self):
        """Test loading when config file doesn't exist."""
        config = CodeAssistConfig.load("/nonexistent/config.yaml")
        # Should return default config
        assert config.provider == "ollama"

    def test_load_from_temp_file(self, tmp_path):
        """Test loading from a temporary config file."""
        config_content = """
provider: openai
model_name: gpt-4-turbo
api_key: test-key-123
base_url: https://api.openai.com/v1
context_max_tokens: 16000
"""
        config_file = tmp_path / "config.yaml"
        config_file.write_text(config_content)
        
        config = CodeAssistConfig.load(str(config_file))
        
        assert config.provider == "openai"
        assert config.model_name == "gpt-4-turbo"
        assert config.api_key == "test-key-123"
        assert config.context_max_tokens == 16000
