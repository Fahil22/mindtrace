# MindTrace Examples

This directory contains example agents demonstrating MindTrace instrumentation.

## Running the Examples

1. Start the MindTrace server:
   ```bash
   cd packages/server
   uvicorn mindtrace_server.main:app --reload
   ```

2. Start the MindTrace UI:
   ```bash
   cd packages/ui
   npm run dev
   ```

3. Run an example agent:
   ```bash
   python examples/research_agent.py
   ```

4. View traces at http://localhost:3000

## Examples

### research_agent.py

A simple research agent that demonstrates the TAO (Thought-Action-Observation) pattern:

- **Thought**: Analyzes user queries to understand intent
- **Action**: Searches knowledge base and web for information  
- **Observation**: Processes and synthesizes results
- **Thought**: Formulates the final response

The agent uses both decorators and context managers to show different instrumentation approaches.
