# mindtrace-server

FastAPI backend for MindTrace: receives OTLP traces from the SDK, stores them in DuckDB,
and streams live updates to the UI over WebSocket.

```bash
pip install -e .
python -m uvicorn mindtrace_server.main:app --reload
```

The API runs on http://localhost:8000. See the [root README](../../README.md) for the full setup.
