"""
DuckDB storage engine for MindTrace.

Provides analytical storage for traces and spans with
efficient querying for timeline visualization.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
import asyncio

import duckdb

from mindtrace_server.storage.models import SpanModel, TraceModel, TraceListItem


class DuckDBStorage:
    """
    DuckDB-based storage engine for MindTrace.
    
    Uses DuckDB for efficient analytical queries on trace data,
    optimized for timeline visualization and aggregation.
    """
    
    def __init__(self, database_path: str = "./mindtrace.duckdb"):
        """
        Initialize DuckDB storage.
        
        Args:
            database_path: Path to DuckDB database file
        """
        self.database_path = database_path
        self.conn: Optional[duckdb.DuckDBPyConnection] = None
        self._lock = asyncio.Lock()
    
    async def initialize(self) -> None:
        """Initialize database and create tables."""
        async with self._lock:
            # Create parent directory if needed
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
            
            self.conn = duckdb.connect(self.database_path)
            await self._create_tables()
    
    async def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        # Spans table - core storage
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS spans (
                trace_id VARCHAR NOT NULL,
                span_id VARCHAR NOT NULL,
                parent_span_id VARCHAR,
                name VARCHAR NOT NULL,
                kind VARCHAR DEFAULT 'INTERNAL',
                start_time_unix_nano BIGINT NOT NULL,
                end_time_unix_nano BIGINT,
                attributes JSON,
                events JSON,
                status VARCHAR DEFAULT 'UNSET',
                status_message VARCHAR,
                resource JSON,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (trace_id, span_id)
            )
        """)
        
        # Trace summary table for fast listing
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS trace_summary (
                trace_id VARCHAR PRIMARY KEY,
                start_time TIMESTAMP NOT NULL,
                end_time TIMESTAMP,
                duration_ms DOUBLE,
                span_count INTEGER DEFAULT 0,
                agent_id VARCHAR,
                root_span_name VARCHAR,
                has_errors BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # State forks table for time-travel
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS state_forks (
                id VARCHAR PRIMARY KEY,
                parent_trace_id VARCHAR NOT NULL,
                fork_point_span_id VARCHAR NOT NULL,
                forked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                state_snapshot JSON,
                child_trace_id VARCHAR
            )
        """)
        
        # Create indexes for common queries
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_spans_trace_id ON spans(trace_id)
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_spans_start_time ON spans(start_time_unix_nano)
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trace_summary_start ON trace_summary(start_time DESC)
        """)
    
    async def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
    
    async def insert_span(self, span: Dict[str, Any]) -> None:
        """
        Insert a single span.
        
        Args:
            span: Span data dictionary
        """
        async with self._lock:
            self.conn.execute("""
                INSERT OR REPLACE INTO spans (
                    trace_id, span_id, parent_span_id, name, kind,
                    start_time_unix_nano, end_time_unix_nano,
                    attributes, events, status, status_message, resource
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, [
                span.get("traceId"),
                span.get("spanId"),
                span.get("parentSpanId", ""),
                span.get("name"),
                span.get("kind", "INTERNAL"),
                span.get("startTimeUnixNano"),
                span.get("endTimeUnixNano"),
                json.dumps(span.get("attributes", {})),
                json.dumps(span.get("events", [])),
                span.get("status", "UNSET"),
                span.get("statusMessage", ""),
                json.dumps(span.get("resource", {})),
            ])
            
            # Update trace summary
            await self._update_trace_summary(span)
    
    async def insert_spans_batch(self, spans: List[Dict[str, Any]]) -> int:
        """
        Insert multiple spans in a batch.
        
        Args:
            spans: List of span data dictionaries
            
        Returns:
            Number of spans inserted
        """
        async with self._lock:
            for span in spans:
                self.conn.execute("""
                    INSERT OR REPLACE INTO spans (
                        trace_id, span_id, parent_span_id, name, kind,
                        start_time_unix_nano, end_time_unix_nano,
                        attributes, events, status, status_message, resource
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, [
                    span.get("traceId"),
                    span.get("spanId"),
                    span.get("parentSpanId", ""),
                    span.get("name"),
                    span.get("kind", "INTERNAL"),
                    span.get("startTimeUnixNano"),
                    span.get("endTimeUnixNano"),
                    json.dumps(span.get("attributes", {})),
                    json.dumps(span.get("events", [])),
                    span.get("status", "UNSET"),
                    span.get("statusMessage", ""),
                    json.dumps(span.get("resource", {})),
                ])
            
            # Update trace summaries
            trace_ids = set(s.get("traceId") for s in spans)
            for trace_id in trace_ids:
                await self._rebuild_trace_summary(trace_id)
            
            return len(spans)
    
    async def _update_trace_summary(self, span: Dict[str, Any]) -> None:
        """Update trace summary after span insert."""
        trace_id = span.get("traceId")
        
        # Get current summary
        result = self.conn.execute("""
            SELECT span_count, start_time FROM trace_summary WHERE trace_id = ?
        """, [trace_id]).fetchone()
        
        start_ns = span.get("startTimeUnixNano", 0)
        end_ns = span.get("endTimeUnixNano", start_ns)
        start_time = datetime.fromtimestamp(start_ns / 1e9)
        
        # Extract agent_id from attributes
        attrs = span.get("attributes", {})
        agent_id = attrs.get("mindtrace.agent.id")
        
        # Check for errors
        has_error = span.get("status") == "ERROR"
        
        if result is None:
            # New trace
            self.conn.execute("""
                INSERT INTO trace_summary (
                    trace_id, start_time, span_count, agent_id, root_span_name, has_errors
                ) VALUES (?, ?, 1, ?, ?, ?)
            """, [trace_id, start_time, agent_id, span.get("name"), has_error])
        else:
            # Update existing
            self.conn.execute("""
                UPDATE trace_summary SET
                    span_count = span_count + 1,
                    has_errors = has_errors OR ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE trace_id = ?
            """, [has_error, trace_id])
    
    async def _rebuild_trace_summary(self, trace_id: str) -> None:
        """Rebuild trace summary from spans."""
        result = self.conn.execute("""
            SELECT 
                MIN(start_time_unix_nano) as min_start,
                MAX(end_time_unix_nano) as max_end,
                COUNT(*) as span_count,
                MAX(CASE WHEN status = 'ERROR' THEN 1 ELSE 0 END) as has_errors
            FROM spans WHERE trace_id = ?
        """, [trace_id]).fetchone()
        
        if result and result[0]:
            min_start, max_end, span_count, has_errors = result
            start_time = datetime.fromtimestamp(min_start / 1e9)
            duration_ms = (max_end - min_start) / 1e6 if max_end else None
            
            # Get root span info
            root_result = self.conn.execute("""
                SELECT name, attributes 
                FROM spans 
                WHERE trace_id = ? AND (parent_span_id IS NULL OR parent_span_id = '')
                LIMIT 1
            """, [trace_id]).fetchone()
            
            root_name = root_result[0] if root_result else None
            attrs = json.loads(root_result[1]) if root_result else {}
            agent_id = attrs.get("mindtrace.agent.id")
            
            self.conn.execute("""
                INSERT OR REPLACE INTO trace_summary (
                    trace_id, start_time, duration_ms, span_count, 
                    agent_id, root_span_name, has_errors
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [trace_id, start_time, duration_ms, span_count, agent_id, root_name, bool(has_errors)])
    
    async def list_traces(
        self,
        limit: int = 50,
        offset: int = 0,
        agent_id: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
    ) -> List[TraceListItem]:
        """
        List traces with filtering.
        
        Args:
            limit: Maximum number of traces to return
            offset: Offset for pagination
            agent_id: Optional agent ID filter
            start_time: Optional start time filter (ISO format)
            end_time: Optional end time filter (ISO format)
            
        Returns:
            List of trace summaries
        """
        async with self._lock:
            query = "SELECT * FROM trace_summary WHERE 1=1"
            params = []
            
            if agent_id:
                query += " AND agent_id = ?"
                params.append(agent_id)
            
            if start_time:
                query += " AND start_time >= ?"
                params.append(start_time)
            
            if end_time:
                query += " AND start_time <= ?"
                params.append(end_time)
            
            query += " ORDER BY start_time DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            results = self.conn.execute(query, params).fetchall()
            columns = ["trace_id", "start_time", "end_time", "duration_ms", 
                       "span_count", "agent_id", "root_span_name", "has_errors",
                       "created_at", "updated_at"]
            
            return [
                TraceListItem(
                    traceId=row[0],
                    startTime=row[1],
                    durationMs=row[3],
                    spanCount=row[4],
                    agentId=row[5],
                    rootSpanName=row[6],
                    hasErrors=row[7],
                )
                for row in results
            ]
    
    async def get_trace(self, trace_id: str) -> Optional[TraceModel]:
        """
        Get a complete trace with all spans.
        
        Args:
            trace_id: The trace ID
            
        Returns:
            TraceModel or None if not found
        """
        async with self._lock:
            results = self.conn.execute("""
                SELECT trace_id, span_id, parent_span_id, name, kind,
                       start_time_unix_nano, end_time_unix_nano,
                       attributes, events, status, status_message
                FROM spans WHERE trace_id = ?
                ORDER BY start_time_unix_nano
            """, [trace_id]).fetchall()
            
            if not results:
                return None
            
            spans = []
            min_time = float('inf')
            max_time = 0
            
            for row in results:
                attrs = json.loads(row[7]) if row[7] else {}
                events = json.loads(row[8]) if row[8] else []
                
                start_ns = row[5]
                end_ns = row[6] or start_ns
                
                min_time = min(min_time, start_ns)
                max_time = max(max_time, end_ns)
                
                spans.append(SpanModel(
                    traceId=row[0],
                    spanId=row[1],
                    parentSpanId=row[2] or None,
                    name=row[3],
                    kind=row[4],
                    startTimeUnixNano=start_ns,
                    endTimeUnixNano=end_ns,
                    attributes=attrs,
                    events=events,
                    status=row[9],
                    statusMessage=row[10],
                ))
            
            duration_ms = (max_time - min_time) / 1e6 if max_time > min_time else 0
            
            # Get agent_id from root span
            agent_id = None
            for span in spans:
                if not span.parent_span_id:
                    agent_id = span.attributes.get("mindtrace.agent.id")
                    break
            
            return TraceModel(
                traceId=trace_id,
                spans=spans,
                startTimeUnixNano=int(min_time),
                endTimeUnixNano=int(max_time),
                durationMs=duration_ms,
                spanCount=len(spans),
                agentId=agent_id,
            )
    
    async def get_trace_timeline(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """
        Get timeline-optimized trace data for UI scrubber.
        
        Args:
            trace_id: The trace ID
            
        Returns:
            Timeline data with relative timing
        """
        trace = await self.get_trace(trace_id)
        if not trace:
            return None
        
        if not trace.spans:
            return {"spans": [], "timeline": None}
        
        min_time = trace.start_time_unix_nano or 0
        max_time = trace.end_time_unix_nano or min_time
        
        # Add relative timing to spans
        timeline_spans = []
        for span in trace.spans:
            start_ms = (span.start_time_unix_nano - min_time) / 1e6
            end_ms = ((span.end_time_unix_nano or span.start_time_unix_nano) - min_time) / 1e6
            
            span_dict = span.model_dump(by_alias=True)
            span_dict["relativeStartMs"] = start_ms
            span_dict["relativeEndMs"] = end_ms
            span_dict["durationMs"] = end_ms - start_ms
            timeline_spans.append(span_dict)
        
        return {
            "spans": timeline_spans,
            "timeline": {
                "startTimeUnixNano": min_time,
                "endTimeUnixNano": max_time,
                "durationMs": (max_time - min_time) / 1e6,
            }
        }
    
    async def insert_state_fork(self, fork_data: Dict[str, Any]) -> str:
        """Insert a state fork record."""
        import uuid
        
        fork_id = fork_data.get("id") or str(uuid.uuid4())
        
        async with self._lock:
            self.conn.execute("""
                INSERT INTO state_forks (
                    id, parent_trace_id, fork_point_span_id, state_snapshot
                ) VALUES (?, ?, ?, ?)
            """, [
                fork_id,
                fork_data.get("parentTraceId"),
                fork_data.get("forkPointSpanId"),
                json.dumps(fork_data.get("stateSnapshot", {})),
            ])
        
        return fork_id
    
    async def get_state_forks(self, trace_id: str) -> List[Dict[str, Any]]:
        """Get all state forks for a trace."""
        async with self._lock:
            results = self.conn.execute("""
                SELECT id, parent_trace_id, fork_point_span_id, forked_at, 
                       state_snapshot, child_trace_id
                FROM state_forks WHERE parent_trace_id = ?
            """, [trace_id]).fetchall()
            
            return [
                {
                    "id": row[0],
                    "parentTraceId": row[1],
                    "forkPointSpanId": row[2],
                    "forkedAt": row[3].isoformat() if row[3] else None,
                    "stateSnapshot": json.loads(row[4]) if row[4] else {},
                    "childTraceId": row[5],
                }
                for row in results
            ]
