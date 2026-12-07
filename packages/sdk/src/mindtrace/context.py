"""
Context manager-based API for flexible instrumentation.

Provides the MindTracer class for explicit span management with
support for state capturing and time-travel debugging.
"""

import copy
from contextlib import contextmanager
from typing import Any, Dict, Generator, Optional
import uuid

from opentelemetry import trace
from opentelemetry.trace import Tracer, Span, SpanKind as OTELSpanKind, StatusCode

from mindtrace.tracer import get_tracer
from mindtrace.config import get_config


class MindTracer:
    """
    High-level context manager API for MindTrace instrumentation.
    
    Provides explicit control over span creation and nesting, with
    support for state management and time-travel snapshots.
    
    Attributes:
        agent_id: Unique identifier for the agent
        session_id: Unique identifier for this tracing session
        provider: GenAI provider name
        model: Optional model identifier
        capture_state: Whether to capture state snapshots
        
    Example:
        >>> with MindTracer(agent_id="my-agent") as tracer:
        ...     with tracer.thought("Analyzing user input"):
        ...         intent = analyze(user_input)
        ...         tracer.update_state("intent", intent)
        ...     
        ...     with tracer.action("Making API call", tool_name="weather_api"):
        ...         weather = get_weather(intent.location)
        ...         tracer.update_state("weather", weather)
        ...     
        ...     with tracer.observation("Formatting response"):
        ...         response = format_response(weather)
    """
    
    def __init__(
        self,
        agent_id: str = "default",
        session_id: Optional[str] = None,
        provider: str = "custom",
        model: Optional[str] = None,
        capture_state: bool = False,
    ):
        """
        Initialize a MindTracer instance.
        
        Args:
            agent_id: Unique identifier for the agent
            session_id: Unique identifier for this session (auto-generated if not provided)
            provider: GenAI provider name (e.g., "openai", "anthropic")
            model: Optional model identifier
            capture_state: Whether to capture state snapshots for time-travel
        """
        self.agent_id = agent_id
        self.session_id = session_id or uuid.uuid4().hex
        self.provider = provider
        self.model = model
        self.capture_state = capture_state
        
        self._tracer: Tracer = get_tracer()
        self._root_span: Optional[Span] = None
        self._state: Dict[str, Any] = {}
        self._state_history: list = []
    
    def __enter__(self) -> "MindTracer":
        """Start the root agent session span."""
        self._root_span = self._tracer.start_span(
            f"agent_session {self.agent_id}",
            attributes={
                "mindtrace.agent.id": self.agent_id,
                "mindtrace.session.id": self.session_id,
                "gen_ai.provider.name": self.provider,
            }
        )
        # Set as current span context
        self._token = trace.use_span(self._root_span, end_on_exit=False)
        self._token.__enter__()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """End the root agent session span."""
        if self._root_span:
            if exc_type:
                self._root_span.set_status(StatusCode.ERROR, str(exc_val))
                self._root_span.record_exception(exc_val)
            else:
                self._root_span.set_status(StatusCode.OK)
            
            # Add final state as attribute
            if self.capture_state and self._state:
                import json
                try:
                    self._root_span.set_attribute(
                        "mindtrace.final.state",
                        json.dumps(self._state, default=str)
                    )
                except Exception:
                    pass
            
            self._token.__exit__(exc_type, exc_val, exc_tb)
            self._root_span.end()
    
    @contextmanager
    def thought(
        self,
        description: str,
        *,
        capture_output: bool = False,
    ) -> Generator[Span, None, None]:
        """
        Create a thought/reasoning span.
        
        Args:
            description: Human-readable description of the thought
            capture_output: Whether to capture span output
            
        Yields:
            The active span for additional attribute setting
            
        Example:
            >>> with tracer.thought("Analyzing intent"):
            ...     intent = analyze(input)
            ...     tracer.update_state("intent", intent)
        """
        span_name = f"reasoning {description}"
        
        with self._tracer.start_as_current_span(span_name) as span:
            span.set_attribute("gen_ai.operation.name", "reasoning")
            span.set_attribute("gen_ai.provider.name", self.provider)
            span.set_attribute("mindtrace.agent.id", self.agent_id)
            span.set_attribute("mindtrace.thought.description", description)
            
            if self.model:
                span.set_attribute("gen_ai.request.model", self.model)
            
            if self.capture_state:
                self._capture_state_snapshot(span, "before")
            
            try:
                yield span
                span.set_status(StatusCode.OK)
                
                if self.capture_state:
                    self._capture_state_snapshot(span, "after")
                    
            except Exception as e:
                span.set_status(StatusCode.ERROR, str(e))
                span.set_attribute("error.type", type(e).__name__)
                span.record_exception(e)
                raise
    
    @contextmanager
    def action(
        self,
        description: str,
        *,
        tool_name: str,
        tool_type: str = "function",
        capture_io: bool = False,
    ) -> Generator[Span, None, None]:
        """
        Create an action/tool-execution span.
        
        Args:
            description: Human-readable description of the action
            tool_name: Name of the tool being executed
            tool_type: Type of tool (function, extension, datastore)
            capture_io: Whether to capture input/output
            
        Yields:
            The active span for additional attribute setting
            
        Example:
            >>> with tracer.action("Fetching weather", tool_name="weather_api"):
            ...     weather = api.get_weather(location)
            ...     tracer.update_state("weather", weather)
        """
        span_name = f"execute_tool {tool_name}"
        
        with self._tracer.start_as_current_span(
            span_name,
            kind=OTELSpanKind.CLIENT,
        ) as span:
            span.set_attribute("gen_ai.operation.name", "execute_tool")
            span.set_attribute("gen_ai.provider.name", self.provider)
            span.set_attribute("gen_ai.tool.name", tool_name)
            span.set_attribute("gen_ai.tool.type", tool_type)
            span.set_attribute("mindtrace.agent.id", self.agent_id)
            span.set_attribute("mindtrace.action.description", description)
            
            if self.capture_state:
                self._capture_state_snapshot(span, "before")
            
            try:
                yield span
                span.set_status(StatusCode.OK)
                
                if self.capture_state:
                    self._capture_state_snapshot(span, "after")
                    
            except Exception as e:
                span.set_status(StatusCode.ERROR, str(e))
                span.set_attribute("error.type", type(e).__name__)
                span.record_exception(e)
                raise
    
    @contextmanager
    def observation(
        self,
        description: str,
        *,
        capture_output: bool = False,
    ) -> Generator[Span, None, None]:
        """
        Create an observation span.
        
        Args:
            description: Human-readable description of the observation
            capture_output: Whether to capture span output
            
        Yields:
            The active span for additional attribute setting
            
        Example:
            >>> with tracer.observation("Parsing response"):
            ...     parsed = parse(response)
            ...     tracer.update_state("parsed", parsed)
        """
        span_name = f"observe {description}"
        
        with self._tracer.start_as_current_span(span_name) as span:
            span.set_attribute("gen_ai.operation.name", "observe")
            span.set_attribute("gen_ai.provider.name", self.provider)
            span.set_attribute("mindtrace.agent.id", self.agent_id)
            span.set_attribute("mindtrace.observation.description", description)
            
            if self.capture_state:
                self._capture_state_snapshot(span, "before")
            
            try:
                yield span
                span.set_status(StatusCode.OK)
                
                if self.capture_state:
                    self._capture_state_snapshot(span, "after")
                    
            except Exception as e:
                span.set_status(StatusCode.ERROR, str(e))
                span.set_attribute("error.type", type(e).__name__)
                span.record_exception(e)
                raise
    
    @contextmanager
    def span(
        self,
        name: str,
        *,
        operation_type: str = "chat",
        kind: str = "INTERNAL",
        attributes: Optional[Dict[str, Any]] = None,
    ) -> Generator[Span, None, None]:
        """
        Create a custom span with full control over attributes.
        
        Args:
            name: Span name
            operation_type: The gen_ai.operation.name value
            kind: Span kind (INTERNAL, CLIENT, SERVER, etc.)
            attributes: Additional attributes
            
        Yields:
            The active span
        """
        kind_map = {
            "INTERNAL": OTELSpanKind.INTERNAL,
            "CLIENT": OTELSpanKind.CLIENT,
            "SERVER": OTELSpanKind.SERVER,
            "PRODUCER": OTELSpanKind.PRODUCER,
            "CONSUMER": OTELSpanKind.CONSUMER,
        }
        otel_kind = kind_map.get(kind.upper(), OTELSpanKind.INTERNAL)
        
        with self._tracer.start_as_current_span(name, kind=otel_kind) as span:
            span.set_attribute("gen_ai.operation.name", operation_type)
            span.set_attribute("gen_ai.provider.name", self.provider)
            span.set_attribute("mindtrace.agent.id", self.agent_id)
            
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(key, value)
            
            try:
                yield span
                span.set_status(StatusCode.OK)
            except Exception as e:
                span.set_status(StatusCode.ERROR, str(e))
                span.set_attribute("error.type", type(e).__name__)
                span.record_exception(e)
                raise
    
    def update_state(self, key: str, value: Any) -> None:
        """
        Update the internal agent state.
        
        State is captured in snapshots at span boundaries when
        capture_state is enabled, enabling time-travel debugging.
        
        Args:
            key: State key
            value: State value
        """
        self._state[key] = value
    
    def get_state(self, key: Optional[str] = None) -> Any:
        """
        Get current state or a specific state value.
        
        Args:
            key: Optional key to retrieve specific value
            
        Returns:
            The state value or entire state dict
        """
        if key:
            return copy.deepcopy(self._state.get(key))
        return copy.deepcopy(self._state)
    
    def clear_state(self) -> None:
        """Clear all state."""
        self._state.clear()
    
    def _capture_state_snapshot(self, span: Span, timing: str) -> None:
        """Capture a state snapshot and attach to span."""
        import json
        from datetime import datetime
        
        snapshot = {
            "timing": timing,
            "timestamp": datetime.utcnow().isoformat(),
            "state": self._state.copy(),
        }
        
        self._state_history.append(snapshot)
        
        try:
            span.set_attribute(
                f"mindtrace.state.{timing}",
                json.dumps(snapshot["state"], default=str)
            )
        except Exception:
            pass
    
    def get_state_history(self) -> list:
        """Get the history of state snapshots."""
        return self._state_history.copy()
