"""
Tests for MindTrace Server - Storage Module

Tests DuckDB storage operations for spans and traces.
"""

import pytest
import asyncio
import tempfile
import os
from datetime import datetime

from mindtrace_server.storage.duckdb import DuckDBStorage
from mindtrace_server.storage.models import SpanModel, TraceSummary


@pytest.fixture
async def storage():
    """Create a temporary DuckDB storage instance."""
    with tempfile.NamedTemporaryFile(suffix=".duckdb", delete=False) as f:
        db_path = f.name
    
    try:
        store = DuckDBStorage(db_path)
        await store.initialize()
        yield store
        await store.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


class TestDuckDBStorageInit:
    """Tests for DuckDB storage initialization."""
    
    @pytest.mark.asyncio
    async def test_creates_tables(self, storage):
        """Should create required tables on init."""
        # Query table existence
        result = storage._conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
        ).fetchall()
        table_names = [r[0] for r in result]
        
        assert "spans" in table_names
        assert "trace_summaries" in table_names
        assert "state_forks" in table_names


class TestSpanOperations:
    """Tests for span CRUD operations."""
    
    @pytest.mark.asyncio
    async def test_insert_span(self, storage):
        """Should insert a single span."""
        span = {
            "traceId": "a" * 32,
            "spanId": "b" * 16,
            "parentSpanId": "",
            "name": "test span",
            "kind": "INTERNAL",
            "startTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9)),
            "endTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9) + 100000000),
            "attributes": [
                {"key": "gen_ai.operation.name", "value": {"stringValue": "reasoning"}}
            ],
            "events": [],
            "status": {"code": 1, "message": ""},
        }
        
        count = await storage.insert_spans_batch([span])
        assert count == 1
    
    @pytest.mark.asyncio
    async def test_insert_batch(self, storage):
        """Should insert multiple spans in batch."""
        trace_id = "t" * 32
        spans = []
        
        for i in range(5):
            spans.append({
                "traceId": trace_id,
                "spanId": f"{i:0>16}",
                "parentSpanId": "",
                "name": f"span {i}",
                "kind": "INTERNAL",
                "startTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9)),
                "endTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9) + 100000000),
                "attributes": [],
                "events": [],
                "status": {"code": 1},
            })
        
        count = await storage.insert_spans_batch(spans)
        assert count == 5
    
    @pytest.mark.asyncio
    async def test_get_span(self, storage):
        """Should retrieve span by ID."""
        span_id = "s" * 16
        span = {
            "traceId": "a" * 32,
            "spanId": span_id,
            "parentSpanId": "",
            "name": "retrievable span",
            "kind": "INTERNAL",
            "startTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9)),
            "endTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9) + 100000000),
            "attributes": [],
            "events": [],
            "status": {"code": 1},
        }
        
        await storage.insert_spans_batch([span])
        retrieved = await storage.get_span(span_id)
        
        assert retrieved is not None
        assert retrieved["spanId"] == span_id
        assert retrieved["name"] == "retrievable span"
    
    @pytest.mark.asyncio
    async def test_get_span_not_found(self, storage):
        """Should return None for non-existent span."""
        result = await storage.get_span("nonexistent")
        assert result is None


class TestTraceOperations:
    """Tests for trace-level operations."""
    
    @pytest.fixture
    async def storage_with_trace(self, storage):
        """Storage with a sample trace."""
        trace_id = "trace123" + "0" * 24
        spans = [
            {
                "traceId": trace_id,
                "spanId": "root" + "0" * 12,
                "parentSpanId": "",
                "name": "agent_session",
                "kind": "INTERNAL",
                "startTimeUnixNano": "1000000000000000000",
                "endTimeUnixNano": "1000500000000000000",
                "attributes": [
                    {"key": "mindtrace.agent.id", "value": {"stringValue": "test-agent"}}
                ],
                "events": [],
                "status": {"code": 1},
            },
            {
                "traceId": trace_id,
                "spanId": "child1" + "0" * 10,
                "parentSpanId": "root" + "0" * 12,
                "name": "reasoning analyze",
                "kind": "INTERNAL",
                "startTimeUnixNano": "1000050000000000000",
                "endTimeUnixNano": "1000150000000000000",
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "reasoning"}}
                ],
                "events": [],
                "status": {"code": 1},
            },
            {
                "traceId": trace_id,
                "spanId": "child2" + "0" * 10,
                "parentSpanId": "root" + "0" * 12,
                "name": "execute_tool search",
                "kind": "CLIENT",
                "startTimeUnixNano": "1000200000000000000",
                "endTimeUnixNano": "1000350000000000000",
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "execute_tool"}},
                    {"key": "gen_ai.tool.name", "value": {"stringValue": "search"}}
                ],
                "events": [],
                "status": {"code": 1},
            },
        ]
        
        await storage.insert_spans_batch(spans)
        return storage, trace_id
    
    @pytest.mark.asyncio
    async def test_list_traces(self, storage_with_trace):
        """Should list all traces."""
        storage, trace_id = storage_with_trace
        
        traces = await storage.list_traces(limit=10)
        
        assert len(traces) >= 1
        trace_ids = [t["traceId"] for t in traces]
        assert trace_id in trace_ids
    
    @pytest.mark.asyncio
    async def test_get_trace(self, storage_with_trace):
        """Should get trace with all spans."""
        storage, trace_id = storage_with_trace
        
        trace = await storage.get_trace(trace_id)
        
        assert trace is not None
        assert trace["traceId"] == trace_id
        assert len(trace["spans"]) == 3
    
    @pytest.mark.asyncio
    async def test_get_trace_timeline(self, storage_with_trace):
        """Should get timeline view with relative times."""
        storage, trace_id = storage_with_trace
        
        timeline = await storage.get_trace_timeline(trace_id)
        
        assert timeline is not None
        assert "spans" in timeline
        assert "timeline" in timeline
        
        # Check relative times are calculated
        for span in timeline["spans"]:
            assert "relativeStartMs" in span
            assert "relativeEndMs" in span
    
    @pytest.mark.asyncio
    async def test_trace_summary(self, storage_with_trace):
        """Should have accurate trace summary."""
        storage, trace_id = storage_with_trace
        
        traces = await storage.list_traces()
        trace_summary = next((t for t in traces if t["traceId"] == trace_id), None)
        
        assert trace_summary is not None
        assert trace_summary["spanCount"] == 3
        assert trace_summary["agentId"] == "test-agent"


class TestSpanSearch:
    """Tests for span search functionality."""
    
    @pytest.fixture
    async def storage_with_spans(self, storage):
        """Storage with various spans for search testing."""
        spans = [
            {
                "traceId": "search1" + "0" * 25,
                "spanId": "s1" + "0" * 14,
                "parentSpanId": "",
                "name": "reasoning analyze query",
                "kind": "INTERNAL",
                "startTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9)),
                "endTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9) + 100000000),
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "reasoning"}},
                    {"key": "mindtrace.agent.id", "value": {"stringValue": "agent-a"}}
                ],
                "events": [],
                "status": {"code": 1},
            },
            {
                "traceId": "search2" + "0" * 25,
                "spanId": "s2" + "0" * 14,
                "parentSpanId": "",
                "name": "execute_tool web_search",
                "kind": "CLIENT",
                "startTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9)),
                "endTimeUnixNano": str(int(datetime.utcnow().timestamp() * 1e9) + 100000000),
                "attributes": [
                    {"key": "gen_ai.operation.name", "value": {"stringValue": "execute_tool"}},
                    {"key": "gen_ai.tool.name", "value": {"stringValue": "web_search"}},
                    {"key": "mindtrace.agent.id", "value": {"stringValue": "agent-b"}}
                ],
                "events": [],
                "status": {"code": 2},  # ERROR
            },
        ]
        
        await storage.insert_spans_batch(spans)
        return storage
    
    @pytest.mark.asyncio
    async def test_search_by_operation(self, storage_with_spans):
        """Should search spans by operation name."""
        storage = storage_with_spans
        
        results = await storage.search_spans(operation_name="reasoning")
        
        assert len(results) >= 1
        for span in results:
            attrs = {a["key"]: a["value"] for a in span.get("attributes", [])}
            assert attrs.get("gen_ai.operation.name", {}).get("stringValue") == "reasoning"
    
    @pytest.mark.asyncio
    async def test_search_by_agent(self, storage_with_spans):
        """Should search spans by agent ID."""
        storage = storage_with_spans
        
        results = await storage.search_spans(agent_id="agent-a")
        
        assert len(results) >= 1
    
    @pytest.mark.asyncio
    async def test_search_with_errors(self, storage_with_spans):
        """Should search for spans with errors."""
        storage = storage_with_spans
        
        results = await storage.search_spans(has_errors=True)
        
        assert len(results) >= 1


class TestStateForks:
    """Tests for state forking functionality."""
    
    @pytest.mark.asyncio
    async def test_create_fork(self, storage):
        """Should create a state fork."""
        fork = {
            "id": "fork123",
            "parentTraceId": "parent" + "0" * 26,
            "forkPointSpanId": "span" + "0" * 12,
            "stateSnapshot": {"count": 42, "items": ["a", "b"]},
        }
        
        await storage.create_state_fork(fork)
        
        # Verify fork was created
        forks = await storage.get_trace_forks(fork["parentTraceId"])
        assert len(forks) >= 1
    
    @pytest.mark.asyncio
    async def test_get_trace_forks(self, storage):
        """Should get all forks for a trace."""
        trace_id = "forktest" + "0" * 24
        
        for i in range(3):
            fork = {
                "id": f"fork{i}",
                "parentTraceId": trace_id,
                "forkPointSpanId": f"span{i}" + "0" * 10,
                "stateSnapshot": {"version": i},
            }
            await storage.create_state_fork(fork)
        
        forks = await storage.get_trace_forks(trace_id)
        assert len(forks) == 3
