"""
Configuration management for MindTrace SDK.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional, TYPE_CHECKING
import os

if TYPE_CHECKING:
    from mindtrace.exporters.base import BaseExporter


@dataclass
class PIIMaskingConfig:
    """Configuration for PII masking."""
    enabled: bool = False
    mode: str = "REDACT"  # REDACT, HASH, PARTIAL
    patterns: List[str] = field(default_factory=lambda: [
        "email", "phone", "ssn", "credit_card"
    ])
    custom_patterns: List[str] = field(default_factory=list)
    exclude_spans: List[str] = field(default_factory=list)


@dataclass
class MindTraceConfig:
    """
    Global configuration for MindTrace SDK.
    
    Attributes:
        service_name: Name of the service for OTEL resource
        exporter: The exporter to use for sending spans
        pii_masking: PII masking configuration
        capture_content: Whether to capture input/output content
        capture_state: Whether to capture state snapshots for time-travel
        auto_instrument: Auto-instrument common AI frameworks
        sampling_rate: Sampling rate for traces (0.0 to 1.0)
    """
    service_name: str = "mindtrace-agent"
    exporter: Optional["BaseExporter"] = None
    pii_masking: PIIMaskingConfig = field(default_factory=PIIMaskingConfig)
    capture_content: bool = False
    capture_state: bool = False
    auto_instrument: bool = True
    sampling_rate: float = 1.0
    
    # OTEL exporter settings
    otlp_endpoint: str = "http://localhost:4317"
    otlp_headers: dict = field(default_factory=dict)
    otlp_insecure: bool = True
    
    # Console output
    console_output: bool = False
    
    @classmethod
    def from_env(cls) -> "MindTraceConfig":
        """Create config from environment variables."""
        return cls(
            service_name=os.getenv("MINDTRACE_SERVICE_NAME", "mindtrace-agent"),
            otlp_endpoint=os.getenv("MINDTRACE_OTLP_ENDPOINT", "http://localhost:4317"),
            capture_content=os.getenv("MINDTRACE_CAPTURE_CONTENT", "false").lower() == "true",
            capture_state=os.getenv("MINDTRACE_CAPTURE_STATE", "false").lower() == "true",
            console_output=os.getenv("MINDTRACE_CONSOLE_OUTPUT", "false").lower() == "true",
            pii_masking=PIIMaskingConfig(
                enabled=os.getenv("MINDTRACE_PII_MASKING", "false").lower() == "true",
                mode=os.getenv("MINDTRACE_PII_MODE", "REDACT"),
            ),
        )


# Global singleton config
_config: Optional[MindTraceConfig] = None


def configure(
    service_name: Optional[str] = None,
    exporter: Optional["BaseExporter"] = None,
    pii_masking: bool = False,
    pii_mode: str = "REDACT",
    capture_content: bool = False,
    capture_state: bool = False,
    otlp_endpoint: Optional[str] = None,
    console_output: bool = False,
    **kwargs: Any,
) -> MindTraceConfig:
    """
    Configure the MindTrace SDK.
    
    Args:
        service_name: Name of the service for OTEL resource
        exporter: Custom exporter instance
        pii_masking: Enable PII masking
        pii_mode: PII masking mode (REDACT, HASH, PARTIAL)
        capture_content: Capture input/output content on spans
        capture_state: Capture state snapshots for time-travel
        otlp_endpoint: OTLP exporter endpoint
        console_output: Enable console span output
        
    Returns:
        The configured MindTraceConfig instance
        
    Example:
        >>> from mindtrace import configure
        >>> configure(
        ...     service_name="my-agent",
        ...     pii_masking=True,
        ...     capture_state=True,
        ... )
    """
    global _config
    
    # Start with env-based config
    _config = MindTraceConfig.from_env()
    
    # Override with explicit values
    if service_name:
        _config.service_name = service_name
    if exporter:
        _config.exporter = exporter
    if otlp_endpoint:
        _config.otlp_endpoint = otlp_endpoint
    
    _config.pii_masking.enabled = pii_masking
    _config.pii_masking.mode = pii_mode
    _config.capture_content = capture_content
    _config.capture_state = capture_state
    _config.console_output = console_output
    
    # Apply additional kwargs
    for key, value in kwargs.items():
        if hasattr(_config, key):
            setattr(_config, key, value)
    
    # Initialize tracer provider
    _initialize_tracer_provider(_config)
    
    return _config


def get_config() -> MindTraceConfig:
    """Get the current configuration, initializing with defaults if needed."""
    global _config
    if _config is None:
        _config = MindTraceConfig.from_env()
        _initialize_tracer_provider(_config)
    return _config


def _initialize_tracer_provider(config: MindTraceConfig) -> None:
    """Initialize the OpenTelemetry tracer provider."""
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    
    # Create resource
    resource = Resource.create({
        "service.name": config.service_name,
        "service.version": "0.1.0",
        "mindtrace.sdk.version": "0.1.0",
    })
    
    # Create tracer provider
    provider = TracerProvider(resource=resource)
    
    # Add exporters
    if config.exporter:
        provider.add_span_processor(
            BatchSpanProcessor(config.exporter.get_otel_exporter())
        )
    else:
        # Default to OTLP exporter
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            otlp_exporter = OTLPSpanExporter(
                endpoint=config.otlp_endpoint,
                insecure=config.otlp_insecure,
            )
            provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        except ImportError:
            # OTLP not available, fall back to console
            config.console_output = True
    
    if config.console_output:
        provider.add_span_processor(
            BatchSpanProcessor(ConsoleSpanExporter())
        )
    
    # Set as global provider
    trace.set_tracer_provider(provider)
