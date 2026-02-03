"""
Spans API endpoints.
"""

from fastapi import APIRouter, Request, HTTPException, Query
from typing import Optional

from mindtrace_server.storage.duckdb import DuckDBStorage


router = APIRouter()


@router.get("/spans/{span_id}")
async def get_span(
    request: Request,
    span_id: str,
    trace_id: Optional[str] = Query(None, alias="traceId"),
):
    """
    Get a specific span by ID.
    
    Args:
        span_id: The span ID
        trace_id: Optional trace ID (speeds up lookup)
        
    Returns:
        Span details
    """
    storage: DuckDBStorage = request.app.state.storage
    
    # If we have trace_id, use optimized path
    if trace_id:
        trace = await storage.get_trace(trace_id)
        if trace:
            for span in trace.spans:
                if span.span_id == span_id:
                    return span.model_dump(by_alias=True)
    
    # TODO: Implement direct span lookup without trace_id
    raise HTTPException(status_code=404, detail="Span not found")


@router.get("/spans")
async def search_spans(
    request: Request,
    trace_id: Optional[str] = Query(None, alias="traceId"),
    operation_name: Optional[str] = Query(None, alias="operationName"),
    tool_name: Optional[str] = Query(None, alias="toolName"),
    agent_id: Optional[str] = Query(None, alias="agentId"),
    has_error: Optional[bool] = Query(None, alias="hasError"),
    limit: int = Query(100, ge=1, le=1000),
):
    """
    Search for spans across traces.
    
    Args:
        trace_id: Filter by trace ID
        operation_name: Filter by gen_ai.operation.name
        tool_name: Filter by gen_ai.tool.name
        agent_id: Filter by mindtrace.agent.id
        has_error: Filter by error status
        limit: Maximum number of spans to return
        
    Returns:
        List of matching spans
    """
    storage: DuckDBStorage = request.app.state.storage
    
    # For now, require trace_id
    if not trace_id:
        raise HTTPException(
            status_code=400, 
            detail="trace_id is required for span search"
        )
    
    trace = await storage.get_trace(trace_id)
    if not trace:
        return {"spans": [], "total": 0}
    
    # Filter spans
    matching_spans = []
    for span in trace.spans:
        # Check operation name
        if operation_name:
            op = span.attributes.get("gen_ai.operation.name")
            if op != operation_name:
                continue
        
        # Check tool name
        if tool_name:
            tool = span.attributes.get("gen_ai.tool.name")
            if tool != tool_name:
                continue
        
        # Check agent ID
        if agent_id:
            aid = span.attributes.get("mindtrace.agent.id")
            if aid != agent_id:
                continue
        
        # Check error status
        if has_error is not None:
            is_error = span.status == "ERROR"
            if is_error != has_error:
                continue
        
        matching_spans.append(span.model_dump(by_alias=True))
        
        if len(matching_spans) >= limit:
            break
    
    return {
        "spans": matching_spans,
        "total": len(matching_spans),
    }
