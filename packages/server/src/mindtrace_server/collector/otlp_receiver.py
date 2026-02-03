"""
OTLP/HTTP trace receiver for MindTrace.

Receives spans in OpenTelemetry Protocol format.
"""

from fastapi import APIRouter, Request, HTTPException
from typing import Any, Dict, List

from mindtrace_server.storage.models import OTLPTraceData
from mindtrace_server.storage.duckdb import DuckDBStorage


router = APIRouter()


# WebSocket connection manager for real-time streaming
class ConnectionManager:
    """Manages WebSocket connections for broadcasting."""
    
    def __init__(self):
        self.active_connections: list = []
    
    async def broadcast(self, message: Dict[str, Any]) -> None:
        """Broadcast message to all connected clients."""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()


@router.post("/v1/traces")
async def receive_traces(request: Request, data: OTLPTraceData):
    """
    OTLP/HTTP trace ingestion endpoint.
    
    Receives spans in OTLP format and stores them in the database.
    Also broadcasts to connected WebSocket clients for real-time updates.
    """
    storage: DuckDBStorage = request.app.state.storage
    spans_processed = 0
    parsed_spans = []
    
    for resource_spans in data.resourceSpans:
        resource_attrs = {}
        if resource_spans.resource:
            resource_attrs = _extract_resource_attributes(resource_spans.resource)
        
        for scope_spans in resource_spans.scopeSpans:
            for span in scope_spans.spans:
                parsed_span = _parse_otlp_span(span.model_dump(), resource_attrs)
                parsed_spans.append(parsed_span)
                spans_processed += 1
    
    # Batch insert spans
    if parsed_spans:
        await storage.insert_spans_batch(parsed_spans)
        
        # Broadcast to WebSocket clients
        for span in parsed_spans:
            await manager.broadcast({
                "type": "span",
                "data": span
            })
    
    return {"status": "ok", "spans_processed": spans_processed}


@router.post("/v1/traces/raw")
async def receive_raw_traces(request: Request):
    """
    Receive raw JSON trace data (more lenient parsing).
    
    Useful for custom exporters or debugging.
    """
    try:
        body = await request.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {e}")
    
    storage: DuckDBStorage = request.app.state.storage
    spans = []
    
    # Handle different formats
    if isinstance(body, list):
        # List of spans directly
        spans = body
    elif "resourceSpans" in body:
        # OTLP format
        for rs in body.get("resourceSpans", []):
            resource = rs.get("resource", {})
            for ss in rs.get("scopeSpans", []):
                for span in ss.get("spans", []):
                    parsed = _parse_otlp_span(span, resource)
                    spans.append(parsed)
    elif "spans" in body:
        # Simple format
        spans = body["spans"]
    elif "traceId" in body:
        # Single span
        spans = [body]
    
    if spans:
        await storage.insert_spans_batch(spans)
    
    return {"status": "ok", "spans_processed": len(spans)}


def _extract_resource_attributes(resource: Dict[str, Any]) -> Dict[str, Any]:
    """Extract attributes from OTLP resource."""
    attrs = {}
    for attr in resource.get("attributes", []):
        key = attr.get("key")
        value = attr.get("value", {})
        # Extract value from OTLP format
        if "stringValue" in value:
            attrs[key] = value["stringValue"]
        elif "intValue" in value:
            attrs[key] = int(value["intValue"])
        elif "doubleValue" in value:
            attrs[key] = float(value["doubleValue"])
        elif "boolValue" in value:
            attrs[key] = value["boolValue"]
        else:
            attrs[key] = str(list(value.values())[0]) if value else None
    return attrs


def _parse_otlp_span(span_data: Dict[str, Any], resource_attrs: Dict[str, Any]) -> Dict[str, Any]:
    """
    Parse OTLP span format to internal storage format.
    
    Args:
        span_data: Raw OTLP span dictionary
        resource_attrs: Resource-level attributes
        
    Returns:
        Parsed span dictionary for storage
    """
    # Convert attributes from OTLP format
    attributes = {}
    for attr in span_data.get("attributes", []):
        key = attr.get("key")
        value = attr.get("value", {})
        if "stringValue" in value:
            attributes[key] = value["stringValue"]
        elif "intValue" in value:
            attributes[key] = int(value["intValue"])
        elif "doubleValue" in value:
            attributes[key] = float(value["doubleValue"])
        elif "boolValue" in value:
            attributes[key] = value["boolValue"]
        elif "arrayValue" in value:
            attributes[key] = [
                list(v.values())[0] if v else None 
                for v in value["arrayValue"].get("values", [])
            ]
        else:
            attributes[key] = str(list(value.values())[0]) if value else None
    
    # Convert span kind from int to string
    kind_map = {
        0: "UNSPECIFIED",
        1: "INTERNAL",
        2: "SERVER",
        3: "CLIENT",
        4: "PRODUCER",
        5: "CONSUMER",
    }
    kind = kind_map.get(span_data.get("kind", 1), "INTERNAL")
    
    # Extract status
    status_data = span_data.get("status", {})
    status_code = status_data.get("code", 0)
    status_map = {0: "UNSET", 1: "OK", 2: "ERROR"}
    status = status_map.get(status_code, "UNSET")
    
    return {
        "traceId": span_data.get("traceId"),
        "spanId": span_data.get("spanId"),
        "parentSpanId": span_data.get("parentSpanId", ""),
        "name": span_data.get("name"),
        "kind": kind,
        "startTimeUnixNano": span_data.get("startTimeUnixNano"),
        "endTimeUnixNano": span_data.get("endTimeUnixNano", 0),
        "attributes": attributes,
        "events": span_data.get("events", []),
        "status": status,
        "statusMessage": status_data.get("message", ""),
        "resource": resource_attrs,
    }
