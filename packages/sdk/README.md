# MindTrace SDK

Python SDK for AI Agent observability with OpenTelemetry-native instrumentation.

## Installation

```bash
pip install mindtrace
```

## Usage

### Decorators

```python
from mindtrace import thought, action, observation

@thought("Analyzing user intent")
async def analyze_intent(message: str):
    return parsed_intent

@action(tool_name="web_search")
async def search(query: str):
    return results

@observation("Evaluating response quality")
async def evaluate(response):
    return quality_score
```

### Context Managers

```python
from mindtrace import MindTracer

with MindTracer(agent_id="my-agent") as tracer:
    with tracer.thought("Planning"):
        plan = create_plan()
    
    with tracer.action("Executing", tool_name="api_call"):
        result = call_api()
```

### Configuration

```python
from mindtrace import configure
from mindtrace.exporters.otlp import OTLPExporter

configure(
    exporter=OTLPExporter(endpoint="http://localhost:4317"),
    pii_masking=True,
    capture_state=True,
)
```
