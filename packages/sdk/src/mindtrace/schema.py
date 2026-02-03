"""
OTEL-compliant data models for MindTrace.

Follows OpenTelemetry Semantic Conventions for GenAI:
https://opentelemetry.io/docs/specs/semconv/gen-ai/
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime
import uuid


class OperationType(str, Enum):
    """
    gen_ai.operation.name values per OTEL semantic conventions.
    
    Extended with MindTrace-specific operations for agent observability.
    """
    # Standard OTEL GenAI operations
    CHAT = "chat"
    GENERATE_CONTENT = "generate_content"
    TEXT_COMPLETION = "text_completion"
    EXECUTE_TOOL = "execute_tool"
    
    # MindTrace extensions for agent TAO pattern
    REASONING = "reasoning"      # Thought - internal deliberation
    OBSERVE = "observe"          # Observation - environment feedback
    PLAN = "plan"               # Planning phase
    REFLECT = "reflect"         # Self-reflection


class SpanKind(str, Enum):
    """OTEL span kinds."""
    CLIENT = "CLIENT"
    INTERNAL = "INTERNAL"
    SERVER = "SERVER"
    PRODUCER = "PRODUCER"
    CONSUMER = "CONSUMER"


class SpanStatus(str, Enum):
    """OTEL span status codes."""
    UNSET = "UNSET"
    OK = "OK"
    ERROR = "ERROR"


@dataclass
class SpanAttributes:
    """
    OTEL Semantic Convention attributes for GenAI.
    
    Required and recommended attributes per spec, plus MindTrace extensions.
    """
    # Required (OTEL)
    gen_ai_operation_name: OperationType = OperationType.CHAT
    gen_ai_provider_name: str = "custom"
    
    # Conditionally Required (OTEL)
    gen_ai_request_model: Optional[str] = None
    gen_ai_conversation_id: Optional[str] = None
    gen_ai_tool_name: Optional[str] = None
    gen_ai_tool_call_id: Optional[str] = None
    gen_ai_tool_type: Optional[str] = None  # function, extension, datastore
    error_type: Optional[str] = None
    
    # Recommended (OTEL)
    gen_ai_request_temperature: Optional[float] = None
    gen_ai_request_max_tokens: Optional[int] = None
    gen_ai_request_top_p: Optional[float] = None
    gen_ai_request_top_k: Optional[float] = None
    gen_ai_request_frequency_penalty: Optional[float] = None
    gen_ai_request_presence_penalty: Optional[float] = None
    gen_ai_request_stop_sequences: Optional[List[str]] = None
    gen_ai_response_finish_reasons: Optional[List[str]] = None
    gen_ai_usage_input_tokens: Optional[int] = None
    gen_ai_usage_output_tokens: Optional[int] = None
    
    # MindTrace Extensions
    mindtrace_agent_id: Optional[str] = None
    mindtrace_session_id: Optional[str] = None
    mindtrace_thought_description: Optional[str] = None
    mindtrace_action_description: Optional[str] = None
    mindtrace_observation_description: Optional[str] = None
    mindtrace_fork_parent_id: Optional[str] = None
    mindtrace_content_masked: bool = False
    mindtrace_state_snapshot: Optional[str] = None
    
    def to_otel_dict(self) -> Dict[str, Any]:
        """Convert to OTEL-compliant attribute dictionary with dotted keys."""
        attrs: Dict[str, Any] = {
            "gen_ai.operation.name": self.gen_ai_operation_name.value,
            "gen_ai.provider.name": self.gen_ai_provider_name,
        }
        
        # Add conditionally required
        if self.gen_ai_request_model:
            attrs["gen_ai.request.model"] = self.gen_ai_request_model
        if self.gen_ai_conversation_id:
            attrs["gen_ai.conversation.id"] = self.gen_ai_conversation_id
        if self.gen_ai_tool_name:
            attrs["gen_ai.tool.name"] = self.gen_ai_tool_name
        if self.gen_ai_tool_call_id:
            attrs["gen_ai.tool.call.id"] = self.gen_ai_tool_call_id
        if self.gen_ai_tool_type:
            attrs["gen_ai.tool.type"] = self.gen_ai_tool_type
        if self.error_type:
            attrs["error.type"] = self.error_type
            
        # Add recommended
        if self.gen_ai_request_temperature is not None:
            attrs["gen_ai.request.temperature"] = self.gen_ai_request_temperature
        if self.gen_ai_request_max_tokens is not None:
            attrs["gen_ai.request.max_tokens"] = self.gen_ai_request_max_tokens
        if self.gen_ai_usage_input_tokens is not None:
            attrs["gen_ai.usage.input_tokens"] = self.gen_ai_usage_input_tokens
        if self.gen_ai_usage_output_tokens is not None:
            attrs["gen_ai.usage.output_tokens"] = self.gen_ai_usage_output_tokens
        if self.gen_ai_response_finish_reasons:
            attrs["gen_ai.response.finish_reasons"] = self.gen_ai_response_finish_reasons
            
        # Add MindTrace extensions
        if self.mindtrace_agent_id:
            attrs["mindtrace.agent.id"] = self.mindtrace_agent_id
        if self.mindtrace_session_id:
            attrs["mindtrace.session.id"] = self.mindtrace_session_id
        if self.mindtrace_thought_description:
            attrs["mindtrace.thought.description"] = self.mindtrace_thought_description
        if self.mindtrace_action_description:
            attrs["mindtrace.action.description"] = self.mindtrace_action_description
        if self.mindtrace_observation_description:
            attrs["mindtrace.observation.description"] = self.mindtrace_observation_description
        if self.mindtrace_fork_parent_id:
            attrs["mindtrace.fork.parent_id"] = self.mindtrace_fork_parent_id
        if self.mindtrace_content_masked:
            attrs["mindtrace.content.masked"] = self.mindtrace_content_masked
        if self.mindtrace_state_snapshot:
            attrs["mindtrace.state.snapshot"] = self.mindtrace_state_snapshot
            
        return attrs
    
    @classmethod
    def from_otel_dict(cls, attrs: Dict[str, Any]) -> "SpanAttributes":
        """Create SpanAttributes from OTEL attribute dictionary."""
        op_name = attrs.get("gen_ai.operation.name", "chat")
        try:
            operation = OperationType(op_name)
        except ValueError:
            operation = OperationType.CHAT
            
        return cls(
            gen_ai_operation_name=operation,
            gen_ai_provider_name=attrs.get("gen_ai.provider.name", "custom"),
            gen_ai_request_model=attrs.get("gen_ai.request.model"),
            gen_ai_conversation_id=attrs.get("gen_ai.conversation.id"),
            gen_ai_tool_name=attrs.get("gen_ai.tool.name"),
            gen_ai_tool_call_id=attrs.get("gen_ai.tool.call.id"),
            gen_ai_tool_type=attrs.get("gen_ai.tool.type"),
            error_type=attrs.get("error.type"),
            mindtrace_agent_id=attrs.get("mindtrace.agent.id"),
            mindtrace_session_id=attrs.get("mindtrace.session.id"),
            mindtrace_thought_description=attrs.get("mindtrace.thought.description"),
            mindtrace_action_description=attrs.get("mindtrace.action.description"),
            mindtrace_observation_description=attrs.get("mindtrace.observation.description"),
            mindtrace_fork_parent_id=attrs.get("mindtrace.fork.parent_id"),
        )


@dataclass
class SpanEvent:
    """Event attached to a span."""
    name: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    def to_otel_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "timeUnixNano": int(self.timestamp.timestamp() * 1e9),
            "attributes": [
                {"key": k, "value": {"stringValue": str(v)}}
                for k, v in self.attributes.items()
            ],
        }


@dataclass
class MindTraceSpan:
    """
    Core span representation for MindTrace.
    
    Maps to OTEL Span with GenAI semantic conventions.
    This is the primary data structure flowing through the system.
    """
    span_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    trace_id: str = field(default_factory=lambda: uuid.uuid4().hex[:32])
    parent_span_id: Optional[str] = None
    name: str = ""
    kind: SpanKind = SpanKind.INTERNAL
    start_time: datetime = field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    attributes: SpanAttributes = field(default_factory=SpanAttributes)
    events: List[SpanEvent] = field(default_factory=list)
    status: SpanStatus = SpanStatus.UNSET
    status_message: Optional[str] = None
    
    # Content (opt-in capture, may be masked)
    input_content: Optional[str] = None
    output_content: Optional[str] = None
    
    # State snapshot for time-travel (optional)
    state_snapshot: Optional[Dict[str, Any]] = None
    
    @property
    def duration_ns(self) -> Optional[int]:
        """Duration in nanoseconds."""
        if self.end_time and self.start_time:
            return int((self.end_time - self.start_time).total_seconds() * 1e9)
        return None
    
    @property
    def duration_ms(self) -> Optional[float]:
        """Duration in milliseconds."""
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds() * 1000
        return None
    
    @property 
    def operation_type(self) -> OperationType:
        """Get the operation type from attributes."""
        return self.attributes.gen_ai_operation_name
    
    def add_event(self, name: str, attributes: Optional[Dict[str, Any]] = None) -> None:
        """Add an event to this span."""
        self.events.append(SpanEvent(
            name=name,
            timestamp=datetime.utcnow(),
            attributes=attributes or {},
        ))
    
    def set_error(self, error: Exception) -> None:
        """Mark this span as errored."""
        self.status = SpanStatus.ERROR
        self.status_message = str(error)
        self.attributes.error_type = type(error).__name__
    
    def end(self) -> None:
        """End this span."""
        if self.end_time is None:
            self.end_time = datetime.utcnow()
    
    def to_otel_proto(self) -> Dict[str, Any]:
        """Serialize to OTLP-compatible protobuf format."""
        return {
            "traceId": self.trace_id,
            "spanId": self.span_id,
            "parentSpanId": self.parent_span_id or "",
            "name": self.name,
            "kind": self._kind_to_proto(self.kind),
            "startTimeUnixNano": int(self.start_time.timestamp() * 1e9),
            "endTimeUnixNano": int(self.end_time.timestamp() * 1e9) if self.end_time else 0,
            "attributes": [
                {"key": k, "value": self._value_to_proto(v)}
                for k, v in self.attributes.to_otel_dict().items()
            ],
            "events": [e.to_otel_dict() for e in self.events],
            "status": {
                "code": self._status_to_proto(self.status),
                "message": self.status_message or "",
            },
        }
    
    @staticmethod
    def _kind_to_proto(kind: SpanKind) -> int:
        """Convert SpanKind to protobuf enum value."""
        mapping = {
            SpanKind.INTERNAL: 1,
            SpanKind.SERVER: 2,
            SpanKind.CLIENT: 3,
            SpanKind.PRODUCER: 4,
            SpanKind.CONSUMER: 5,
        }
        return mapping.get(kind, 1)
    
    @staticmethod
    def _status_to_proto(status: SpanStatus) -> int:
        """Convert SpanStatus to protobuf enum value."""
        mapping = {
            SpanStatus.UNSET: 0,
            SpanStatus.OK: 1,
            SpanStatus.ERROR: 2,
        }
        return mapping.get(status, 0)
    
    @staticmethod
    def _value_to_proto(value: Any) -> Dict[str, Any]:
        """Convert a value to OTLP AnyValue format."""
        if isinstance(value, bool):
            return {"boolValue": value}
        elif isinstance(value, int):
            return {"intValue": value}
        elif isinstance(value, float):
            return {"doubleValue": value}
        elif isinstance(value, list):
            return {"arrayValue": {"values": [MindTraceSpan._value_to_proto(v) for v in value]}}
        else:
            return {"stringValue": str(value)}


@dataclass
class StateFork:
    """
    Represents a state fork point for time-travel debugging.
    
    Created when a user wants to "fork" the agent's state at a particular
    span and explore alternative execution paths.
    """
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    parent_trace_id: str = ""
    fork_point_span_id: str = ""
    forked_at: datetime = field(default_factory=datetime.utcnow)
    state_snapshot: Dict[str, Any] = field(default_factory=dict)
    child_trace_id: Optional[str] = None  # Trace created from this fork
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "parentTraceId": self.parent_trace_id,
            "forkPointSpanId": self.fork_point_span_id,
            "forkedAt": self.forked_at.isoformat(),
            "stateSnapshot": self.state_snapshot,
            "childTraceId": self.child_trace_id,
        }
