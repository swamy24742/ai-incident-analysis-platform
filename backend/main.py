from backend.app.graph.workflow import graph
from pydantic import ValidationError
from fastapi import FastAPI, WebSocket,WebSocketDisconnect
from backend.app.websocket.manager import manager
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.redis import redis_client
import asyncio
import uuid
import time
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://localhost:52666",
        "http://127.0.0.1:4200",
        "http://localhost:*"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
@app.get("/")
def check_health():
    return {"message": "AI Debugging Assistant is running"}

@app.get("/redis-test")
async def redis_test():

    await redis_client.set("test", "redis working")

    value = await redis_client.get("test")

    return {
        "message": value
    }


async def process_job(job_id: str, data: dict, websocket: WebSocket):
    try:
        start = time.time()

        result = await graph.ainvoke({"job_id": job_id,"raw_log": data})

        print("TOTAL TIME:", time.time() - start)

        await manager.send_personal_message(websocket,{
            "event": "analysis_complete",
            "job_id": job_id,
            "parsed": result["parsed"],
            "root_cause": result["root_cause"],
            "fixes": result["fixes"]
        })

    except Exception as e:
        await manager.send_personal_message(websocket,{
            "event": "analysis_failed",
            "job_id": job_id,
            "error": str(e)
        })
@app.websocket("/ws/logs")
async def websocket_endpoint(websocket : WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            job_id = str(uuid.uuid4())

            # Immediately acknowledge
            await websocket.send_json({
                "event": "job_started",
                "job_id": job_id
            })
            # Run in background
            asyncio.create_task(process_job(job_id, data, websocket))
            print(f"Started job: {job_id}")
            
    except WebSocketDisconnect:
        print("Client disconnected")
        manager.disconnect(websocket)

