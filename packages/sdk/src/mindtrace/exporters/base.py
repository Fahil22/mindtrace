"""
Base exporter interface for MindTrace SDK.
"""

from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from opentelemetry.sdk.trace.export import SpanExporter


class BaseExporter(ABC):
    """
    Abstract base class for MindTrace exporters.
    
    Exporters are responsible for sending span data to various backends.
    Implementations must provide the get_otel_exporter() method that returns
    an OpenTelemetry SpanExporter instance.
    """
    
    @abstractmethod
    def get_otel_exporter(self) -> "SpanExporter":
        """
        Get the underlying OpenTelemetry SpanExporter.
        
        Returns:
            An OpenTelemetry SpanExporter instance
        """
        pass
    
    @abstractmethod
    def shutdown(self) -> None:
        """
        Shutdown the exporter.
        
        Called when the tracer provider is shutting down.
        """
        pass
