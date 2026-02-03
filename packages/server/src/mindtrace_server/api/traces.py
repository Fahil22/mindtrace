"""
Traces API endpoints.
"""

from fastapi import APIRouter, Request, HTTPException, Query
from typing import Optional

from mindtrace_server.storage.duckdb import DuckDBStorage


router = APIRouter()


@router.get("/traces")
async def list_traces(
    request: Request,
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    agent_id: Optional[str] = Query(None, alias="agentId"),
    start_time: Optional[str] = Query(None, alias="startTime"),
    end_time: Optional[str] = Query(None, alias="endTime"),
):
    """
    List traces with optional filtering.
    
    Args:
        limit: Maximum number of traces to return
        offset: Offset for pagination
        agent_id: Filter by agent ID
        start_time: Filter by start time (ISO format)
        end_time: Filter by end time (ISO format)
        
    Returns:
        List of trace summaries
    """
    storage: DuckDBStorage = request.app.state.storage
    
    traces = await storage.list_traces(
        limit=limit,
        offset=offset,
        agent_id=agent_id,
        start_time=start_time,
        end_time=end_time,
    )
    
    return {
        "traces": [t.model_dump(by_alias=True) for t in traces],
        "total": len(traces),
        "limit": limit,
        "offset": offset,
    }


@router.get("/traces/{trace_id}")
async def get_trace(request: Request, trace_id: str):
    """
    Get a complete trace with all spans.
    
    Args:
        trace_id: The trace ID
        
    Returns:
        Complete trace with all spans
    """
    storage: DuckDBStorage = request.app.state.storage
    
    trace = await storage.get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    
    return trace.model_dump(by_alias=True)


@router.get("/traces/{trace_id}/timeline")
async def get_trace_timeline(request: Request, trace_id: str):
    """
    Get timeline-optimized trace data for the UI scrubber.
    
    Returns spans sorted by start time with duration info and
    relative timing for timeline positioning.
    
    Args:
        trace_id: The trace ID
        
    Returns:
        Timeline-optimized trace data
    """
    storage: DuckDBStorage = request.app.state.storage
    
    timeline = await storage.get_trace_timeline(trace_id)
    if not timeline:
        raise HTTPException(status_code=404, detail="Trace not found")
    
    return timeline


@router.post("/traces/{trace_id}/fork")
async def create_fork(
    request: Request,
    trace_id: str,
    span_id: str = Query(..., alias="spanId"),
):
    """
    Create a state fork at the specified span.
    
    This enables time-travel debugging by capturing the agent's
    state at a specific point in the execution.
    
    Args:
        trace_id: The parent trace ID
        span_id: The span ID to fork at
        
    Returns:
        Created fork information
    """
    storage: DuckDBStorage = request.app.state.storage
    
    # Verify trace and span exist
    trace = await storage.get_trace(trace_id)
    if not trace:
        raise HTTPException(status_code=404, detail="Trace not found")
    
    # Find the span
    target_span = None
    for span in trace.spans:
        if span.span_id == span_id:
            target_span = span
            break
    
    if not target_span:
        raise HTTPException(status_code=404, detail="Span not found")
    
    # Extract state from span attributes
    state_snapshot = {}
    for key, value in target_span.attributes.items():
        if key.startswith("mindtrace.state."):
            state_snapshot[key] = value
    
    # Create fork
    fork_id = await storage.insert_state_fork({
        "parentTraceId": trace_id,
        "forkPointSpanId": span_id,
        "stateSnapshot": state_snapshot,
    })
    
    return {
        "id": fork_id,
        "parentTraceId": trace_id,
        "forkPointSpanId": span_id,
        "stateSnapshot": state_snapshot,
    }


@router.get("/traces/{trace_id}/forks")
async def list_forks(request: Request, trace_id: str):
    """
    List all state forks for a trace.
    
    Args:
        trace_id: The trace ID
        
    Returns:
        List of state forks
    """
    storage: DuckDBStorage = request.app.state.storage
    
    forks = await storage.get_state_forks(trace_id)
    return {"forks": forks}


@router.delete("/traces/{trace_id}")
async def delete_trace(request: Request, trace_id: str):
    """
    Delete a trace and all its spans.
    
    Args:
        trace_id: The trace ID to delete
    """
    # TODO: Implement deletion
    raise HTTPException(status_code=501, detail="Not implemented")
