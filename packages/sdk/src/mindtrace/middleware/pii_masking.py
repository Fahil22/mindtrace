"""
PII (Personally Identifiable Information) masking middleware.

Provides configurable detection and redaction of sensitive data
at the collection layer before spans are exported.
"""

import re
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Pattern
import json


class MaskingMode(str, Enum):
    """PII masking modes."""
    REDACT = "REDACT"      # Replace with [REDACTED]
    HASH = "HASH"          # Replace with deterministic hash
    PARTIAL = "PARTIAL"    # Show partial data (e.g., ***@email.com)
    TOKENIZE = "TOKENIZE"  # Replace with reversible token (requires key management)


@dataclass
class PIIMaskingConfig:
    """
    Configuration for PII masking.
    
    Attributes:
        enabled: Whether PII masking is enabled
        mode: The masking mode to use
        patterns: List of built-in pattern names to detect
        custom_patterns: List of custom regex patterns
        exclude_attributes: Attribute keys to exclude from masking
        hash_salt: Salt for hash mode (auto-generated if not provided)
    """
    enabled: bool = False
    mode: MaskingMode = MaskingMode.REDACT
    patterns: List[str] = field(default_factory=lambda: [
        "email", "phone", "ssn", "credit_card", "ip_address"
    ])
    custom_patterns: List[str] = field(default_factory=list)
    exclude_attributes: List[str] = field(default_factory=list)
    hash_salt: str = field(default_factory=lambda: "mindtrace-default-salt")


# Global configuration
_pii_config: Optional[PIIMaskingConfig] = None


# Built-in regex patterns for common PII types
BUILTIN_PATTERNS: Dict[str, Pattern] = {
    # Email addresses
    "email": re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        re.IGNORECASE
    ),
    
    # Phone numbers (various formats)
    "phone": re.compile(
        r'''
        (?:
            # International format
            \+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}
            |
            # Simple format
            \b[0-9]{3}[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b
            |
            # International with country code
            \+[0-9]{1,3}[-.\s]?[0-9]{9,12}
        )
        ''',
        re.VERBOSE
    ),
    
    # Social Security Numbers
    "ssn": re.compile(
        r'\b[0-9]{3}[-\s]?[0-9]{2}[-\s]?[0-9]{4}\b'
    ),
    
    # Credit Card Numbers (major card types)
    "credit_card": re.compile(
        r'''
        \b
        (?:
            # Visa
            4[0-9]{12}(?:[0-9]{3})?
            |
            # Mastercard
            5[1-5][0-9]{14}
            |
            # American Express
            3[47][0-9]{13}
            |
            # Discover
            6(?:011|5[0-9]{2})[0-9]{12}
            |
            # Generic with dashes/spaces
            [0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}
        )
        \b
        ''',
        re.VERBOSE
    ),
    
    # IP Addresses (IPv4)
    "ip_address": re.compile(
        r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'
    ),
    
    # API Keys (common patterns)
    "api_key": re.compile(
        r'''
        \b
        (?:
            # AWS access key
            (?:A3T[A-Z0-9]|AKIA|AGPA|AIDA|AROA|AIPA|ANPA|ANVA|ASIA)[A-Z0-9]{16}
            |
            # Generic API key patterns
            (?:api[_-]?key|apikey|secret[_-]?key|access[_-]?token)['":\s=]+[A-Za-z0-9_\-]{20,}
            |
            # Bearer tokens
            Bearer\s+[A-Za-z0-9_\-\.]+
        )
        ''',
        re.VERBOSE | re.IGNORECASE
    ),
    
    # Names (basic pattern - less reliable)
    "name": re.compile(
        r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b'
    ),
    
    # Addresses (US format - basic)
    "address": re.compile(
        r'\b\d+\s+[A-Za-z]+\s+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Way|Court|Ct)\b',
        re.IGNORECASE
    ),
}


def configure_pii_masking(
    enabled: bool = True,
    mode: str = "REDACT",
    patterns: Optional[List[str]] = None,
    custom_patterns: Optional[List[str]] = None,
    exclude_attributes: Optional[List[str]] = None,
    hash_salt: Optional[str] = None,
) -> PIIMaskingConfig:
    """
    Configure PII masking globally.
    
    Args:
        enabled: Whether to enable PII masking
        mode: Masking mode (REDACT, HASH, PARTIAL)
        patterns: List of built-in pattern names to use
        custom_patterns: List of custom regex patterns
        exclude_attributes: Attribute keys to exclude from masking
        hash_salt: Salt for hash mode
        
    Returns:
        The configured PIIMaskingConfig
        
    Example:
        >>> from mindtrace.middleware.pii_masking import configure_pii_masking
        >>> 
        >>> configure_pii_masking(
        ...     enabled=True,
        ...     mode="HASH",
        ...     patterns=["email", "phone", "credit_card"],
        ...     custom_patterns=[r"\\bCUST-[0-9]{6}\\b"],  # Custom customer ID
        ... )
    """
    global _pii_config
    
    try:
        masking_mode = MaskingMode(mode.upper())
    except ValueError:
        masking_mode = MaskingMode.REDACT
    
    _pii_config = PIIMaskingConfig(
        enabled=enabled,
        mode=masking_mode,
        patterns=patterns or ["email", "phone", "ssn", "credit_card", "ip_address"],
        custom_patterns=custom_patterns or [],
        exclude_attributes=exclude_attributes or [],
        hash_salt=hash_salt or "mindtrace-default-salt",
    )
    
    return _pii_config


def get_pii_config() -> PIIMaskingConfig:
    """Get current PII masking configuration."""
    global _pii_config
    if _pii_config is None:
        _pii_config = PIIMaskingConfig()
    return _pii_config


def mask_content(
    content: str,
    config: Optional[PIIMaskingConfig] = None,
) -> str:
    """
    Mask PII in content string.
    
    Args:
        content: The content to mask
        config: Optional config override
        
    Returns:
        Content with PII masked according to configuration
        
    Example:
        >>> mask_content("Contact john@example.com for details")
        "Contact [REDACTED] for details"
    """
    cfg = config or get_pii_config()
    
    if not cfg.enabled:
        return content
    
    masked = content
    
    # Apply built-in patterns
    for pattern_name in cfg.patterns:
        if pattern_name in BUILTIN_PATTERNS:
            pattern = BUILTIN_PATTERNS[pattern_name]
            masked = _apply_mask(masked, pattern, cfg.mode, cfg.hash_salt, pattern_name)
    
    # Apply custom patterns
    for custom_pattern in cfg.custom_patterns:
        try:
            pattern = re.compile(custom_pattern)
            masked = _apply_mask(masked, pattern, cfg.mode, cfg.hash_salt, "custom")
        except re.error:
            # Invalid regex, skip
            pass
    
    return masked


def mask_dict(
    data: Dict[str, Any],
    config: Optional[PIIMaskingConfig] = None,
) -> Dict[str, Any]:
    """
    Mask PII in dictionary values.
    
    Args:
        data: Dictionary to mask
        config: Optional config override
        
    Returns:
        Dictionary with PII masked in string values
    """
    cfg = config or get_pii_config()
    
    if not cfg.enabled:
        return data
    
    result = {}
    for key, value in data.items():
        # Skip excluded attributes
        if key in cfg.exclude_attributes:
            result[key] = value
            continue
        
        if isinstance(value, str):
            result[key] = mask_content(value, cfg)
        elif isinstance(value, dict):
            result[key] = mask_dict(value, cfg)
        elif isinstance(value, list):
            result[key] = [
                mask_content(v, cfg) if isinstance(v, str)
                else mask_dict(v, cfg) if isinstance(v, dict)
                else v
                for v in value
            ]
        else:
            result[key] = value
    
    return result


def mask_json(
    json_str: str,
    config: Optional[PIIMaskingConfig] = None,
) -> str:
    """
    Mask PII in JSON string.
    
    Args:
        json_str: JSON string to mask
        config: Optional config override
        
    Returns:
        JSON string with PII masked
    """
    try:
        data = json.loads(json_str)
        masked_data = mask_dict(data, config)
        return json.dumps(masked_data)
    except json.JSONDecodeError:
        # Not valid JSON, treat as plain string
        return mask_content(json_str, config)


def _apply_mask(
    content: str,
    pattern: Pattern,
    mode: MaskingMode,
    salt: str,
    pattern_name: str,
) -> str:
    """Apply masking to matches of a pattern."""
    
    def replacer(match: re.Match) -> str:
        original = match.group(0)
        
        if mode == MaskingMode.REDACT:
            return f"[REDACTED:{pattern_name}]"
        
        elif mode == MaskingMode.HASH:
            # Deterministic hash
            hash_input = f"{salt}:{original}"
            hash_value = hashlib.sha256(hash_input.encode()).hexdigest()[:12]
            return f"[HASH:{hash_value}]"
        
        elif mode == MaskingMode.PARTIAL:
            # Show partial data
            length = len(original)
            if length <= 4:
                return "*" * length
            elif pattern_name == "email" and "@" in original:
                # Show domain for email
                at_idx = original.index("@")
                return "*" * at_idx + original[at_idx:]
            elif pattern_name == "phone" and length >= 4:
                # Show last 4 digits
                return "*" * (length - 4) + original[-4:]
            elif pattern_name == "credit_card" and length >= 4:
                # Show last 4 digits
                return "*" * (length - 4) + original[-4:]
            else:
                # Show first and last character
                return original[0] + "*" * (length - 2) + original[-1]
        
        else:
            return f"[REDACTED:{pattern_name}]"
    
    return pattern.sub(replacer, content)


def create_masking_processor(
    config: Optional[PIIMaskingConfig] = None,
) -> Callable[[str], str]:
    """
    Create a masking processor function with fixed configuration.
    
    Useful for creating a processor to be used in span processing pipelines.
    
    Args:
        config: PII masking configuration
        
    Returns:
        A function that masks content
    """
    cfg = config or get_pii_config()
    
    def processor(content: str) -> str:
        return mask_content(content, cfg)
    
    return processor
