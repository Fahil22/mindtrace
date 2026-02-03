"""
Exporters package for MindTrace SDK.
"""

from mindtrace.exporters.base import BaseExporter
from mindtrace.exporters.console import ConsoleExporter
from mindtrace.exporters.file import FileExporter
from mindtrace.exporters.http import HTTPExporter, SimpleHTTPExporter

__all__ = [
    "BaseExporter",
    "ConsoleExporter",
    "FileExporter",
    "HTTPExporter",
    "SimpleHTTPExporter",
]

# OTLP exporter is optional (requires opentelemetry-exporter-otlp)
try:
    from mindtrace.exporters.otlp import OTLPExporter
    __all__.append("OTLPExporter")
except ImportError:
    pass

