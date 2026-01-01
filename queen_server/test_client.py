import asyncio
import websockets
import json
import uuid
import time

async def worker_client(worker_id):
    uri = f"ws://localhost:8000/ws/{worker_id}"
    async with websockets.connect(uri) as websocket:
        print(f"Worker {worker_id} connected to Queen.")

        # Send initial Heartbeat
        heartbeat = {
            "type": "HEARTBEAT",
            "worker_id": worker_id,
            "status": "IDLE",
            "capabilities": ["WASM", "TEST"],
            "reputation_score": 10
        }
        await websocket.send(json.dumps(heartbeat))

        try:
            while True:
                response = await websocket.recv()
                print(f"Received: {response}")
                data = json.loads(response)

                if data.get("type") == "TASK_ASSIGNMENT":
                    task = data["payload"]
                    print(f"Processing Task: {task['task_id']}")
                    
                    # Simulate work
                    await asyncio.sleep(1) 
                    
                    result = {
                        "type": "TASK_RESULT",
                        "payload": {
                            "task_id": task["task_id"],
                            "worker_id": worker_id,
                            "status": "SUCCESS",
                            "result_data": {"processed": True, "output": "42"},
                            "telemetry": {"execution_time_ms": 1000}
                        }
                    }
                    await websocket.send(json.dumps(result))
                    print(f"Sent Result for {task['task_id']}")

        except websockets.exceptions.ConnectionClosed:
            print("Connection closed by server.")

if __name__ == "__main__":
    asyncio.run(worker_client(worker_id=f"worker-{uuid.uuid4().hex[:4]}"))
