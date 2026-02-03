"""
Pytest configuration for MindTrace Server tests.
"""

import pytest
import asyncio
import tempfile
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_db_path():
    """Create a temporary database file path."""
    with tempfile.NamedTemporaryFile(suffix=".duckdb", delete=False) as f:
        db_path = f.name
    
    yield db_path
    
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def sample_otlp_payload():
    """Sample OTLP trace payload for testing."""
    return {
        "resourceSpans": [{
            "resource": {
                "attributes": [
                    {"key": "service.name", "value": {"stringValue": "test-service"}},
                    {"key": "mindtrace.sdk.version", "value": {"stringValue": "0.1.0"}},
                ]
            },
            "scopeSpans": [{
                "scope": {"name": "mindtrace-sdk", "version": "0.1.0"},
                "spans": [
                    {
                        "traceId": "a" * 32,
                        "spanId": "b" * 16,
                        "parentSpanId": "",
                        "name": "agent_session test-agent",
                        "kind": 1,
                        "startTimeUnixNano": "1000000000000000000",
                        "endTimeUnixNano": "1000500000000000000",
                        "attributes": [
                            {"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}},
                            {"key": "mindtrace.agent.id", "value": {"stringValue": "test-agent"}},
                        ],
                        "events": [],
                        "status": {"code": 1, "message": ""},
                    },
                    {
                        "traceId": "a" * 32,
                        "spanId": "c" * 16,
                        "parentSpanId": "b" * 16,
                        "name": "reasoning analyze",
                        "kind": 1,
                        "startTimeUnixNano": "1000050000000000000",
                        "endTimeUnixNano": "1000150000000000000",
                        "attributes": [
                            {"key": "gen_ai.operation.name", "value": {"stringValue": "reasoning"}},
                        ],
                        "events": [],
                        "status": {"code": 1},
                    },
                ]
            }]
        }]
    }


@pytest.fixture
def sample_span():
    """Single sample span for testing."""
    return {
        "traceId": "x" * 32,
        "spanId": "y" * 16,
        "parentSpanId": "",
        "name": "test span",
        "kind": 1,
        "startTimeUnixNano": "1000000000000000000",
        "endTimeUnixNano": "1000100000000000000",
        "attributes": [
            {"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}},
        ],
        "events": [],
        "status": {"code": 1},
    }
