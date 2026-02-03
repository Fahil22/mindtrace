"""
HTTP Exporter for MindTrace.

Sends traces directly to the MindTrace backend via HTTP POST.
"""

import json
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional
from datetime import datetime
import threading
import queue
import time


class HTTPExporter:
    """
    HTTP Exporter that sends spans directly to MindTrace backend.
    
    This exporter batches spans and sends them to the backend's
    /v1/traces endpoint in OTLP JSON format.
    """
    
    def __init__(
        self,
        endpoint: str = "http://localhost:8000/v1/traces",
        batch_size: int = 10,
        flush_interval: float = 5.0,
        timeout: float = 10.0,
        headers: Optional[Dict[str, str]] = None,
    ):
        self.endpoint = endpoint
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self.timeout = timeout
        self.headers = headers or {}
        
        self._queue: queue.Queue = queue.Queue()
        self._shutdown = threading.Event()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()
    
    def export(self, spans: List[Dict[str, Any]]) -> bool:
        """Queue spans for export."""
        for span in spans:
            self._queue.put(span)
        return True
    
    def shutdown(self) -> None:
        """Shutdown the exporter and flush remaining spans."""
        self._shutdown.set()
        self._flush()
        self._worker.join(timeout=5.0)
    
    def _worker_loop(self) -> None:
        """Background worker that batches and sends spans."""
        last_flush = time.time()
        batch: List[Dict[str, Any]] = []
        
        while not self._shutdown.is_set():
            try:
                # Get span with timeout
                span = self._queue.get(timeout=0.5)
                batch.append(span)
                
                # Flush if batch is full
                if len(batch) >= self.batch_size:
                    self._send_batch(batch)
                    batch = []
                    last_flush = time.time()
                    
            except queue.Empty:
                # Check if we should flush based on time
                if batch and (time.time() - last_flush) >= self.flush_interval:
                    self._send_batch(batch)
                    batch = []
                    last_flush = time.time()
        
        # Final flush on shutdown
        if batch:
            self._send_batch(batch)
    
    def _flush(self) -> None:
        """Flush all remaining spans in queue."""
        batch: List[Dict[str, Any]] = []
        while not self._queue.empty():
            try:
                batch.append(self._queue.get_nowait())
            except queue.Empty:
                break
        if batch:
            self._send_batch(batch)
    
    def _send_batch(self, spans: List[Dict[str, Any]]) -> bool:
        """Send a batch of spans to the backend."""
        if not spans:
            return True
        
        # Group spans by trace_id for OTLP format
        traces_by_id: Dict[str, List[Dict[str, Any]]] = {}
        for span in spans:
            trace_id = span.get("traceId", "unknown")
            if trace_id not in traces_by_id:
                traces_by_id[trace_id] = []
            traces_by_id[trace_id].append(span)
        
        # Build OTLP JSON payload
        payload = {
            "resourceSpans": [{
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "mindtrace-agent"}}
                    ]
                },
                "scopeSpans": [{
                    "scope": {"name": "mindtrace-sdk", "version": "0.1.0"},
                    "spans": list(spans_list)
                } for trace_id, spans_list in traces_by_id.items()]
            }]
        }
        
        try:
            data = json.dumps(payload).encode("utf-8")
            request = urllib.request.Request(
                self.endpoint,
                data=data,
                headers={
                    "Content-Type": "application/json",
                    **self.headers,
                },
                method="POST",
            )
            
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                if response.status == 200:
                    print(f"[MindTrace] Exported {len(spans)} spans successfully")
                    return True
                else:
                    print(f"[MindTrace] Export failed: {response.status}")
                    return False
                    
        except urllib.error.URLError as e:
            print(f"[MindTrace] Export error: {e}")
            return False
        except Exception as e:
            print(f"[MindTrace] Unexpected export error: {e}")
            return False


class SimpleHTTPExporter:
    """
    Simplified synchronous HTTP exporter for testing.
    
    Sends each span immediately without batching.
    """
    
    def __init__(
        self,
        endpoint: str = "http://localhost:8000/v1/traces",
        timeout: float = 10.0,
    ):
        self.endpoint = endpoint
        self.timeout = timeout
        self._spans: List[Dict[str, Any]] = []
    
    def add_span(self, span: Dict[str, Any]) -> None:
        """Add a span to be exported."""
        self._spans.append(span)
    
    def flush(self) -> bool:
        """Send all accumulated spans to the backend."""
        if not self._spans:
            return True
        
        payload = {
            "resourceSpans": [{
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "mindtrace-agent"}}
                    ]
                },
                "scopeSpans": [{
                    "scope": {"name": "mindtrace-sdk", "version": "0.1.0"},
                    "spans": self._spans
                }]
            }]
        }
        
        try:
            data = json.dumps(payload).encode("utf-8")
            request = urllib.request.Request(
                self.endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                if response.status == 200:
                    print(f"[MindTrace] ✓ Exported {len(self._spans)} spans to {self.endpoint}")
                    self._spans = []
                    return True
                    
        except urllib.error.URLError as e:
            print(f"[MindTrace] ✗ Export failed: {e}")
        except Exception as e:
            print(f"[MindTrace] ✗ Error: {e}")
        
        return False
