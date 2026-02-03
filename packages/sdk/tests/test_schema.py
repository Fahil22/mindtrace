"""
Tests for MindTrace SDK - Schema Module

Tests the OTEL-compliant data models including SpanAttributes,
MindTraceSpan, OperationType, and StateFork.
"""

import pytest
from datetime import datetime, timedelta
import json

from mindtrace.schema import (
    OperationType,
    SpanKind,
    SpanStatus,
    SpanAttributes,
    SpanEvent,
    MindTraceSpan,
    StateFork,
)


class TestOperationType:
    """Tests for OperationType enum."""
    
    def test_standard_otel_operations(self):
        """Standard OTEL GenAI operations should exist."""
        assert OperationType.CHAT.value == "chat"
        assert OperationType.GENERATE_CONTENT.value == "generate_content"
        assert OperationType.TEXT_COMPLETION.value == "text_completion"
        assert OperationType.EXECUTE_TOOL.value == "execute_tool"
    
    def test_mindtrace_extensions(self):
        """MindTrace extension operations for TAO pattern."""
        assert OperationType.REASONING.value == "reasoning"
        assert OperationType.OBSERVE.value == "observe"
        assert OperationType.PLAN.value == "plan"
        assert OperationType.REFLECT.value == "reflect"
    
    def test_enum_string_coercion(self):
        """OperationType should be string-coercible."""
        op = OperationType.REASONING
        assert str(op) == "OperationType.REASONING"
        assert op.value == "reasoning"


class TestSpanAttributes:
    """Tests for SpanAttributes dataclass."""
    
    def test_default_values(self):
        """SpanAttributes should have sensible defaults."""
        attrs = SpanAttributes()
        assert attrs.gen_ai_operation_name == OperationType.CHAT
        assert attrs.gen_ai_provider_name == "custom"
        assert attrs.mindtrace_content_masked is False
    
    def test_to_otel_dict(self):
        """to_otel_dict should produce OTEL-compliant dictionary."""
        attrs = SpanAttributes(
            gen_ai_operation_name=OperationType.REASONING,
            gen_ai_provider_name="openai",
            gen_ai_request_model="gpt-4",
            mindtrace_agent_id="test-agent",
            mindtrace_thought_description="Analyzing user intent",
        )
        
        otel_dict = attrs.to_otel_dict()
        
        assert otel_dict["gen_ai.operation.name"] == "reasoning"
        assert otel_dict["gen_ai.provider.name"] == "openai"
        assert otel_dict["gen_ai.request.model"] == "gpt-4"
        assert otel_dict["mindtrace.agent.id"] == "test-agent"
        assert otel_dict["mindtrace.thought.description"] == "Analyzing user intent"
    
    def test_to_otel_dict_omits_none(self):
        """to_otel_dict should not include None values."""
        attrs = SpanAttributes()
        otel_dict = attrs.to_otel_dict()
        
        # Optional fields should not be present
        assert "gen_ai.request.model" not in otel_dict
        assert "mindtrace.agent.id" not in otel_dict
    
    def test_from_otel_dict(self):
        """from_otel_dict should reconstruct SpanAttributes correctly."""
        otel_dict = {
            "gen_ai.operation.name": "reasoning",
            "gen_ai.provider.name": "anthropic",
            "gen_ai.request.model": "claude-3",
            "mindtrace.agent.id": "my-agent",
        }
        
        attrs = SpanAttributes.from_otel_dict(otel_dict)
        
        assert attrs.gen_ai_operation_name == OperationType.REASONING
        assert attrs.gen_ai_provider_name == "anthropic"
        assert attrs.gen_ai_request_model == "claude-3"
        assert attrs.mindtrace_agent_id == "my-agent"
    
    def test_from_otel_dict_unknown_operation(self):
        """Unknown operation types should default to CHAT."""
        otel_dict = {"gen_ai.operation.name": "unknown_operation"}
        attrs = SpanAttributes.from_otel_dict(otel_dict)
        assert attrs.gen_ai_operation_name == OperationType.CHAT


class TestSpanEvent:
    """Tests for SpanEvent dataclass."""
    
    def test_default_timestamp(self):
        """SpanEvent should auto-generate timestamp."""
        before = datetime.utcnow()
        event = SpanEvent(name="test_event")
        after = datetime.utcnow()
        
        assert before <= event.timestamp <= after
    
    def test_to_otel_dict(self):
        """to_otel_dict should produce OTEL-compliant format."""
        event = SpanEvent(
            name="exception",
            attributes={"error.type": "ValueError", "error.message": "Invalid input"},
        )
        
        otel_dict = event.to_otel_dict()
        
        assert otel_dict["name"] == "exception"
        assert "timeUnixNano" in otel_dict
        assert isinstance(otel_dict["timeUnixNano"], int)
        assert len(otel_dict["attributes"]) == 2


class TestMindTraceSpan:
    """Tests for MindTraceSpan dataclass."""
    
    def test_auto_generated_ids(self):
        """Span should auto-generate trace_id and span_id."""
        span = MindTraceSpan(name="test")
        
        assert len(span.span_id) == 16
        assert len(span.trace_id) == 32
        assert span.span_id != span.trace_id
    
    def test_duration_calculations(self):
        """Duration properties should calculate correctly."""
        start = datetime.utcnow()
        end = start + timedelta(milliseconds=150)
        
        span = MindTraceSpan(
            name="test",
            start_time=start,
            end_time=end,
        )
        
        assert span.duration_ms == pytest.approx(150, rel=0.01)
        assert span.duration_ns == pytest.approx(150_000_000, rel=0.01)
    
    def test_duration_none_when_not_ended(self):
        """Duration should be None when span hasn't ended."""
        span = MindTraceSpan(name="test")
        
        assert span.duration_ms is None
        assert span.duration_ns is None
    
    def test_add_event(self):
        """add_event should append events correctly."""
        span = MindTraceSpan(name="test")
        span.add_event("checkpoint", {"step": 1})
        span.add_event("checkpoint", {"step": 2})
        
        assert len(span.events) == 2
        assert span.events[0].name == "checkpoint"
        assert span.events[0].attributes["step"] == 1
    
    def test_set_error(self):
        """set_error should mark span as errored."""
        span = MindTraceSpan(name="test")
        
        try:
            raise ValueError("Something went wrong")
        except ValueError as e:
            span.set_error(e)
        
        assert span.status == SpanStatus.ERROR
        assert span.status_message == "Something went wrong"
        assert span.attributes.error_type == "ValueError"
    
    def test_end(self):
        """end() should set end_time."""
        span = MindTraceSpan(name="test")
        assert span.end_time is None
        
        span.end()
        assert span.end_time is not None
    
    def test_end_idempotent(self):
        """end() should be idempotent - only set once."""
        span = MindTraceSpan(name="test")
        span.end()
        first_end_time = span.end_time
        
        span.end()
        assert span.end_time == first_end_time
    
    def test_operation_type_property(self):
        """operation_type property should return correct type."""
        span = MindTraceSpan(
            name="test",
            attributes=SpanAttributes(gen_ai_operation_name=OperationType.REASONING),
        )
        
        assert span.operation_type == OperationType.REASONING
    
    def test_to_otel_proto(self):
        """to_otel_proto should produce valid OTLP format."""
        span = MindTraceSpan(
            name="reasoning test",
            attributes=SpanAttributes(
                gen_ai_operation_name=OperationType.REASONING,
                mindtrace_agent_id="agent-1",
            ),
        )
        span.end()
        
        proto = span.to_otel_proto()
        
        assert proto["traceId"] == span.trace_id
        assert proto["spanId"] == span.span_id
        assert proto["name"] == "reasoning test"
        assert proto["kind"] == 1  # INTERNAL
        assert proto["startTimeUnixNano"] > 0
        assert proto["endTimeUnixNano"] > proto["startTimeUnixNano"]
        
        # Check attributes
        attr_dict = {a["key"]: a["value"] for a in proto["attributes"]}
        assert attr_dict["gen_ai.operation.name"]["stringValue"] == "reasoning"
        assert attr_dict["mindtrace.agent.id"]["stringValue"] == "agent-1"


class TestStateFork:
    """Tests for StateFork dataclass."""
    
    def test_auto_generated_id(self):
        """StateFork should auto-generate ID."""
        fork = StateFork()
        assert len(fork.id) == 32
    
    def test_to_dict(self):
        """to_dict should serialize correctly."""
        fork = StateFork(
            parent_trace_id="abc123",
            fork_point_span_id="def456",
            state_snapshot={"count": 42, "items": ["a", "b"]},
            child_trace_id="xyz789",
        )
        
        d = fork.to_dict()
        
        assert d["parentTraceId"] == "abc123"
        assert d["forkPointSpanId"] == "def456"
        assert d["stateSnapshot"]["count"] == 42
        assert d["childTraceId"] == "xyz789"
        assert "forkedAt" in d
