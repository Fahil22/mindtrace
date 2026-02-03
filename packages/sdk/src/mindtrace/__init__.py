"""
MindTrace SDK - AI Agent Observability

A Python SDK for capturing AI Agent "Thoughts," "Actions," and "Observations"
in OpenTelemetry-compliant format.

Example:
    >>> from mindtrace import thought, action, observation, MindTracer
    >>> 
    >>> @thought("Planning next steps")
    >>> async def plan_strategy(context):
    ...     return analyze(context)
    >>> 
    >>> @action(tool_name="web_search")
    >>> async def search_web(query: str):
    ...     return search_results
"""

from mindtrace.decorators import thought, action, observation
from mindtrace.context import MindTracer
from mindtrace.config import configure, get_config, MindTraceConfig
from mindtrace.schema import SpanAttributes, OperationType, SpanEvent

__version__ = "0.1.0"

__all__ = [
    # Decorators
    "thought",
    "action", 
    "observation",
    # Context Manager
    "MindTracer",
    # Configuration
    "configure",
    "get_config",
    "MindTraceConfig",
    # Schema
    "SpanAttributes",
    "OperationType",
    "SpanEvent",
    # Version
    "__version__",
]

