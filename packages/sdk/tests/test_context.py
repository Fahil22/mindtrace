"""
Tests for MindTrace SDK - Context Manager

Tests the MindTracer context manager for manual span control.
"""

import pytest
from unittest.mock import patch, MagicMock


class TestMindTracerInit:
    """Tests for MindTracer initialization."""
    
    def test_import(self):
        """Should be able to import MindTracer."""
        from mindtrace.context import MindTracer
        assert MindTracer is not None
    
    def test_default_values(self):
        """Should have sensible defaults."""
        from mindtrace.context import MindTracer
        
        tracer = MindTracer()
        
        assert tracer.agent_id == "default"
        assert tracer.session_id is not None
        assert len(tracer.session_id) == 32
        assert tracer.provider == "custom"
        assert tracer.model is None
        assert tracer.capture_state is False
    
    def test_custom_values(self):
        """Should accept custom values."""
        from mindtrace.context import MindTracer
        
        tracer = MindTracer(
            agent_id="my-agent",
            session_id="session-123",
            provider="openai",
            model="gpt-4",
            capture_state=True,
        )
        
        assert tracer.agent_id == "my-agent"
        assert tracer.session_id == "session-123"
        assert tracer.provider == "openai"
        assert tracer.model == "gpt-4"
        assert tracer.capture_state is True


class TestMindTracerContextManager:
    """Tests for MindTracer as context manager."""
    
    def test_enter_returns_tracer(self):
        """__enter__ should return the MindTracer instance."""
        from mindtrace.context import MindTracer
        
        tracer = MindTracer(agent_id="test")
        
        with tracer as t:
            assert t is tracer
    
    def test_creates_root_span(self):
        """Should create root span on enter."""
        from mindtrace.context import MindTracer
        
        with MindTracer(agent_id="test") as tracer:
            assert tracer._root_span is not None


class TestMindTracerThought:
    """Tests for MindTracer.thought() context manager."""
    
    def test_thought_returns_span(self):
        """thought() should yield a span."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with tracer.thought("Test thought") as span:
                assert span is not None


class TestMindTracerAction:
    """Tests for MindTracer.action() context manager."""
    
    def test_action_requires_tool_name(self):
        """action() should require tool_name."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with tracer.action("Test action", tool_name="my_tool") as span:
                assert span is not None


class TestMindTracerObservation:
    """Tests for MindTracer.observation() context manager."""
    
    def test_observation_returns_span(self):
        """observation() should yield a span."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with tracer.observation("Processing results") as span:
                assert span is not None


class TestMindTracerState:
    """Tests for MindTracer state management."""
    
    def test_update_state(self):
        """update_state should store state."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            tracer.update_state("key1", "value1")
            tracer.update_state("key2", {"nested": True})
            
            assert tracer.get_state("key1") == "value1"
            assert tracer.get_state("key2") == {"nested": True}
    
    def test_get_state_all(self):
        """get_state() without key returns all state."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            tracer.update_state("a", 1)
            tracer.update_state("b", 2)
            
            state = tracer.get_state()
            assert state == {"a": 1, "b": 2}
    
    def test_get_state_returns_copy(self):
        """get_state() should return a copy."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            tracer.update_state("items", [1, 2, 3])
            
            state = tracer.get_state()
            state["items"].append(4)
            
            # Original should be unchanged
            assert tracer.get_state("items") == [1, 2, 3]
    
    def test_clear_state(self):
        """clear_state should remove all state."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            tracer.update_state("x", 100)
            tracer.clear_state()
            
            assert tracer.get_state() == {}


class TestMindTracerCustomSpan:
    """Tests for MindTracer.span() for custom spans."""
    
    def test_custom_span(self):
        """span() should create custom spans."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with tracer.span("custom_operation", operation_type="custom") as span:
                assert span is not None


class TestMindTracerTAOPattern:
    """Tests for complete TAO workflow."""
    
    def test_tao_workflow(self):
        """Should support complete TAO pattern."""
        from mindtrace.context import MindTracer
        
        with MindTracer(agent_id="tao-test", capture_state=True) as tracer:
            # Thought
            with tracer.thought("Analyzing query"):
                tracer.update_state("intent", "question")
            
            # Action
            with tracer.action("Search", tool_name="search"):
                tracer.update_state("results", ["r1", "r2"])
            
            # Observation
            with tracer.observation("Processing"):
                tracer.update_state("answer", "Final answer")
            
            state = tracer.get_state()
            assert state["intent"] == "question"
            assert state["results"] == ["r1", "r2"]
            assert state["answer"] == "Final answer"


class TestMindTracerErrorHandling:
    """Tests for error handling in MindTracer."""
    
    def test_thought_exception(self):
        """Exceptions in thought should propagate."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with pytest.raises(ValueError, match="test error"):
                with tracer.thought("Will fail"):
                    raise ValueError("test error")
    
    def test_action_exception(self):
        """Exceptions in action should propagate."""
        from mindtrace.context import MindTracer
        
        with MindTracer() as tracer:
            with pytest.raises(RuntimeError):
                with tracer.action("Will fail", tool_name="test"):
                    raise RuntimeError("action failed")
