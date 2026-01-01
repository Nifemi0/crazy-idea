from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict, List
from .manager import ConnectionManager
from .models import TaskAssignment, TaskResult, Heartbeat, TaskType
from .database import init_db, SessionLocal, Worker, register_worker_if_new, process_reward, slash_worker
import json
import asyncio

app = FastAPI()
manager = ConnectionManager()
init_db()  # Create tables

# Keep simple in-memory registry for dispatch logic
task_registry: Dict[str, TaskAssignment] = {}

# Consensus Pool: task_id -> List[TaskResult]
consensus_pool: Dict[str, List[TaskResult]] = {}

@app.get("/")
async def get_root():
    return {"status": "Queen Node Online", "workers": len(manager.active_connections)}

@app.get("/leaderboard")
def get_leaderboard():
    db = SessionLocal()
    workers = db.query(Worker).order_by(Worker.balance.desc()).all()
    db.close()
    return workers

@app.websocket("/ws/{worker_id}")
async def websocket_endpoint(websocket: WebSocket, worker_id: str):
    await manager.connect(websocket, worker_id)
    
    # Register in DB
    db = SessionLocal()
    register_worker_if_new(db, worker_id)
    db.close()

    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg_json = json.loads(data)
                
                if msg_json.get("type") == "HEARTBEAT":
                    await manager.send_personal_message(json.dumps({"type": "ACK", "status": "OK"}), worker_id)
                
                elif msg_json.get("type") == "TASK_RESULT":
                    result = TaskResult(**msg_json["payload"])
                    print(f"Task {result.task_id} completed by {worker_id}")
                    
                    # --- Consensus Logic ---
                    if result.task_id not in consensus_pool:
                        consensus_pool[result.task_id] = []
                    consensus_pool[result.task_id].append(result)
                    
                    pool = consensus_pool[result.task_id]
                    print(f"    -> Progress: {len(pool)}/3 nodes reported.")

                    if len(pool) >= 3:
                        print(f"[*] Verifying Consensus for {result.task_id}...")
                        
                        # Use Majority Voting
                        from collections import Counter
                        outputs = [r.result_data.get("output") for r in pool]
                        vote_counts = Counter(outputs)
                        
                        # Find winner (must be str/int/hashable)
                        winner_value, count = vote_counts.most_common(1)[0]
                        
                        db = SessionLocal()
                        
                        # Threshold: Need at least 2 out of 3 to agree
                        if count >= 2:
                            print(f"    [+] Majority Consensus: {winner_value} ({count}/3 votes)")
                            
                            for r in pool:
                                if r.result_data.get("output") == winner_value:
                                    # Honest Worker
                                    process_reward(db, r.worker_id, r.task_id, "SUCCESS")
                                else:
                                    # Malicious/Faulty Worker
                                    slash_worker(db, r.worker_id, r.task_id)
                        else:
                            print(f"    [-] Consensus FAILED: No majority found (Split vote).")
                            # No one gets paid?
                        
                        db.close()
                        # Cleanup pool
                        del consensus_pool[result.task_id]

            except Exception as e:
                print(f"Error parsing message: {e}")

    except WebSocketDisconnect:
        manager.disconnect(worker_id)

@app.post("/admin/inject_task")
async def inject_task(task: TaskAssignment):
    """
    Admin endpoint to manually trigger a task distribution.
    For MVP, we just broadcast it to the first available worker (or all).
    """
    task_registry[task.task_id] = task
    # Naive dispatch: Broadcast to all for now, or pick one
    payload = {
        "type": "TASK_ASSIGNMENT",
        "payload": task.dict()
    }
    await manager.broadcast(json.dumps(payload, default=str))
    return {"status": "Dispatched", "task_id": task.task_id}
