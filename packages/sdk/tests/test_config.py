"""
Tests for MindTrace SDK - Configuration Module

Tests the configure() function and MindTraceConfig dataclass.
"""

import pytest
import os
from unittest.mock import patch


class TestPIIMaskingConfig:
    """Tests for PII masking configuration."""
    
    def test_import(self):
        """Should be able to import config classes."""
        from mindtrace.config import PIIMaskingConfig
        assert PIIMaskingConfig is not None
    
    def test_default_values(self):
        """Should have sensible defaults."""
        from mindtrace.config import PIIMaskingConfig
        
        config = PIIMaskingConfig()
        
        assert config.enabled is False
        assert config.mode == "REDACT"
        assert "email" in config.patterns
        assert "phone" in config.patterns


class TestMindTraceConfig:
    """Tests for MindTraceConfig dataclass."""
    
    def test_import(self):
        """Should be able to import config."""
        from mindtrace.config import MindTraceConfig
        assert MindTraceConfig is not None
    
    def test_default_values(self):
        """Should have sensible defaults."""
        from mindtrace.config import MindTraceConfig
        
        config = MindTraceConfig()
        
        assert config.service_name == "mindtrace-agent"
        assert config.capture_content is False
        assert config.capture_state is False
        assert config.sampling_rate == 1.0
        assert config.otlp_endpoint == "http://localhost:4317"
    
    def test_from_env_defaults(self):
        """from_env should work with no env vars."""
        from mindtrace.config import MindTraceConfig
        
        with patch.dict(os.environ, {}, clear=True):
            config = MindTraceConfig.from_env()
            assert config.service_name == "mindtrace-agent"
    
    def test_from_env_with_vars(self):
        """from_env should read environment variables."""
        from mindtrace.config import MindTraceConfig
        
        env = {
            "MINDTRACE_SERVICE_NAME": "my-service",
            "MINDTRACE_OTLP_ENDPOINT": "http://collector:4317",
            "MINDTRACE_CAPTURE_CONTENT": "true",
            "MINDTRACE_CAPTURE_STATE": "true",
        }
        
        with patch.dict(os.environ, env, clear=True):
            config = MindTraceConfig.from_env()
            
            assert config.service_name == "my-service"
            assert config.otlp_endpoint == "http://collector:4317"
            assert config.capture_content is True
            assert config.capture_state is True


class TestConfigure:
    """Tests for the configure() function."""
    
    def test_import(self):
        """Should be able to import configure."""
        from mindtrace.config import configure
        assert configure is not None
    
    def test_basic_configure(self):
        """configure should set basic options."""
        from mindtrace.config import configure
        
        config = configure(
            service_name="test-service",
            capture_content=True,
            capture_state=True,
        )
        
        assert config.service_name == "test-service"
        assert config.capture_content is True
        assert config.capture_state is True
    
    def test_configure_pii_masking(self):
        """configure should enable PII masking."""
        from mindtrace.config import configure
        
        config = configure(
            service_name="test",
            pii_masking=True,
            pii_mode="PARTIAL",
        )
        
        assert config.pii_masking.enabled is True
        assert config.pii_masking.mode == "PARTIAL"
    
    def test_configure_otlp_endpoint(self):
        """configure should set OTLP endpoint."""
        from mindtrace.config import configure
        
        config = configure(
            service_name="test",
            otlp_endpoint="http://custom:4317",
        )
        
        assert config.otlp_endpoint == "http://custom:4317"
    
    def test_configure_console_output(self):
        """configure should enable console output."""
        from mindtrace.config import configure
        
        config = configure(
            service_name="test",
            console_output=True,
        )
        
        assert config.console_output is True
    
    def test_get_config_returns_configured(self):
        """get_config should return the configured instance."""
        from mindtrace.config import configure, get_config
        
        configure(service_name="get-config-test")
        config = get_config()
        
        assert config.service_name == "get-config-test"
