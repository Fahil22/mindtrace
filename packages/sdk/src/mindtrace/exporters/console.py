"""
Console exporter for development and debugging.
"""

from typing import TYPE_CHECKING

from opentelemetry.sdk.trace.export import ConsoleSpanExporter as OTELConsoleExporter

from mindtrace.exporters.base import BaseExporter

if TYPE_CHECKING:
    from opentelemetry.sdk.trace.export import SpanExporter


class ConsoleExporter(BaseExporter):
    """
    Console exporter for development and debugging.
    
    Prints span data to stdout in a readable format.
    Useful for local development and debugging.
    
    Example:
        >>> from mindtrace import configure
        >>> from mindtrace.exporters import ConsoleExporter
        >>> 
        >>> configure(exporter=ConsoleExporter())
    """
    
    def __init__(self, service_formatter=None):
        """
        Initialize the console exporter.
        
        Args:
            service_formatter: Optional custom formatter for output
        """
        self._exporter = OTELConsoleExporter(
            service_name_filter=None,
            formatter=service_formatter,
        )
    
    def get_otel_exporter(self) -> "SpanExporter":
        """Get the underlying OTEL ConsoleSpanExporter."""
        return self._exporter
    
    def shutdown(self) -> None:
        """Shutdown the exporter."""
        self._exporter.shutdown()
