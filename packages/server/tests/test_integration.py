"""
Integration Tests for MindTrace

End-to-end tests that verify the full pipeline:
SDK -> Backend -> Storage -> API
"""

import pytest
import asyncio
import json
import urllib.request
import urllib.error
import time
import uuid


class TestEndToEndPipeline:
    """End-to-end pipeline tests."""
    
    @pytest.fixture
    def backend_url(self):
        """Backend URL for testing."""
        return "http://localhost:8000"
    
    def _check_backend_available(self, backend_url):
        """Check if backend is available."""
        try:
            with urllib.request.urlopen(f"{backend_url}/health", timeout=2) as r:
                return r.status == 200
        except:
            return False
    
    def _send_trace(self, backend_url, spans):
        """Send spans to backend."""
        payload = {
            "resourceSpans": [{
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "integration-test"}}
                    ]
                },
                "scopeSpans": [{
                    "scope": {"name": "test", "version": "1.0"},
                    "spans": spans
                }]
            }]
        }
        
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{backend_url}/v1/traces",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read())
    
    def _create_test_spans(self, trace_id):
        """Create test spans for a trace."""
        now = int(time.time() * 1e9)
        
        return [
            {
                "traceId": trace_id,
                "spanId": uuid.uuid4().hex[:16],
                "parentSpanId": "",
                "name": "agent_session integration-test",
                "kind": 1,
                "startTimeUnixNano": str(now),
                "endTimeUnixNano": str(now + 500000000),
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}},
                    {"key": "mindtrace.agent.id", "value": {"stringValue": "integration-test-agent"}},
                ],
                "events": [],
                "status": {"code": 1},
            },
            {
                "traceId": trace_id,
                "spanId": uuid.uuid4().hex[:16],
                "parentSpanId": "",
                "name": "reasoning test thought",
                "kind": 1,
                "startTimeUnixNano": str(now + 50000000),
                "endTimeUnixNano": str(now + 150000000),
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "reasoning"}},
                ],
                "events": [],
                "status": {"code": 1},
            },
        ]
    
    @pytest.mark.integration
    def test_send_and_retrieve_trace(self, backend_url):
        """Should send trace and retrieve it via API."""
        if not self._check_backend_available(backend_url):
            pytest.skip("Backend not available")
        
        # Create unique trace
        trace_id = uuid.uuid4().hex
        spans = self._create_test_spans(trace_id)
        
        # Send to backend
        result = self._send_trace(backend_url, spans)
        assert result.get("accepted", 0) >= 1
        
        # Wait for storage
        time.sleep(0.5)
        
        # Retrieve trace
        with urllib.request.urlopen(f"{backend_url}/api/traces/{trace_id}") as r:
            trace = json.loads(r.read())
        
        assert trace is not None
        assert trace["traceId"] == trace_id
        assert len(trace["spans"]) >= 2
    
    @pytest.mark.integration
    def test_trace_appears_in_list(self, backend_url):
        """Sent trace should appear in trace list."""
        if not self._check_backend_available(backend_url):
            pytest.skip("Backend not available")
        
        trace_id = uuid.uuid4().hex
        spans = self._create_test_spans(trace_id)
        
        self._send_trace(backend_url, spans)
        time.sleep(0.5)
        
        with urllib.request.urlopen(f"{backend_url}/api/traces") as r:
            data = json.loads(r.read())
        
        trace_ids = [t["traceId"] for t in data.get("traces", [])]
        assert trace_id in trace_ids
    
    @pytest.mark.integration
    def test_timeline_format(self, backend_url):
        """Timeline endpoint should return properly formatted data."""
        if not self._check_backend_available(backend_url):
            pytest.skip("Backend not available")
        
        trace_id = uuid.uuid4().hex
        spans = self._create_test_spans(trace_id)
        
        self._send_trace(backend_url, spans)
        time.sleep(0.5)
        
        with urllib.request.urlopen(f"{backend_url}/api/traces/{trace_id}/timeline") as r:
            timeline = json.loads(r.read())
        
        assert "spans" in timeline
        assert "timeline" in timeline
        
        # Check relative times
        for span in timeline["spans"]:
            assert "relativeStartMs" in span
            assert "relativeEndMs" in span
            assert span["relativeStartMs"] >= 0
    
    @pytest.mark.integration
    def test_span_search(self, backend_url):
        """Should find spans by operation type."""
        if not self._check_backend_available(backend_url):
            pytest.skip("Backend not available")
        
        trace_id = uuid.uuid4().hex
        spans = self._create_test_spans(trace_id)
        
        self._send_trace(backend_url, spans)
        time.sleep(0.5)
        
        with urllib.request.urlopen(f"{backend_url}/api/spans?operation_name=reasoning") as r:
            data = json.loads(r.read())
        
        assert len(data.get("spans", [])) >= 1


class TestWebSocketStreaming:
    """Tests for real-time WebSocket streaming."""
    
    @pytest.fixture
    def ws_url(self):
        return "ws://localhost:8000/ws"
    
    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_websocket_connection(self, ws_url):
        """Should connect to WebSocket endpoint."""
        try:
            import websockets
        except ImportError:
            pytest.skip("websockets package not installed")
        
        try:
            async with websockets.connect(ws_url, timeout=5) as ws:
                # Should be able to connect
                assert ws.open
        except Exception as e:
            # Connection refused is expected if backend not running
            if "refused" in str(e).lower():
                pytest.skip("WebSocket server not available")
            raise


class TestMultipleAgents:
    """Tests for multi-agent scenarios."""
    
    @pytest.fixture
    def backend_url(self):
        return "http://localhost:8000"
    
    def _check_backend_available(self, backend_url):
        try:
            with urllib.request.urlopen(f"{backend_url}/health", timeout=2) as r:
                return r.status == 200
        except:
            return False
    
    @pytest.mark.integration
    def test_multiple_agents(self, backend_url):
        """Should handle traces from multiple agents."""
        if not self._check_backend_available(backend_url):
            pytest.skip("Backend not available")
        
        agents = ["agent-alpha", "agent-beta", "agent-gamma"]
        trace_ids = []
        
        for agent_id in agents:
            trace_id = uuid.uuid4().hex
            trace_ids.append(trace_id)
            
            spans = [{
                "traceId": trace_id,
                "spanId": uuid.uuid4().hex[:16],
                "parentSpanId": "",
                "name": f"agent_session {agent_id}",
                "kind": 1,
                "startTimeUnixNano": str(int(time.time() * 1e9)),
                "endTimeUnixNano": str(int(time.time() * 1e9) + 100000000),
                "attributes": [
                    {"key": "mindtrace.agent.id", "value": {"stringValue": agent_id}},
                ],
                "events": [],
                "status": {"code": 1},
            }]
            
            payload = {
                "resourceSpans": [{
                    "resource": {"attributes": []},
                    "scopeSpans": [{"scope": {}, "spans": spans}]
                }]
            }
            
            data = json.dumps(payload).encode()
            req = urllib.request.Request(
                f"{backend_url}/v1/traces",
                data=data,
                headers={"Content-Type": "application/json"},
            )
            urllib.request.urlopen(req)
        
        time.sleep(0.5)
        
        # All traces should be stored
        with urllib.request.urlopen(f"{backend_url}/api/traces") as r:
            data = json.loads(r.read())
        
        stored_ids = [t["traceId"] for t in data["traces"]]
        for tid in trace_ids:
            assert tid in stored_ids
