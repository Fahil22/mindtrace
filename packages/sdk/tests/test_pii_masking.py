"""
Tests for MindTrace SDK - PII Masking Middleware

Tests the PII detection and masking functionality.
"""

import pytest

from mindtrace.middleware.pii_masking import (
    PIIMaskingConfig,
    MaskingMode,
    configure_pii_masking,
    mask_content,
    mask_dict,
    mask_json,
    get_pii_config,
    BUILTIN_PATTERNS,
)


class TestMaskingMode:
    """Tests for MaskingMode enum."""
    
    def test_mode_values(self):
        """Should have standard masking modes."""
        assert MaskingMode.REDACT.value == "REDACT"
        assert MaskingMode.HASH.value == "HASH"
        assert MaskingMode.PARTIAL.value == "PARTIAL"


class TestPIIMaskingConfig:
    """Tests for PII masking configuration."""
    
    def test_default_values(self):
        """Should have sensible defaults."""
        config = PIIMaskingConfig()
        
        assert config.enabled is False
        assert config.mode == MaskingMode.REDACT
        assert "email" in config.patterns
        assert "phone" in config.patterns
    
    def test_custom_patterns(self):
        """Should support custom patterns."""
        config = PIIMaskingConfig(
            enabled=True,
            mode=MaskingMode.HASH,
            custom_patterns=[r"\b[A-Z]{2}\d{6}\b"],  # Custom ID pattern
        )
        
        assert config.enabled is True
        assert config.mode == MaskingMode.HASH
        assert len(config.custom_patterns) == 1


class TestConfigurePIIMasking:
    """Tests for configure_pii_masking function."""
    
    def test_configure_default(self):
        """Should configure with defaults."""
        config = configure_pii_masking()
        assert config.mode == MaskingMode.REDACT
    
    def test_configure_mode(self):
        """Should configure specific mode."""
        config = configure_pii_masking(mode="HASH")
        assert config.mode == MaskingMode.HASH
        
        config = configure_pii_masking(mode="PARTIAL")
        assert config.mode == MaskingMode.PARTIAL
    
    def test_configure_patterns(self):
        """Should configure with custom patterns."""
        config = configure_pii_masking(
            enabled=True,
            patterns=["email", "phone"],
            custom_patterns=[r"\b[A-Z]{3}\d{4}\b"],  # Custom ID pattern
        )
        
        assert config.enabled is True
        assert "email" in config.patterns


class TestBuiltinPatterns:
    """Tests for built-in PII patterns."""
    
    def test_email_pattern(self):
        """Should detect email addresses."""
        pattern = BUILTIN_PATTERNS["email"]
        
        # Should match
        assert pattern.search("user@example.com")
        assert pattern.search("name.last@company.co.uk")
        
        # Should not match
        assert not pattern.search("not-an-email")
    
    def test_phone_pattern(self):
        """Should detect phone numbers."""
        pattern = BUILTIN_PATTERNS["phone"]
        
        # Should match
        assert pattern.search("+1-555-123-4567")
        assert pattern.search("555-123-4567")
        assert pattern.search("555.123.4567")
    
    def test_ssn_pattern(self):
        """Should detect SSN patterns."""
        pattern = BUILTIN_PATTERNS["ssn"]
        
        assert pattern.search("123-45-6789")
        assert pattern.search("123 45 6789")
    
    def test_credit_card_pattern(self):
        """Should detect credit card numbers."""
        pattern = BUILTIN_PATTERNS["credit_card"]
        
        # Visa test number
        assert pattern.search("4111111111111111")


class TestMaskContent:
    """Tests for mask_content function."""
    
    def test_mask_disabled_passthrough(self):
        """Should pass through when disabled."""
        config = PIIMaskingConfig(enabled=False)
        text = "Email: user@example.com"
        result = mask_content(text, config)
        
        assert result == text
    
    def test_mask_email_redact(self):
        """Should mask email with REDACT mode."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        text = "Contact: user@example.com"
        result = mask_content(text, config)
        
        assert "user@example.com" not in result
        assert "[REDACTED" in result
    
    def test_mask_phone_redact(self):
        """Should mask phone numbers."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        text = "Call 555-123-4567 for info"
        result = mask_content(text, config)
        
        assert "555-123-4567" not in result
        assert "[REDACTED" in result
    
    def test_mask_hash_mode(self):
        """HASH mode should replace with deterministic hash."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.HASH)
        text = "Email: test@test.com"
        result = mask_content(text, config)
        
        assert "test@test.com" not in result
        assert "[HASH:" in result
    
    def test_mask_partial_mode(self):
        """PARTIAL mode should partially mask values."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.PARTIAL)
        text = "Email: user@example.com"
        result = mask_content(text, config)
        
        assert "user@example.com" not in result
        # Partial mask shows domain for email
        assert "@example.com" in result
    
    def test_mask_multiple_types(self):
        """Should mask multiple PII types."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        text = "Contact customer@example.com or call 555-123-4567"
        result = mask_content(text, config)
        
        assert "customer@example.com" not in result
        assert "555-123-4567" not in result
    
    def test_preserves_non_pii(self):
        """Should preserve content without PII."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        text = "This is a normal message without sensitive data."
        result = mask_content(text, config)
        
        # No PII patterns, so text mostly unchanged (except possible false positives)
        assert "normal message" in result


class TestMaskDict:
    """Tests for mask_dict function."""
    
    def test_mask_dict_values(self):
        """Should mask dictionary values."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "notes": "Contact at 555-123-4567",
        }
        
        result = mask_dict(data, config)
        
        assert "john@example.com" not in result["email"]
        assert "555-123-4567" not in result["notes"]
    
    def test_mask_nested_dict(self):
        """Should mask nested structures."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        data = {
            "user": {
                "contact": {
                    "email": "nested@example.com",
                    "phone": "555-999-0000",
                }
            }
        }
        
        result = mask_dict(data, config)
        
        assert "nested@example.com" not in result["user"]["contact"]["email"]
        assert "555-999-0000" not in result["user"]["contact"]["phone"]
    
    def test_mask_list_values(self):
        """Should mask list contents."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        data = {
            "emails": ["a@b.com", "c@d.com"],
        }
        
        result = mask_dict(data, config)
        
        assert "a@b.com" not in str(result["emails"])
        assert "c@d.com" not in str(result["emails"])
    
    def test_exclude_attributes(self):
        """Should exclude specified attributes."""
        config = PIIMaskingConfig(
            enabled=True,
            mode=MaskingMode.REDACT,
            exclude_attributes=["email"],
        )
        data = {
            "email": "keep@example.com",
            "phone": "555-111-2222",
        }
        
        result = mask_dict(data, config)
        
        # Email should be preserved (excluded)
        assert result["email"] == "keep@example.com"
        # Phone should be masked
        assert "555-111-2222" not in result["phone"]


class TestMaskJson:
    """Tests for mask_json function."""
    
    def test_mask_json_string(self):
        """Should mask PII in JSON string."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        json_str = '{"email": "test@example.com", "name": "Test"}'
        result = mask_json(json_str, config)
        
        assert "test@example.com" not in result
    
    def test_invalid_json_fallback(self):
        """Should treat invalid JSON as plain string."""
        config = PIIMaskingConfig(enabled=True, mode=MaskingMode.REDACT)
        text = "Not JSON: user@example.com"
        result = mask_json(text, config)
        
        assert "user@example.com" not in result
