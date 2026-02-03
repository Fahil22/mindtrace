"""
File exporter for persisting traces to disk.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Sequence, TYPE_CHECKING

from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

from mindtrace.exporters.base import BaseExporter

if TYPE_CHECKING:
    pass


class FileSpanExporter(SpanExporter):
    """
    OpenTelemetry-compatible file exporter.
    
    Writes spans to JSON files for offline analysis or debugging.
    """
    
    def __init__(
        self,
        output_dir: str = "./mindtrace-traces",
        filename_prefix: str = "trace",
        one_file_per_trace: bool = True,
    ):
        """
        Initialize the file exporter.
        
        Args:
            output_dir: Directory to write trace files
            filename_prefix: Prefix for trace filenames
            one_file_per_trace: If True, create one file per trace_id
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.filename_prefix = filename_prefix
        self.one_file_per_trace = one_file_per_trace
        self._trace_files: dict = {}
    
    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        """Export spans to file."""
        try:
            for span in spans:
                span_data = self._span_to_dict(span)
                
                if self.one_file_per_trace:
                    trace_id = span_data["traceId"]
                    self._append_to_trace_file(trace_id, span_data)
                else:
                    self._append_to_session_file(span_data)
            
            return SpanExportResult.SUCCESS
        except Exception as e:
            print(f"FileExporter error: {e}")
            return SpanExportResult.FAILURE
    
    def shutdown(self) -> None:
        """Shutdown and close all files."""
        self._trace_files.clear()
    
    def force_flush(self, timeout_millis: int = 30000) -> bool:
        """Force flush pending writes."""
        return True
    
    def _span_to_dict(self, span: ReadableSpan) -> dict:
        """Convert a span to a dictionary."""
        ctx = span.get_span_context()
        
        return {
            "traceId": format(ctx.trace_id, '032x'),
            "spanId": format(ctx.span_id, '016x'),
            "parentSpanId": format(span.parent.span_id, '016x') if span.parent else "",
            "name": span.name,
            "kind": span.kind.name if span.kind else "INTERNAL",
            "startTimeUnixNano": span.start_time,
            "endTimeUnixNano": span.end_time or 0,
            "attributes": dict(span.attributes) if span.attributes else {},
            "events": [
                {
                    "name": e.name,
                    "timeUnixNano": e.timestamp,
                    "attributes": dict(e.attributes) if e.attributes else {},
                }
                for e in (span.events or [])
            ],
            "status": {
                "code": span.status.status_code.name if span.status else "UNSET",
                "message": span.status.description if span.status else "",
            },
        }
    
    def _append_to_trace_file(self, trace_id: str, span_data: dict) -> None:
        """Append span to trace-specific file."""
        filepath = self.output_dir / f"{self.filename_prefix}_{trace_id}.jsonl"
        
        with open(filepath, "a") as f:
            f.write(json.dumps(span_data, default=str) + "\n")
    
    def _append_to_session_file(self, span_data: dict) -> None:
        """Append span to session file."""
        date_str = datetime.now().strftime("%Y%m%d")
        filepath = self.output_dir / f"{self.filename_prefix}_{date_str}.jsonl"
        
        with open(filepath, "a") as f:
            f.write(json.dumps(span_data, default=str) + "\n")


class FileExporter(BaseExporter):
    """
    File exporter for persisting traces to disk.
    
    Writes spans as JSON Lines files for offline analysis.
    
    Example:
        >>> from mindtrace import configure
        >>> from mindtrace.exporters import FileExporter
        >>> 
        >>> configure(exporter=FileExporter(
        ...     output_dir="./traces",
        ...     one_file_per_trace=True,
        ... ))
    """
    
    def __init__(
        self,
        output_dir: str = "./mindtrace-traces",
        filename_prefix: str = "trace",
        one_file_per_trace: bool = True,
    ):
        """
        Initialize the file exporter.
        
        Args:
            output_dir: Directory to write trace files
            filename_prefix: Prefix for trace filenames
            one_file_per_trace: If True, create one file per trace
        """
        self._exporter = FileSpanExporter(
            output_dir=output_dir,
            filename_prefix=filename_prefix,
            one_file_per_trace=one_file_per_trace,
        )
    
    def get_otel_exporter(self) -> SpanExporter:
        """Get the underlying file exporter."""
        return self._exporter
    
    def shutdown(self) -> None:
        """Shutdown the exporter."""
        self._exporter.shutdown()
