"""
Non-intrusive decorators for AI Agent instrumentation.

Provides @thought, @action, and @observation decorators that automatically
create OTEL-compliant spans with GenAI semantic conventions.
"""

import functools
import asyncio
from typing import Callable, Optional, Any, TypeVar, ParamSpec

from opentelemetry import trace
from opentelemetry.trace import Tracer, Span, SpanKind as OTELSpanKind, StatusCode

from mindtrace.tracer import get_tracer
from mindtrace.config import get_config

P = ParamSpec("P")
T = TypeVar("T")


def thought(
    description: str = "",
    *,
    capture_output: bool = False,
    provider: str = "custom",
    model: Optional[str] = None,
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """
    Decorator for capturing AI agent reasoning/deliberation.
    
    Maps to gen_ai.operation.name = "reasoning" per OTEL semantic conventions.
    Use this to wrap functions that represent the agent's "thinking" process.
    
    Args:
        description: Human-readable description of this thought
        capture_output: Whether to capture the function's return value
        provider: GenAI provider name
        model: Optional model identifier
        
    Returns:
        Decorated function that creates spans automatically
        
    Example:
        >>> @thought("Planning next action")
        >>> async def plan_strategy(context: Dict) -> str:
        ...     return analyze(context)
        
        >>> @thought("Evaluating options", capture_output=True)
        >>> def evaluate_options(options: List[str]) -> str:
        ...     return best_option
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        span_name = f"reasoning {description or func.__name__}"
        
        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(span_name) as span:
                _set_thought_attributes(span, description, func.__name__, provider, model)
                try:
                    result = await func(*args, **kwargs)
                    if capture_output and config.capture_content:
                        _set_output(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(span_name) as span:
                _set_thought_attributes(span, description, func.__name__, provider, model)
                try:
                    result = func(*args, **kwargs)
                    if capture_output and config.capture_content:
                        _set_output(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def action(
    tool_name: str,
    *,
    description: str = "",
    capture_io: bool = False,
    tool_type: str = "function",
    provider: str = "custom",
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """
    Decorator for capturing tool/API executions.
    
    Maps to gen_ai.operation.name = "execute_tool" per OTEL semantic conventions.
    Use this to wrap functions that represent external tool calls or API requests.
    
    Args:
        tool_name: Name of the tool being executed (maps to gen_ai.tool.name)
        description: Human-readable description of this action
        capture_io: Whether to capture input arguments and output
        tool_type: Type of tool (function, extension, datastore)
        provider: GenAI provider name
        
    Returns:
        Decorated function that creates spans automatically
        
    Example:
        >>> @action(tool_name="web_search")
        >>> async def search_web(query: str) -> SearchResult:
        ...     return await search_api.search(query)
        
        >>> @action(tool_name="database_query", capture_io=True)
        >>> def query_database(sql: str) -> List[Dict]:
        ...     return db.execute(sql)
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        span_name = f"execute_tool {tool_name}"
        
        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(
                span_name,
                kind=OTELSpanKind.CLIENT,
            ) as span:
                _set_action_attributes(span, tool_name, description, tool_type, provider)
                
                if capture_io and config.capture_content:
                    _set_tool_arguments(span, args, kwargs)
                
                try:
                    result = await func(*args, **kwargs)
                    if capture_io and config.capture_content:
                        _set_tool_result(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(
                span_name,
                kind=OTELSpanKind.CLIENT,
            ) as span:
                _set_action_attributes(span, tool_name, description, tool_type, provider)
                
                if capture_io and config.capture_content:
                    _set_tool_arguments(span, args, kwargs)
                
                try:
                    result = func(*args, **kwargs)
                    if capture_io and config.capture_content:
                        _set_tool_result(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def observation(
    description: str = "",
    *,
    capture_output: bool = False,
    provider: str = "custom",
) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """
    Decorator for capturing environment observations/feedback.
    
    Maps to gen_ai.operation.name = "observe" (MindTrace extension).
    Use this to wrap functions that capture feedback from the environment
    or results of actions.
    
    Args:
        description: Human-readable description of this observation
        capture_output: Whether to capture the function's return value
        provider: GenAI provider name
        
    Returns:
        Decorated function that creates spans automatically
        
    Example:
        >>> @observation("Parsing API response")
        >>> async def parse_response(response: Response) -> ParsedData:
        ...     return parse(response)
        
        >>> @observation("Evaluating result quality", capture_output=True)
        >>> def evaluate_result(result: Any) -> float:
        ...     return quality_score
    """
    def decorator(func: Callable[P, T]) -> Callable[P, T]:
        span_name = f"observe {description or func.__name__}"
        
        @functools.wraps(func)
        async def async_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(span_name) as span:
                _set_observation_attributes(span, description, func.__name__, provider)
                try:
                    result = await func(*args, **kwargs)
                    if capture_output and config.capture_content:
                        _set_output(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        @functools.wraps(func)
        def sync_wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            tracer = get_tracer()
            config = get_config()
            
            with tracer.start_as_current_span(span_name) as span:
                _set_observation_attributes(span, description, func.__name__, provider)
                try:
                    result = func(*args, **kwargs)
                    if capture_output and config.capture_content:
                        _set_output(span, result)
                    span.set_status(StatusCode.OK)
                    return result
                except Exception as e:
                    _set_error(span, e)
                    raise
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


# -----------------------------------------------------------------------------
# Helper functions for setting span attributes
# -----------------------------------------------------------------------------

def _set_thought_attributes(
    span: Span,
    description: str,
    func_name: str,
    provider: str,
    model: Optional[str],
) -> None:
    """Set attributes for a thought span."""
    span.set_attribute("gen_ai.operation.name", "reasoning")
    span.set_attribute("gen_ai.provider.name", provider)
    span.set_attribute("mindtrace.thought.description", description)
    span.set_attribute("mindtrace.thought.function", func_name)
    if model:
        span.set_attribute("gen_ai.request.model", model)


def _set_action_attributes(
    span: Span,
    tool_name: str,
    description: str,
    tool_type: str,
    provider: str,
) -> None:
    """Set attributes for an action span."""
    span.set_attribute("gen_ai.operation.name", "execute_tool")
    span.set_attribute("gen_ai.provider.name", provider)
    span.set_attribute("gen_ai.tool.name", tool_name)
    span.set_attribute("gen_ai.tool.type", tool_type)
    if description:
        span.set_attribute("mindtrace.action.description", description)


def _set_observation_attributes(
    span: Span,
    description: str,
    func_name: str,
    provider: str,
) -> None:
    """Set attributes for an observation span."""
    span.set_attribute("gen_ai.operation.name", "observe")
    span.set_attribute("gen_ai.provider.name", provider)
    span.set_attribute("mindtrace.observation.description", description)
    span.set_attribute("mindtrace.observation.function", func_name)


def _set_error(span: Span, error: Exception) -> None:
    """Set error status and attributes on span."""
    span.set_status(StatusCode.ERROR, str(error))
    span.set_attribute("error.type", type(error).__name__)
    span.record_exception(error)


def _set_output(span: Span, result: Any) -> None:
    """Set output content on span (with masking if enabled)."""
    from mindtrace.middleware.pii_masking import mask_content
    masked = mask_content(str(result))
    span.set_attribute("mindtrace.output", masked)


def _set_tool_arguments(span: Span, args: tuple, kwargs: dict) -> None:
    """Set tool call arguments on span."""
    from mindtrace.middleware.pii_masking import mask_content
    import json
    
    try:
        # Try to serialize arguments
        arg_data = {"args": [str(a) for a in args], "kwargs": {k: str(v) for k, v in kwargs.items()}}
        masked = mask_content(json.dumps(arg_data))
        span.set_attribute("gen_ai.tool.call.arguments", masked)
    except Exception:
        span.set_attribute("gen_ai.tool.call.arguments", "[serialization error]")


def _set_tool_result(span: Span, result: Any) -> None:
    """Set tool call result on span."""
    from mindtrace.middleware.pii_masking import mask_content
    masked = mask_content(str(result))
    span.set_attribute("gen_ai.tool.call.result", masked)
