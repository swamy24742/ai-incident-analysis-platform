
from backend.app.db.chroma_store import find_similar_incidents
from backend.app.db.chroma_store import save_incident
from backend.app.websocket.manager import manager
from backend.app.utils import config
from backend.app.agents.root_cause import RootCauseData
from backend.app.agents.parser import ParserData
from backend.app.models.log_schema import LogSchema
from backend.app.agents.fix_suggester import suggest_fixes
from backend.app.agents.root_cause import analyze_root_cause
from backend.app.agents.parser import parse_log
from langgraph.graph import StateGraph,START,END
from backend.app.graph.state import GraphState
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
import hashlib
import json
import asyncio
# We replace TTLCache with Redis to enable a scalable, distributed cache.
# Purpose: An in-memory dict like TTLCache only works for a single process. 
# Redis ensures all FastAPI workers share the same LLM inference cache,
# reducing identical API calls across scaled instances.
from backend.app.core.redis import redis_client

builder = StateGraph(state_schema=GraphState)

async def stream_node_progress(job_id: str, step: str, status: str):
    await manager.send_personal_message({
        "event": "progress",
        "job_id": job_id,
        "step": step,
        "status": status
    })
    
async def parser_node(state: GraphState):
    await stream_node_progress(state["job_id"],"parse", "started")

    validated = LogSchema(**state["raw_log"])
    parsed = parse_log(validated)

    await stream_node_progress(state["job_id"],"parse", "completed")
    return {"parsed": parsed.model_dump()}

async def root_cause_node(state: GraphState):
    await stream_node_progress(state["job_id"],"root", "started")

    parsed_obj = ParserData(**state["parsed"])
    root = analyze_root_cause(parsed_obj)

    await stream_node_progress(state["job_id"],"root", "completed")
    attempts = state.get("attempts", 0) + 1
    return {"root_cause": root.model_dump(), "attempts": attempts}

async def fix_suggester_node(state: GraphState):
    await stream_node_progress(state["job_id"],"fix", "started")

    parsed_obj = ParserData(**state["parsed"])
    root_obj = RootCauseData(**state["root_cause"])
    fixes = suggest_fixes(parsed_obj, root_obj)

    try:
        if state["root_cause"]["confidence"] >= 0.75:
           await asyncio.to_thread(save_incident(
                parsed=state["parsed"],
                root_cause=state["root_cause"],
                fixes=fixes.model_dump()
            ))
    except Exception as e:
        print(f"Chroma save failed: {e}")
        
    await stream_node_progress(state["job_id"],"fix", "completed")
    return {"fixes": fixes.model_dump()}

def route_after_root(state: GraphState):
    if state["root_cause"]["confidence"] >= 0.8:
        return "fix"
    elif state.get("attempts", 0) >= 2:
        return "fix"
    else:
        return "llm_analyser"

def _format_similar_incidents(similar_incidents: list[dict]) -> str:
    if not similar_incidents:
        return "No similar incidents found."

    blocks = []
    for index, item in enumerate(similar_incidents, start=1):
        blocks.append(
            f"""Similar incident {index}:
id: {item.get("id")}
distance: {item.get("distance")}
metadata: {item.get("metadata")}
document:
{item.get("document")}
"""
        )
    return "\n\n".join(blocks)

async def llm_analyser_node(state: GraphState):
    
    incident_hash = hashlib.sha256(
    json.dumps(state["parsed"], sort_keys=True).encode()
).hexdigest()

    # Check if this incident analysis is already cached in Redis
    # Purpose: Over time, the same recurring errors hit our system.
    # By querying Redis for an existing incident hash, we avoid slow
    # and expensive LLM calls, returning the analysis instantly.
    try:
        cached_result = await redis_client.get(incident_hash)
    except Exception as e:
        print(f"Redis query failed: {e}")
        cached_result = None
    if cached_result:
        return {"root_cause": json.loads(cached_result),
    "llm_used": "cache",
            "similar_incidents": []}
        
    await stream_node_progress(state["job_id"],"llm_analyser", "started")

    try:
        similar_incidents = await asyncio.to_thread(find_similar_incidents,
            parsed=state["parsed"],
            n_results=3
        )
    except Exception as e:
        print(f"Chroma query failed: {e}")
        similar_incidents = []

    similar_context = _format_similar_incidents(similar_incidents)

    # here we are calling the gemini model to get the accuarate response
    gemini_25 = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=config.GOOGLE_API_KEY,
    )
    
    gemini_15 = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=config.GOOGLE_API_KEY,
    )

    # Note: Ensure Ollama is running locally or at the specified base_url
    ollama_model = ChatOllama(model="llama3") 

    
    prompt = f"""You are a senior production incident analyst.
Parsed incident:{state['parsed']}
Current low-confidence diagnosis:{state['root_cause']}
Similar historical incidents:{similar_context}
Instructions:
- Improve the diagnosis.
- Use the current incident as the primary signal.
- Use historical incidents only as supporting evidence.
- If historical incidents conflict with the current incident, prioritize the current incident.
Return ONLY valid JSON:
{{
  "probable_cause": "...",
  "confidence": 0.0 to 1.0,
  "recommendation": "..."
}}"""
    try:
        # 2. Wrap each model with structured output
        # This ensures every fallback understands the 'RootCauseData' schema
        primary_llm = gemini_25.with_structured_output(RootCauseData)
        fallback_1 = gemini_15.with_structured_output(RootCauseData)
        fallback_2 = ollama_model.with_structured_output(RootCauseData)

        # 3. Create the fallback chain
        # The list is tried in order. If gemini_25 fails, it hits gemini_15, then Ollama.
        llm_chain = primary_llm.with_fallbacks([fallback_1, fallback_2])
        # Note: Use ainvoke (async) for async functions!
        response = await asyncio.wait_for(
    llm_chain.ainvoke(prompt),
    timeout=10
)
        used_method = "llm_fallback_chain"
        
    except Exception as e:
        # --- EMERGENCY MANUAL FALLBACK ---
        # If Gemini AND Ollama fail, we manually create a RootCauseData object
        print(f"CRITICAL FAILURE: All models failed. Error: {e}")
        
        response = RootCauseData(
            probable_cause="System Error: AI analysis unavailable.",
            confidence=0.0,
            recommendation="Please review logs manually. All AI analysis services are currently unreachable."
        )
        used_method = "manual_emergency_backup"
    if used_method == "llm_fallback_chain":
        # Save the successful LLM generation output into Redis for 1 hour (3600 seconds)
        # Purpose: Persists the analysis under the specific incident hash.
        # Future identical incident profiles will rapidly fetch this from Redis
        # instead of re-running the LangChain models.
        await redis_client.setex(incident_hash, 3600, json.dumps(response.model_dump()))

    await stream_node_progress(state["job_id"],"llm_analyser", "completed")
    return {"root_cause": response.model_dump(),
   "llm_used": used_method,
   "similar_incidents": similar_incidents}

builder.add_node("parse",parser_node)
builder.add_node("root",root_cause_node)
builder.add_node("llm_analyser", llm_analyser_node)
builder.add_node("fix",fix_suggester_node)

builder.add_edge(START,"parse")
builder.add_edge("parse","root")

builder.add_conditional_edges(
    "root",
    route_after_root,
    {
        "fix": "fix",
        "llm_analyser": "llm_analyser"
    }
)

builder.add_edge("llm_analyser", "fix")
builder.add_edge("fix",END)

graph = builder.compile()