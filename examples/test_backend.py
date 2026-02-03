"""
Standalone test script to send traces directly to MindTrace backend.

This bypasses the OTEL SDK and sends traces directly via HTTP,
making it easier to test the full pipeline without dependencies.
"""

import json
import urllib.request
import urllib.error
import time
import uuid
import random

BACKEND_URL = "http://localhost:8000"

def generate_trace_id():
    return uuid.uuid4().hex[:32]

def generate_span_id():
    return uuid.uuid4().hex[:16]

def create_span(
    trace_id: str,
    span_id: str,
    name: str,
    operation_name: str,
    parent_span_id: str = "",
    duration_ms: float = 100,
    agent_id: str = "test-agent",
    tool_name: str = None,
    description: str = None,
):
    """Create a span in OTLP JSON format."""
    start_time = int(time.time() * 1e9)
    end_time = start_time + int(duration_ms * 1e6)
    
    attributes = [
        {"key": "gen_ai.operation.name", "value": {"stringValue": operation_name}},
        {"key": "gen_ai.provider.name", "value": {"stringValue": "test-provider"}},
        {"key": "mindtrace.agent.id", "value": {"stringValue": agent_id}},
    ]
    
    if tool_name:
        attributes.append({"key": "gen_ai.tool.name", "value": {"stringValue": tool_name}})
    if description:
        key = f"mindtrace.{operation_name}.description"
        attributes.append({"key": key, "value": {"stringValue": description}})
    
    return {
        "traceId": trace_id,
        "spanId": span_id,
        "parentSpanId": parent_span_id,
        "name": name,
        "kind": 1,  # INTERNAL
        "startTimeUnixNano": str(start_time),
        "endTimeUnixNano": str(end_time),
        "attributes": attributes,
        "events": [],
        "status": {"code": 1, "message": ""},  # OK
    }


def send_trace(spans: list):
    """Send spans to the MindTrace backend."""
    payload = {
        "resourceSpans": [{
            "resource": {
                "attributes": [
                    {"key": "service.name", "value": {"stringValue": "mindtrace-test"}},
                    {"key": "mindtrace.sdk.version", "value": {"stringValue": "0.1.0"}},
                ]
            },
            "scopeSpans": [{
                "scope": {"name": "mindtrace-sdk", "version": "0.1.0"},
                "spans": spans
            }]
        }]
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{BACKEND_URL}/v1/traces",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        
        with urllib.request.urlopen(request, timeout=10) as response:
            result = json.loads(response.read())
            return True, result
            
    except urllib.error.URLError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)


def generate_agent_trace():
    """Generate a realistic agent trace with TAO pattern."""
    trace_id = generate_trace_id()
    
    # Root span (agent session)
    root_span_id = generate_span_id()
    
    # Create spans following TAO pattern
    spans = []
    current_time = time.time()
    
    # 1. Root span
    root = create_span(
        trace_id=trace_id,
        span_id=root_span_id,
        name=f"agent_session test-agent",
        operation_name="chat",
        duration_ms=500,
        agent_id="test-agent",
    )
    spans.append(root)
    
    # 2. Thought: Analyze query
    thought1_id = generate_span_id()
    spans.append(create_span(
        trace_id=trace_id,
        span_id=thought1_id,
        parent_span_id=root_span_id,
        name="reasoning Analyzing user query",
        operation_name="reasoning",
        duration_ms=50 + random.randint(0, 30),
        description="Understanding user intent and extracting keywords",
    ))
    
    # 3. Action: Search knowledge base
    action1_id = generate_span_id()
    spans.append(create_span(
        trace_id=trace_id,
        span_id=action1_id,
        parent_span_id=root_span_id,
        name="execute_tool knowledge_search",
        operation_name="execute_tool",
        duration_ms=100 + random.randint(0, 50),
        tool_name="knowledge_search",
        description="Searching internal knowledge base for relevant information",
    ))
    
    # 4. Action: Web search (optional, conditional)
    if random.random() > 0.3:
        action2_id = generate_span_id()
        spans.append(create_span(
            trace_id=trace_id,
            span_id=action2_id,
            parent_span_id=root_span_id,
            name="execute_tool web_search",
            operation_name="execute_tool",
            duration_ms=150 + random.randint(0, 100),
            tool_name="web_search",
            description="Searching web for additional information",
        ))
    
    # 5. Observation: Process results
    obs1_id = generate_span_id()
    spans.append(create_span(
        trace_id=trace_id,
        span_id=obs1_id,
        parent_span_id=root_span_id,
        name="observe Processing search results",
        operation_name="observe",
        duration_ms=30 + random.randint(0, 20),
        description="Synthesizing and ranking search results",
    ))
    
    # 6. Thought: Formulate response
    thought2_id = generate_span_id()
    spans.append(create_span(
        trace_id=trace_id,
        span_id=thought2_id,
        parent_span_id=root_span_id,
        name="reasoning Formulating response",
        operation_name="reasoning",
        duration_ms=40 + random.randint(0, 20),
        description="Constructing final user response based on gathered information",
    ))
    
    return trace_id, spans


def main():
    print("=" * 60)
    print("MindTrace End-to-End Test")
    print("=" * 60)
    print()
    
    # Check backend health
    print(f"[1/3] Checking backend at {BACKEND_URL}...")
    try:
        with urllib.request.urlopen(f"{BACKEND_URL}/health", timeout=5) as response:
            if response.status == 200:
                print("      ✓ Backend is healthy")
            else:
                print(f"      ✗ Backend returned status {response.status}")
                return
    except Exception as e:
        print(f"      ✗ Backend not reachable: {e}")
        print("      Make sure the backend is running:")
        print("      cd packages/server && python -m uvicorn mindtrace_server.main:app --reload")
        return
    
    # Generate and send traces
    print()
    print("[2/3] Generating and sending traces...")
    
    traces_sent = 0
    for i in range(3):
        trace_id, spans = generate_agent_trace()
        success, result = send_trace(spans)
        
        if success:
            print(f"      ✓ Trace {i+1}: {trace_id[:16]}... ({len(spans)} spans)")
            traces_sent += 1
        else:
            print(f"      ✗ Trace {i+1} failed: {result}")
        
        time.sleep(0.5)  # Small delay between traces
    
    print()
    print(f"[3/3] Sent {traces_sent} traces to backend")
    
    # Verify traces in backend
    print()
    print("Verifying traces in backend...")
    try:
        with urllib.request.urlopen(f"{BACKEND_URL}/api/traces", timeout=5) as response:
            data = json.loads(response.read())
            trace_count = len(data.get("traces", []))
            print(f"      ✓ Backend has {trace_count} traces")
    except Exception as e:
        print(f"      ✗ Could not verify: {e}")
    
    print()
    print("=" * 60)
    print("✓ Test complete! Open http://localhost:3000 to view traces")
    print("=" * 60)


if __name__ == "__main__":
    main()
