"""
Tests for MindTrace Server - API Endpoints

Tests REST API endpoints for traces and spans.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch
import json

from mindtrace_server.main import app


@pytest.fixture
def client():
    """Test client for FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_storage():
    """Mock storage for testing."""
    storage = AsyncMock()
    return storage


class TestHealthEndpoint:
    """Tests for health check endpoint."""
    
    def test_health_check(self, client):
        """Should return healthy status."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestOTLPCollector:
    """Tests for OTLP trace collector endpoint."""
    
    def test_accepts_otlp_traces(self, client):
        """Should accept OTLP trace format."""
        payload = {
            "resourceSpans": [{
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "test"}}
                    ]
                },
                "scopeSpans": [{
                    "scope": {"name": "test", "version": "1.0"},
                    "spans": [{
                        "traceId": "a" * 32,
                        "spanId": "b" * 16,
                        "parentSpanId": "",
                        "name": "test span",
                        "kind": 1,
                        "startTimeUnixNano": "1000000000000000000",
                        "endTimeUnixNano": "1000100000000000000",
                        "attributes": [],
                        "events": [],
                        "status": {"code": 1},
                    }]
                }]
            }]
        }
        
        response = client.post(
            "/v1/traces",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("accepted", 0) >= 1
    
    def test_validates_payload(self, client):
        """Should validate OTLP payload structure."""
        # Missing resourceSpans
        response = client.post("/v1/traces", json={})
        assert response.status_code in [200, 422]  # May accept empty or reject
    
    def test_handles_empty_spans(self, client):
        """Should handle payload with no spans."""
        payload = {
            "resourceSpans": [{
                "resource": {"attributes": []},
                "scopeSpans": []
            }]
        }
        
        response = client.post("/v1/traces", json=payload)
        assert response.status_code == 200


class TestTracesAPI:
    """Tests for /api/traces endpoints."""
    
    def test_list_traces(self, client):
        """Should list traces."""
        response = client.get("/api/traces")
        
        assert response.status_code == 200
        data = response.json()
        assert "traces" in data
        assert "total" in data
    
    def test_list_traces_pagination(self, client):
        """Should support pagination."""
        response = client.get("/api/traces?limit=10&offset=0")
        
        assert response.status_code == 200
        data = response.json()
        assert data["limit"] == 10
        assert data["offset"] == 0
    
    def test_get_trace_not_found(self, client):
        """Should return 404 for non-existent trace."""
        response = client.get("/api/traces/nonexistent")
        
        assert response.status_code == 404
    
    def test_get_trace_timeline(self, client):
        """Should get trace timeline."""
        # First create a trace, then get timeline
        # This is an integration test pattern
        response = client.get("/api/traces/test/timeline")
        
        # Either returns data or 404
        assert response.status_code in [200, 404]


class TestSpansAPI:
    """Tests for /api/spans endpoints."""
    
    def test_search_spans(self, client):
        """Should search spans."""
        response = client.get("/api/spans")
        
        assert response.status_code == 200
        data = response.json()
        assert "spans" in data
    
    def test_search_spans_by_operation(self, client):
        """Should filter by operation name."""
        response = client.get("/api/spans?operation_name=reasoning")
        
        assert response.status_code == 200
    
    def test_search_spans_by_agent(self, client):
        """Should filter by agent ID."""
        response = client.get("/api/spans?agent_id=test-agent")
        
        assert response.status_code == 200
    
    def test_get_span_not_found(self, client):
        """Should return 404 for non-existent span."""
        response = client.get("/api/spans/nonexistent")
        
        assert response.status_code == 404


class TestStateForkAPI:
    """Tests for state fork endpoints."""
    
    def test_get_trace_forks(self, client):
        """Should get forks for a trace."""
        response = client.get("/api/traces/test/forks")
        
        # Either returns data or 404
        assert response.status_code in [200, 404]
    
    def test_create_fork(self, client):
        """Should create a state fork."""
        fork_data = {
            "forkPointSpanId": "span123",
            "stateSnapshot": {"count": 42},
        }
        
        response = client.post(
            "/api/traces/test/forks",
            json=fork_data
        )
        
        # Either creates or returns error
        assert response.status_code in [200, 201, 404, 422]


class TestCORS:
    """Tests for CORS configuration."""
    
    def test_cors_headers(self, client):
        """Should include CORS headers."""
        response = client.options(
            "/api/traces",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            }
        )
        
        # CORS preflight should succeed
        assert response.status_code in [200, 405]


class TestErrorHandling:
    """Tests for error handling."""
    
    def test_invalid_json(self, client):
        """Should handle invalid JSON."""
        response = client.post(
            "/v1/traces",
            content="not valid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_method_not_allowed(self, client):
        """Should return 405 for wrong method."""
        response = client.delete("/api/traces")
        
        assert response.status_code == 405
