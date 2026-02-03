"""
Pydantic models for storage/API layer.
"""

from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional
from datetime import datetime


class SpanModel(BaseModel):
    """Span representation for API/storage."""
    
    trace_id: str = Field(..., alias="traceId")
    span_id: str = Field(..., alias="spanId")
    parent_span_id: Optional[str] = Field(None, alias="parentSpanId")
    name: str
    kind: str = "INTERNAL"
    start_time_unix_nano: int = Field(..., alias="startTimeUnixNano")
    end_time_unix_nano: Optional[int] = Field(None, alias="endTimeUnixNano")
    attributes: Dict[str, Any] = Field(default_factory=dict)
    events: List[Dict[str, Any]] = Field(default_factory=list)
    status: str = "UNSET"
    status_message: Optional[str] = None
    
    # Computed fields (populated by server)
    duration_ms: Optional[float] = Field(None, alias="durationMs")
    relative_start_ms: Optional[float] = Field(None, alias="relativeStartMs")
    relative_end_ms: Optional[float] = Field(None, alias="relativeEndMs")
    
    class Config:
        populate_by_name = True


class TraceModel(BaseModel):
    """Trace representation with all spans."""
    
    trace_id: str = Field(..., alias="traceId")
    spans: List[SpanModel] = Field(default_factory=list)
    start_time_unix_nano: Optional[int] = Field(None, alias="startTimeUnixNano")
    end_time_unix_nano: Optional[int] = Field(None, alias="endTimeUnixNano")
    duration_ms: Optional[float] = Field(None, alias="durationMs")
    span_count: int = Field(0, alias="spanCount")
    agent_id: Optional[str] = Field(None, alias="agentId")
    
    class Config:
        populate_by_name = True


class TraceListItem(BaseModel):
    """Summary item for trace list."""
    
    trace_id: str = Field(..., alias="traceId")
    start_time: datetime = Field(..., alias="startTime")
    duration_ms: Optional[float] = Field(None, alias="durationMs")
    span_count: int = Field(0, alias="spanCount")
    agent_id: Optional[str] = Field(None, alias="agentId")
    root_span_name: Optional[str] = Field(None, alias="rootSpanName")
    has_errors: bool = Field(False, alias="hasErrors")
    
    class Config:
        populate_by_name = True


class TimelineData(BaseModel):
    """Timeline-optimized trace data for UI scrubber."""
    
    spans: List[SpanModel]
    timeline: Optional[Dict[str, Any]] = None
    
    class Config:
        populate_by_name = True


class StateForkModel(BaseModel):
    """State fork representation for time-travel."""
    
    id: str
    parent_trace_id: str = Field(..., alias="parentTraceId")
    fork_point_span_id: str = Field(..., alias="forkPointSpanId")
    forked_at: datetime = Field(..., alias="forkedAt")
    state_snapshot: Dict[str, Any] = Field(default_factory=dict, alias="stateSnapshot")
    child_trace_id: Optional[str] = Field(None, alias="childTraceId")
    
    class Config:
        populate_by_name = True


# OTLP ingest models
class OTLPAttribute(BaseModel):
    """OTLP attribute format."""
    key: str
    value: Dict[str, Any]


class OTLPSpan(BaseModel):
    """OTLP span format for ingestion."""
    traceId: str
    spanId: str
    parentSpanId: Optional[str] = ""
    name: str
    kind: Optional[int] = 1
    startTimeUnixNano: int
    endTimeUnixNano: Optional[int] = 0
    attributes: List[OTLPAttribute] = Field(default_factory=list)
    events: List[Dict[str, Any]] = Field(default_factory=list)
    status: Optional[Dict[str, Any]] = None


class OTLPScopeSpans(BaseModel):
    """OTLP scope spans format."""
    scope: Optional[Dict[str, Any]] = None
    spans: List[OTLPSpan] = Field(default_factory=list)


class OTLPResourceSpans(BaseModel):
    """OTLP resource spans format."""
    resource: Optional[Dict[str, Any]] = None
    scopeSpans: List[OTLPScopeSpans] = Field(default_factory=list)


class OTLPTraceData(BaseModel):
    """OTLP trace export format."""
    resourceSpans: List[OTLPResourceSpans] = Field(default_factory=list)
