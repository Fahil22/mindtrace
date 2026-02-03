# Changelog

All notable changes to MindTrace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-02-03

### Added
- Initial release of MindTrace
- **SDK (mindtrace-sdk)**
  - `@thought`, `@action`, `@observation` decorators
  - `MindTracer` context manager with state capture
  - PII masking middleware (REDACT, HASH, PARTIAL modes)
  - Console, File, HTTP, and OTLP exporters
  - OTEL GenAI semantic conventions support
- **Backend (mindtrace-server)**
  - FastAPI server with OTLP/HTTP collector
  - DuckDB analytical storage
  - WebSocket real-time streaming
  - REST API for trace retrieval
- **Frontend (mindtrace-ui)**
  - Next.js 15 with cinematic dark theme
  - Timeline Scrubber with playhead and zoom
  - Trace list with filtering
  - Span details panel
- **Examples**
  - Research agent demonstrating TAO pattern
  - Backend test script

### Known Limitations
- OTLP gRPC exporter requires `opentelemetry-exporter-otlp` package
- WebSocket streaming is experimental
- UI is desktop-optimized
