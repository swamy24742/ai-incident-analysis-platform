# AI Incident Analysis Platform

![Python](https://img.shields.io/badge/Python-3.9-green)
![Angular](https://img.shields.io/badge/Angular-19-red)
![FastAPI](https://img.shields.io/badge/FastAPI-yellow)
![Redis](https://img.shields.io/badge/Redis-%23d52d1f)

Realtime AI-powered incident analysis platform using FastAPI, Angular, Redis, LangGraph, and LLMs.A

## System Design

The platform follows an event-driven realtime architecture.

1. **Frontend** sends incident logs through WebSockets.
2. **FastAPI** orchestrates AI workflow execution using LangGraph.
3. **Redis** caching prevents redundant LLM executions.
4. **ChromaDB** retrieves semantically similar historical incidents.
5. **Multi-agent analysis pipeline** generates:
   - parsed incident details
   - probable root cause
   - remediation suggestions
6. **Results stream back** to the UI in realtime.

## Architecture Diagram

```mermaid
graph TD
    UI[Angular Frontend] <-->|WebSockets| API[FastAPI Backend]
    API <--> LG[LangGraph Workflow]
    
    subgraph Agentic Pipeline
        LG --> Parser[Parser Agent]
        LG --> RootCause[Root Cause Agent]
        LG --> LLM[LLM Analyser - Gemini/Llama3]
        LG --> Fixes[Fix Suggester Agent]
    end

    API --> Redis[Redis Cache]
    API --> Chroma[ChromaDB - Vector Store]
```

## Example Incident Flow

**Input:**
```txt
Access to fetch at 'http://localhost:8000' blocked by CORS policy
```

**Pipeline:**
- **Parser Agent** identifies CORS-related frontend error
- **Root Cause Agent** detects missing Access-Control-Allow-Origin
- **LLM Analyzer** enriches low-confidence predictions
- **Fix Suggester** recommends backend CORS middleware configuration

**Output:**
- Root Cause
- Confidence Score
- Recommended Fixes

## Features
- **Realtime Analysis:** WebSocket integration streams real-time progress for incident parsing, root cause analysis, and fix generation.
- **AI-Powered Diagnostics:** Uses LLMs (Gemini 2.5/1.5, Llama3) via fallback chains to handle complex and low-confidence root cause predictions.
- **Agentic Workflow:** LangGraph orchestrates the multi-agent pipeline (Parsing -> Root Cause -> LLM Analyzer -> Fix Suggestions).
- **Historical Context:** Leverages ChromaDB vector store to fetch and match similar historical incidents to improve AI recommendations.
- **Resilient Infrastructure:** Implements local Ollama fallbacks and caching (Redis + TTLCache) to handle request failures, prevent loops, and optimize latency.

## Why Redis?

Redis is used to cache repeated incident analyses and reduce unnecessary LLM calls.

**Benefits:**
- Low latency repeated responses
- Reduced AI token usage
- Faster realtime UX
- Temporary TTL-based caching for incident lookups

## Scalability Considerations

Designed with future scalability in mind:
- Stateless FastAPI services
- Redis-backed shared caching
- Async workflow execution
- Provider fallback orchestration
- WebSocket-based realtime event streaming

## Tech Stack

### Frontend
- **Framework:** Angular 19
- **Languages:** TypeScript, HTML, CSS
- **Core Libraries:** RxJS, Zone.js

### Backend
- **Framework:** FastAPI
- **Workflow & AI:** LangGraph, LangChain
- **Database/Cache:** Redis, ChromaDB (Vector Store), TTLCache
- **LLM Providers:** Google Generative AI (Gemini), Ollama (Local Llama 3)
- **Concurrency:** Asyncio

## Setup Instructions

### Prerequisites
- Node.js & npm (v18+)
- Python 3.9+
- Redis Server
- Ollama (running locally with `llama3` model for fallback)
- Google API Key (for Gemini)

### Backend Setup
1. Navigate to the local repository root (example: `AI_Debugging_Assistant`).
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```
3. Install dependencies (assuming a `requirements.txt` exists):
   ```bash
   pip install -r backend/requirements.txt
   ```
4. Set up environment variables (e.g., `GOOGLE_API_KEY`).
5. Ensure the Redis server is running locally on port 6379.
6. Start the FastAPI server:
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```

### Frontend Setup
1. Navigate to the `frontend` directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Angular development server:
   ```bash
   npm start
   ```
4. Open your browser and navigate to the local Angular server URL.

## Future Improvements
- **Authentication & Authorization:** Add user role management.
- **Extended Provider Integration:** Include support for additional LLM providers (e.g., OpenAI, Anthropic).
- **Historical Dashboard Analytics:** Build advanced UI views to explore parsed issues and metrics over time.
- **Advanced Vector Search:** Utilize custom embeddings for better incident matching.
- **Deployment & Dockerization:** Provide complete `docker-compose.yml` configs for simplified production deployments.
