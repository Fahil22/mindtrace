"""
Pytest configuration for MindTrace SDK tests.
"""

import pytest
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def mock_tracer():
    """Mock OpenTelemetry tracer for testing."""
    from unittest.mock import MagicMock
    return MagicMock()


@pytest.fixture
def sample_span_attributes():
    """Sample span attributes for testing."""
    from mindtrace.schema import SpanAttributes, OperationType
    
    return SpanAttributes(
        gen_ai_operation_name=OperationType.REASONING,
        gen_ai_provider_name="test-provider",
        gen_ai_request_model="test-model",
        mindtrace_agent_id="test-agent",
        mindtrace_session_id="test-session",
    )


@pytest.fixture
def sample_span():
    """Sample MindTraceSpan for testing."""
    from mindtrace.schema import MindTraceSpan, SpanAttributes, OperationType
    from datetime import datetime
    
    return MindTraceSpan(
        trace_id="a" * 32,
        span_id="b" * 16,
        name="test span",
        start_time=datetime.utcnow(),
        attributes=SpanAttributes(
            gen_ai_operation_name=OperationType.CHAT,
        ),
    )


@pytest.fixture
def pii_test_data():
    """Sample data containing PII for testing."""
    return {
        "email": "test@example.com",
        "phone": "555-123-4567",
        "ssn": "123-45-6789",
        "card": "4111111111111111",
        "clean": "No PII here",
    }
