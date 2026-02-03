"""
Core tracer management for MindTrace SDK.

Provides the TracerProvider wrapper and span management utilities.
"""

from typing import Any, Dict, Optional
from contextlib import contextmanager
import uuid

from opentelemetry import trace
from opentelemetry.trace import Tracer, Span, SpanKind as OTELSpanKind

from mindtrace.schema import OperationType, SpanKind


_tracer: Optional[Tracer] = None


def get_tracer(name: str = "mindtrace-sdk", version: str = "0.1.0") -> Tracer:
    """
    Get the MindTrace tracer instance.
    
    This is a convenience function that returns the OpenTelemetry tracer
    configured for MindTrace instrumentation.
    
    Args:
        name: Tracer name (typically the instrumentation library name)
        version: Tracer version
        
    Returns:
        OpenTelemetry Tracer instance
    """
    global _tracer
    if _tracer is None:
        _tracer = trace.get_tracer(name, version)
    return _tracer


def reset_tracer() -> None:
    """Reset the global tracer (useful for testing)."""
    global _tracer
    _tracer = None


def get_current_span() -> Optional[Span]:
    """Get the current active span."""
    return trace.get_current_span()


def get_current_trace_id() -> Optional[str]:
    """Get the current trace ID as a hex string."""
    span = get_current_span()
    if span and span.get_span_context().is_valid:
        return format(span.get_span_context().trace_id, '032x')
    return None


def get_current_span_id() -> Optional[str]:
    """Get the current span ID as a hex string."""
    span = get_current_span()
    if span and span.get_span_context().is_valid:
        return format(span.get_span_context().span_id, '016x')
    return None


def generate_session_id() -> str:
    """Generate a unique session ID for an agent run."""
    return uuid.uuid4().hex


def map_span_kind(kind: SpanKind) -> OTELSpanKind:
    """Map MindTrace SpanKind to OpenTelemetry SpanKind."""
    mapping = {
        SpanKind.CLIENT: OTELSpanKind.CLIENT,
        SpanKind.SERVER: OTELSpanKind.SERVER,
        SpanKind.INTERNAL: OTELSpanKind.INTERNAL,
        SpanKind.PRODUCER: OTELSpanKind.PRODUCER,
        SpanKind.CONSUMER: OTELSpanKind.CONSUMER,
    }
    return mapping.get(kind, OTELSpanKind.INTERNAL)


@contextmanager
def start_span(
    name: str,
    operation_type: OperationType,
    kind: SpanKind = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
    agent_id: Optional[str] = None,
):
    """
    Start a new span with MindTrace conventions.
    
    This is a low-level context manager for creating spans with
    proper OTEL GenAI semantic conventions.
    
    Args:
        name: Span name
        operation_type: The gen_ai.operation.name value
        kind: Span kind (CLIENT, INTERNAL, etc.)
        attributes: Additional attributes
        agent_id: Optional agent ID
        
    Yields:
        The active span
        
    Example:
        >>> with start_span("Planning", OperationType.REASONING) as span:
        ...     span.set_attribute("custom.key", "value")
        ...     do_planning()
    """
    tracer = get_tracer()
    
    base_attrs = {
        "gen_ai.operation.name": operation_type.value,
    }
    if agent_id:
        base_attrs["mindtrace.agent.id"] = agent_id
    
    if attributes:
        base_attrs.update(attributes)
    
    with tracer.start_as_current_span(
        name,
        kind=map_span_kind(kind),
        attributes=base_attrs,
    ) as span:
        yield span
