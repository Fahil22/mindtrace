"""
Example AI Agent with MindTrace Instrumentation

This demonstrates how to instrument an AI agent with MindTrace
to capture Thoughts, Actions, and Observations.
"""

import asyncio
import random
from typing import List, Dict, Any

from mindtrace import thought, action, observation, MindTracer, configure
from mindtrace.exporters import ConsoleExporter

# Configure MindTrace with console output for testing
configure(
    service_name="example-agent",
    capture_content=True,
    capture_state=True,
    pii_masking=False,
    console_output=True,  # Print spans to console for visibility
)



# Simulated knowledge base
KNOWLEDGE_BASE = {
    "python": "Python is a high-level programming language known for its readability.",
    "typescript": "TypeScript is a typed superset of JavaScript.",
    "react": "React is a JavaScript library for building user interfaces.",
    "opentelemetry": "OpenTelemetry provides observability for distributed systems.",
    "agents": "AI agents are systems that can perceive, reason, and act autonomously.",
}


@thought("Analyzing user query")
async def analyze_query(query: str) -> Dict[str, Any]:
    """Analyze the user's query to understand intent."""
    await asyncio.sleep(0.1)  # Simulate processing
    
    # Simple keyword extraction
    keywords = [word.lower() for word in query.split() if len(word) > 3]
    intent = "question" if "?" in query else "statement"
    
    return {
        "original_query": query,
        "keywords": keywords,
        "intent": intent,
        "confidence": random.uniform(0.7, 0.99),
    }


@action(tool_name="knowledge_search", description="Search the knowledge base")
async def search_knowledge(keywords: List[str]) -> List[Dict[str, str]]:
    """Search the knowledge base for relevant information."""
    await asyncio.sleep(0.15)  # Simulate search latency
    
    results = []
    for keyword in keywords:
        for topic, content in KNOWLEDGE_BASE.items():
            if keyword in topic or keyword in content.lower():
                results.append({
                    "topic": topic,
                    "content": content,
                    "relevance": random.uniform(0.6, 1.0),
                })
    
    return results


@action(tool_name="web_search", description="Search the web")
async def web_search(query: str) -> List[Dict[str, str]]:
    """Simulate a web search."""
    await asyncio.sleep(0.2)  # Simulate network latency
    
    # Simulated results
    return [
        {
            "title": f"Result about {query}",
            "url": f"https://example.com/{query.replace(' ', '-')}",
            "snippet": f"This is information about {query}...",
        }
    ]


@observation("Processing search results")
async def process_results(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Process and synthesize search results."""
    await asyncio.sleep(0.05)
    
    if not results:
        return {
            "found_information": False,
            "summary": "No relevant information found.",
        }
    
    # Sort by relevance
    sorted_results = sorted(
        results, 
        key=lambda x: x.get("relevance", 0), 
        reverse=True
    )
    
    return {
        "found_information": True,
        "result_count": len(results),
        "top_result": sorted_results[0] if sorted_results else None,
        "summary": f"Found {len(results)} relevant results.",
    }


@thought("Formulating response")
async def formulate_response(
    query: str,
    analysis: Dict[str, Any],
    processed: Dict[str, Any],
) -> str:
    """Formulate the final response based on gathered information."""
    await asyncio.sleep(0.1)
    
    if not processed.get("found_information"):
        return f"I couldn't find specific information about '{query}'. Could you rephrase your question?"
    
    top_result = processed.get("top_result", {})
    response = f"Based on my analysis: {top_result.get('content', 'No details available')}"
    
    return response


async def process_query(query: str) -> str:
    """
    Main agent loop: process a user query through the TAO pattern.
    
    TAO = Thought -> Action -> Observation
    """
    # Use MindTracer context manager for manual span control
    with MindTracer(
        agent_id="research-agent",
        session_id="demo-session",
        capture_state=True,
    ) as tracer:
        
        # Thought: Analyze the query
        with tracer.thought("Understanding user intent") as span:
            analysis = await analyze_query(query)
            tracer.update_state({"query_analysis": analysis})
        
        # Action: Search for information
        with tracer.action("knowledge_search", tool_name="knowledge_search"):
            kb_results = await search_knowledge(analysis["keywords"])
        
        # Check if we need web search
        if len(kb_results) < 2:
            with tracer.action("web_search", tool_name="web_search"):
                web_results = await web_search(query)
                kb_results.extend([{
                    "topic": r["title"],
                    "content": r["snippet"],
                    "relevance": 0.5,
                } for r in web_results])
        
        # Observation: Process results
        with tracer.observation("Analyzing gathered information"):
            processed = await process_results(kb_results)
            tracer.update_state({"processed_results": processed})
        
        # Thought: Formulate response
        response = await formulate_response(query, analysis, processed)
        
        return response


async def main():
    """Run the example agent with sample queries."""
    print("=" * 60)
    print("MindTrace Example Agent")
    print("=" * 60)
    print()
    
    queries = [
        "What is Python?",
        "Tell me about OpenTelemetry and observability",
        "How do AI agents work?",
        "What is the best programming language?",
    ]
    
    for i, query in enumerate(queries, 1):
        print(f"\n[Query {i}] {query}")
        print("-" * 40)
        
        try:
            response = await process_query(query)
            print(f"Response: {response}")
        except Exception as e:
            print(f"Error: {e}")
        
        print()
    
    print("=" * 60)
    print("Check MindTrace UI at http://localhost:3000 to view traces!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
