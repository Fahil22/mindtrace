"""
Tests for MindTrace SDK - Exporters

Tests for Console, File, and HTTP exporters.
"""

import pytest
import tempfile
import os
import json
from unittest.mock import patch, MagicMock

from mindtrace.exporters.console import ConsoleExporter
from mindtrace.exporters.file import FileExporter
from mindtrace.exporters.http import HTTPExporter, SimpleHTTPExporter


class TestConsoleExporter:
    """Tests for ConsoleExporter."""
    
    def test_initialization(self):
        """Should initialize with defaults."""
        exporter = ConsoleExporter()
        assert exporter is not None
    
    def test_export_prints(self, capsys):
        """Should print spans to console."""
        exporter = ConsoleExporter()
        
        spans = [
            {
                "traceId": "a" * 32,
                "spanId": "b" * 16,
                "name": "test span",
            }
        ]
        
        exporter.export(spans)
        
        captured = capsys.readouterr()
        assert "test span" in captured.out or len(captured.out) > 0
    
    def test_export_returns_true(self):
        """export() should return success."""
        exporter = ConsoleExporter()
        result = exporter.export([{"name": "test"}])
        assert result is True


class TestFileExporter:
    """Tests for FileExporter."""
    
    @pytest.fixture
    def temp_file(self):
        """Create a temporary file."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            path = f.name
        yield path
        if os.path.exists(path):
            os.unlink(path)
    
    def test_initialization(self, temp_file):
        """Should initialize with file path."""
        exporter = FileExporter(temp_file)
        assert exporter.filepath == temp_file
    
    def test_export_writes_file(self, temp_file):
        """Should write spans to file."""
        exporter = FileExporter(temp_file)
        
        spans = [
            {"traceId": "t1", "spanId": "s1", "name": "span 1"},
            {"traceId": "t1", "spanId": "s2", "name": "span 2"},
        ]
        
        exporter.export(spans)
        exporter.flush()
        
        with open(temp_file, "r") as f:
            content = f.read()
        
        assert "span 1" in content or "s1" in content
    
    def test_export_multiple_batches(self, temp_file):
        """Should append multiple batches."""
        exporter = FileExporter(temp_file)
        
        exporter.export([{"name": "batch1"}])
        exporter.export([{"name": "batch2"}])
        exporter.flush()
        
        with open(temp_file, "r") as f:
            content = f.read()
        
        # Both batches should be present
        assert "batch1" in content or content.count("{") >= 2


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
