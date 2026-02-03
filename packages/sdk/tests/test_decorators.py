"""
Tests for MindTrace SDK - Decorators

Tests the @thought, @action, and @observation decorators.
"""

import pytest
import asyncio
from unittest.mock import patch, MagicMock


class TestThoughtDecorator:
    """Tests for the @thought decorator."""
    
    def test_import_decorator(self):
        """Should be able to import thought decorator."""
        from mindtrace.decorators import thought
        assert thought is not None
    
    def test_sync_function(self):
        """Should wrap sync functions correctly."""
        from mindtrace.decorators import thought
        
        @thought("Test thought")
        def think():
            return "result"
        
        result = think()
        assert result == "result"
    
    @pytest.mark.asyncio
    async def test_async_function(self):
        """Should wrap async functions correctly."""
        from mindtrace.decorators import thought
        
        @thought("Async thought")
        async def think_async():
            await asyncio.sleep(0.01)
            return "async_result"
        
        result = await think_async()
        assert result == "async_result"
    
    def test_preserves_function_name(self):
        """Decorator should preserve function metadata."""
        from mindtrace.decorators import thought
        
        @thought("Test")
        def my_function():
            pass
        
        assert my_function.__name__ == "my_function"
    
    def test_with_arguments(self):
        """Should pass arguments through correctly."""
        from mindtrace.decorators import thought
        
        @thought("Processing input")
        def process(value, multiplier=2):
            return value * multiplier
        
        assert process(5) == 10
        assert process(5, multiplier=3) == 15
    
    def test_captures_exception(self):
        """Should propagate exceptions correctly."""
        from mindtrace.decorators import thought
        
        @thought("Error case")
        def will_fail():
            raise ValueError("Test error")
        
        with pytest.raises(ValueError, match="Test error"):
            will_fail()


class TestActionDecorator:
    """Tests for the @action decorator."""
    
    def test_import_decorator(self):
        """Should be able to import action decorator."""
        from mindtrace.decorators import action
        assert action is not None
    
    def test_sync_function(self):
        """Should wrap sync functions correctly."""
        from mindtrace.decorators import action
        
        @action(tool_name="test_tool")
        def do_action():
            return "done"
        
        result = do_action()
        assert result == "done"
    
    @pytest.mark.asyncio
    async def test_async_function(self):
        """Should wrap async functions correctly."""
        from mindtrace.decorators import action
        
        @action(tool_name="async_tool")
        async def async_action():
            await asyncio.sleep(0.01)
            return "async_done"
        
        result = await async_action()
        assert result == "async_done"
    
    def test_with_arguments(self):
        """Should handle function arguments correctly."""
        from mindtrace.decorators import action
        
        @action(tool_name="calculator")
        def add(a, b):
            return a + b
        
        assert add(2, 3) == 5
        assert add(a=10, b=20) == 30


class TestObservationDecorator:
    """Tests for the @observation decorator."""
    
    def test_import_decorator(self):
        """Should be able to import observation decorator."""
        from mindtrace.decorators import observation
        assert observation is not None
    
    def test_sync_function(self):
        """Should wrap sync functions correctly."""
        from mindtrace.decorators import observation
        
        @observation("Observing result")
        def observe():
            return {"status": "ok"}
        
        result = observe()
        assert result == {"status": "ok"}
    
    @pytest.mark.asyncio
    async def test_async_function(self):
        """Should wrap async functions correctly."""
        from mindtrace.decorators import observation
        
        @observation("Async observation")
        async def async_observe():
            await asyncio.sleep(0.01)
            return {"async": True}
        
        result = await async_observe()
        assert result == {"async": True}


class TestDecoratorInteraction:
    """Tests for decorator combinations."""
    
    def test_nested_decorators(self):
        """Decorators should work when nested."""
        from mindtrace.decorators import thought, action
        
        results = []
        
        @thought("Outer thought")
        def outer():
            results.append("outer")
            return inner()
        
        @action(tool_name="inner_action")
        def inner():
            results.append("inner")
            return "done"
        
        outer()
        assert results == ["outer", "inner"]
    
    @pytest.mark.asyncio
    async def test_tao_pattern(self):
        """Should support full TAO pattern."""
        from mindtrace.decorators import thought, action, observation
        
        sequence = []
        
        @thought("Analyze")
        async def think(query):
            sequence.append("thought")
            return {"intent": "question"}
        
        @action(tool_name="search")
        async def act(intent):
            sequence.append("action")
            return ["result1", "result2"]
        
        @observation("Process")
        async def observe(results):
            sequence.append("observation")
            return {"count": len(results)}
        
        # Execute TAO pattern
        thought_result = await think("test query")
        action_result = await act(thought_result["intent"])
        obs_result = await observe(action_result)
        
        assert sequence == ["thought", "action", "observation"]
        assert obs_result["count"] == 2
