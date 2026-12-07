"""
Tests for MindTrace SDK - Exporters

Tests for Console, File, and HTTP exporters.
"""

import io
import pytest
import tempfile
import os
import json
from unittest.mock import patch, MagicMock

from mindtrace.exporters.console import ConsoleExporter
from mindtrace.exporters.file import FileExporter
from mindtrace.exporters.http import HTTPExporter, SimpleHTTPExporter


def _emit_span(span_exporter, name="test span"):
    """Run one real span through an OTEL span exporter."""
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor

    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(span_exporter))
    with provider.get_tracer("mindtrace-tests").start_as_current_span(name):
        pass
    provider.shutdown()


class TestConsoleExporter:
    """Tests for ConsoleExporter."""

    def test_initialization(self):
        """Should initialize with defaults."""
        exporter = ConsoleExporter()
        assert exporter.get_otel_exporter() is not None

    def test_export_prints(self):
        """Should write exported spans to its output stream."""
        span_exporter = ConsoleExporter().get_otel_exporter()
        span_exporter.out = io.StringIO()
        _emit_span(span_exporter, "test span")
        assert "test span" in span_exporter.out.getvalue()

    def test_custom_formatter(self):
        """Should use a custom formatter when given."""
        span_exporter = ConsoleExporter(
            service_formatter=lambda span: f"SPAN:{span.name}\n"
        ).get_otel_exporter()
        span_exporter.out = io.StringIO()
        _emit_span(span_exporter, "formatted")
        assert "SPAN:formatted" in span_exporter.out.getvalue()


class TestFileExporter:
    """Tests for FileExporter."""

    def test_initialization(self, tmp_path):
        """Should create the output directory."""
        out = tmp_path / "traces"
        FileExporter(output_dir=str(out))
        assert out.is_dir()

    def test_export_writes_file(self, tmp_path):
        """Should write one JSON line per span, in a file per trace."""
        exporter = FileExporter(output_dir=str(tmp_path))
        _emit_span(exporter.get_otel_exporter(), "span 1")
        files = list(tmp_path.glob("trace_*.jsonl"))
        assert len(files) == 1
        record = json.loads(files[0].read_text().splitlines()[0])
        assert record["name"] == "span 1"

    def test_export_multiple_batches(self, tmp_path):
        """Should keep spans from separate exports."""
        exporter = FileExporter(output_dir=str(tmp_path), one_file_per_trace=False)
        _emit_span(exporter.get_otel_exporter(), "batch1")
        _emit_span(exporter.get_otel_exporter(), "batch2")
        content = "".join(f.read_text() for f in tmp_path.glob("*.jsonl"))
        assert "batch1" in content and "batch2" in content


class TestHTTPExporter:
    """Tests for HTTPExporter."""
    
    def test_initialization(self):
        """Should initialize with defaults."""
        exporter = HTTPExporter()
        
        assert exporter.endpoint == "http://localhost:8000/v1/traces"
        assert exporter.batch_size == 10
        assert exporter.flush_interval == 5.0
    
    def test_custom_endpoint(self):
        """Should accept custom endpoint."""
        exporter = HTTPExporter(endpoint="http://custom:9000/traces")
        
        assert exporter.endpoint == "http://custom:9000/traces"
    
    def test_export_queues_spans(self):
        """export() should queue spans for sending."""
        exporter = HTTPExporter()
        
        result = exporter.export([{"name": "test"}])
        
        assert result is True
        exporter.shutdown()
    
    def test_shutdown(self):
        """shutdown() should complete without error."""
        exporter = HTTPExporter()
        
        exporter.export([{"name": "test1"}])
        exporter.export([{"name": "test2"}])
        exporter.shutdown()
        
        # Should complete without hanging


class TestSimpleHTTPExporter:
    """Tests for SimpleHTTPExporter."""
    
    def test_initialization(self):
        """Should initialize with defaults."""
        exporter = SimpleHTTPExporter()
        
        assert exporter.endpoint == "http://localhost:8000/v1/traces"
    
    def test_add_span(self):
        """add_span() should accumulate spans."""
        exporter = SimpleHTTPExporter()
        
        exporter.add_span({"name": "span1"})
        exporter.add_span({"name": "span2"})
        
        assert len(exporter._spans) == 2
    
    @patch("urllib.request.urlopen")
    def test_flush_sends_request(self, mock_urlopen):
        """flush() should send HTTP request."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.__enter__ = MagicMock(return_value=mock_response)
        mock_response.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_response
        
        exporter = SimpleHTTPExporter()
        exporter.add_span({"traceId": "t1", "spanId": "s1", "name": "test"})
        
        result = exporter.flush()
        
        assert mock_urlopen.called
    
    def test_flush_clears_spans_on_success(self):
        """flush() should clear spans after successful send."""
        exporter = SimpleHTTPExporter()
        exporter.add_span({"name": "test"})
        
        # Mock successful send
        with patch("urllib.request.urlopen") as mock:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.__enter__ = MagicMock(return_value=mock_response)
            mock_response.__exit__ = MagicMock(return_value=False)
            mock.return_value = mock_response
            
            exporter.flush()
        
        assert len(exporter._spans) == 0


class TestExporterOTELCompliance:
    """Tests for OTEL protocol compliance."""
    
    def test_payload_format(self):
        """Exported payload should follow OTLP JSON format."""
        exporter = SimpleHTTPExporter()
        
        span = {
            "traceId": "a" * 32,
            "spanId": "b" * 16,
            "name": "test",
            "kind": 1,
            "startTimeUnixNano": "1000000000000000000",
            "endTimeUnixNano": "1000100000000000000",
            "attributes": [],
            "events": [],
            "status": {"code": 1},
        }
        
        exporter.add_span(span)
        
        # Get the payload that would be sent
        with patch("urllib.request.urlopen") as mock:
            mock_response = MagicMock()
            mock_response.status = 200
            mock_response.__enter__ = MagicMock(return_value=mock_response)
            mock_response.__exit__ = MagicMock(return_value=False)
            mock.return_value = mock_response
            
            exporter.flush()
            
            # Check the request that was made
            if mock.called:
                call_args = mock.call_args
                request = call_args[0][0]
                data = json.loads(request.data.decode("utf-8"))
                
                assert "resourceSpans" in data
                assert len(data["resourceSpans"]) > 0
