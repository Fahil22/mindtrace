# MindTrace
<img width="1918" height="606" alt="image" src="https://github.com/user-attachments/assets/293a0499-ce57-4de2-ab55-dda3dc0a6ed1" />
<img width="1916" height="626" alt="image" src="https://github.com/user-attachments/assets/a7a4e182-fa83-47d4-a9db-440ed6244938" />

<div align="center">

![MindTrace](https://img.shields.io/badge/MindTrace-v0.1.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-GenAI-orange)

**🔍 Open-source observability platform for AI Agents**

*Capture "Thoughts," "Actions," and "Observations" in OpenTelemetry-compliant format and visualize them in a cinematic timeline.*

[Quick Start](#quick-start) • [Features](#features) • [Documentation](#documentation) • [Contributing](#contributing)

</div>

---

## Features

| Feature | Description |
|---------|-------------|
| 🐍 **Python SDK** | Non-intrusive decorators and context managers |
| 📊 **OTEL Compliant** | Full OpenTelemetry GenAI semantic conventions |
| ⚡ **Real-time Streaming** | WebSocket-based live trace updates |
| 🎬 **Timeline Scrubber** | Video-editor-style span visualization |
| 🔀 **Time-Travel Debug** | Fork agent state at any span |
| 🔒 **PII Masking** | Built-in sensitive data protection |

## Quick Start

### Installation

```bash
# Install the SDK from GitHub
pip install "git+https://github.com/Fahil22/mindtrace.git#subdirectory=packages/sdk"

# Or from source
git clone https://github.com/Fahil22/mindtrace.git
cd mindtrace/packages/sdk
pip install -e .
```

### Usage

```python
from mindtrace import thought, action, observation, configure

# Configure (optional)
configure(service_name="my-agent", capture_state=True)

@thought("Planning next steps")
async def plan_strategy(context):
    return analyze(context)

@action(tool_name="web_search")
async def search_web(query: str):
    return await fetch_results(query)

@observation("Processing results")
async def observe_result(result):
    return evaluate(result)
```

### Using the Context Manager

```python
from mindtrace import MindTracer

with MindTracer(agent_id="research-agent", capture_state=True) as tracer:
    with tracer.thought("Analyzing query"):
        tracer.update_state("intent", "question")
    
    with tracer.action("Search", tool_name="search"):
        results = search("AI observability")
        tracer.update_state("results", results)
    
    with tracer.observation("Processing"):
        answer = summarize(results)
```

### Start the Server

```bash
cd packages/server
pip install -e .
python -m uvicorn mindtrace_server.main:app --reload
```

### Open the UI

```bash
cd packages/ui
npm install
npm run dev
```

Navigate to `http://localhost:3000` to view the timeline visualization.

## Architecture

```
mindtrace/
├── packages/
│   ├── sdk/          # Python SDK - decorators, context managers, exporters
│   ├── server/       # FastAPI Backend - OTLP collector, DuckDB storage
│   └── ui/           # Next.js Frontend - timeline visualization
└── examples/         # Example agent integrations
```

## PII Masking

Built-in protection for sensitive data:

```python
from mindtrace import configure

configure(
    pii_masking=True,
    pii_mode="PARTIAL",  # REDACT, HASH, or PARTIAL
)

# Emails: user@example.com → ***@example.com
# Phones: 555-123-4567 → ***-***-4567
# Credit cards: 4111111111111111 → ************1111
```

## Documentation

- [SDK](packages/sdk/README.md)
- [Server](packages/server/README.md)
- [Examples](examples/README.md)

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Status

Alpha (v0.1.0). The SDK test suite passes (`cd packages/sdk && pytest`); the server test suite is being realigned with the current API.

## License

MIT License - see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with ❤️ for the AI Agent community**

</div>
