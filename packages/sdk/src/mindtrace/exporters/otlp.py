"""
OTLP exporter for sending traces to OTLP-compatible backends.
"""

from typing import Optional, Dict, TYPE_CHECKING

from mindtrace.exporters.base import BaseExporter

if TYPE_CHECKING:
    from opentelemetry.sdk.trace.export import SpanExporter


class OTLPExporter(BaseExporter):
    """
    OTLP exporter for sending traces to OpenTelemetry-compatible backends.
    
    Supports both gRPC and HTTP protocols for trace export.
    This is the recommended exporter for production use with the
    MindTrace server or other OTLP-compatible backends.
    
    Example:
        >>> from mindtrace import configure
        >>> from mindtrace.exporters import OTLPExporter
        >>> 
        >>> # gRPC export (default)
        >>> configure(exporter=OTLPExporter(
        ...     endpoint="http://localhost:4317",
        ... ))
        >>> 
        >>> # HTTP export
        >>> configure(exporter=OTLPExporter(
        ...     endpoint="http://localhost:4318/v1/traces",
        ...     protocol="http",
        ... ))
    """
    
    def __init__(
        self,
        endpoint: str = "http://localhost:4317",
        protocol: str = "grpc",
        headers: Optional[Dict[str, str]] = None,
        insecure: bool = True,
        compression: Optional[str] = None,
        timeout: int = 10,
    ):
        """
        Initialize the OTLP exporter.
        
        Args:
            endpoint: OTLP endpoint URL
            protocol: Protocol to use ("grpc" or "http")
            headers: Optional headers for authentication
            insecure: Whether to use insecure connection (for gRPC)
            compression: Compression algorithm ("gzip" or None)
            timeout: Export timeout in seconds
        """
        self.endpoint = endpoint
        self.protocol = protocol.lower()
        self.headers = headers or {}
        self.insecure = insecure
        self.compression = compression
        self.timeout = timeout
        self._exporter: Optional["SpanExporter"] = None
    
    def get_otel_exporter(self) -> "SpanExporter":
        """Get the underlying OTLP exporter."""
        if self._exporter is None:
            self._exporter = self._create_exporter()
        return self._exporter
    
    def _create_exporter(self) -> "SpanExporter":
        """Create the appropriate OTLP exporter based on protocol."""
        if self.protocol == "http":
            return self._create_http_exporter()
        else:
            return self._create_grpc_exporter()
    
    def _create_grpc_exporter(self) -> "SpanExporter":
        """Create gRPC-based OTLP exporter."""
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (
                OTLPSpanExporter as GRPCExporter
            )
            
            # Handle compression
            compression_val = None
            if self.compression == "gzip":
                from opentelemetry.exporter.otlp.proto.grpc._log_exporter import Compression
                compression_val = Compression.Gzip
            
            return GRPCExporter(
                endpoint=self.endpoint,
                insecure=self.insecure,
                headers=self.headers or None,
                timeout=self.timeout,
                compression=compression_val,
            )
        except ImportError as e:
            raise ImportError(
                "OTLP gRPC exporter requires 'opentelemetry-exporter-otlp-proto-grpc'. "
                "Install with: pip install opentelemetry-exporter-otlp-proto-grpc"
            ) from e
    
    def _create_http_exporter(self) -> "SpanExporter":
        """Create HTTP-based OTLP exporter."""
        try:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter as HTTPExporter
            )
            
            return HTTPExporter(
                endpoint=self.endpoint,
                headers=self.headers or None,
                timeout=self.timeout,
                compression=self.compression,
            )
        except ImportError as e:
            raise ImportError(
                "OTLP HTTP exporter requires 'opentelemetry-exporter-otlp-proto-http'. "
                "Install with: pip install opentelemetry-exporter-otlp-proto-http"
            ) from e
    
    def shutdown(self) -> None:
        """Shutdown the exporter."""
        if self._exporter:
            self._exporter.shutdown()
