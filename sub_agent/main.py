import asyncio
import websockets
import json
import uuid
import base64
import os
QUEEN_URL = os.getenv("QUEEN_URL", "ws://localhost:8000/ws")
WORKER_ID = f"agent-{uuid.uuid4().hex[:6]}"

async def main():
    while True:
        try:
            # Generate a consistent ID based on mac address or just random for now
            # For this test, we want persistent ID to track reputation
            uri = f"{QUEEN_URL}/{WORKER_ID}"
            executor = WasmExecutor()
            
            print(f"[*] Sub-Agent {WORKER_ID} connecting to {uri}...")

            async with websockets.connect(uri) as websocket:
                print("[+] Connected!")
                
                # Send capabilities
                heartbeat = {
                    "type": "HEARTBEAT",
                    "worker_id": WORKER_ID,
                    "status": "IDLE",
                    "capabilities": ["WASM_V1", "PYTHON_3.9"],
                    "reputation_score": 10
                }
                await websocket.send(json.dumps(heartbeat))

                while True:
                    response = await websocket.recv()
                    msg = json.loads(response)

                    if msg.get("type") == "TASK_ASSIGNMENT":
                        task = msg["payload"]
                        print(f"\n[!] Received Task: {task['task_id']}")
                        
                        wasm_b64 = task.get("input_data", {}).get("wasm_bytes")
                        
                        if wasm_b64:
                            print("    [>] Executing WASM payload...")
                            try:
                                wasm_bytes = base64.b64decode(wasm_b64)
                                func_name = task.get("input_data", {}).get("function_name", "run")
                                params = task.get("input_data", {}).get("params", [])
                                
                                execution = executor.run(wasm_bytes, func_name, params)
                                
                                result_status = execution["status"]
                                result_val = execution.get("output")
                                error_msg = execution.get("error")

                            except Exception as e:
                                result_status = "FAILURE"
                                error_msg = str(e)
                                result_val = None
                        else:
                            result_status = "FAILURE"
                            error_msg = "No WASM bytes provided"
                            result_val = None

                        # Send Result
                        result_payload = {
                            "type": "TASK_RESULT",
                            "payload": {
                                "task_id": task["task_id"],
                                "worker_id": WORKER_ID,
                                "status": result_status,
                                "result_data": {"output": result_val, "error": error_msg},
                                "telemetry": {"duration_ms": execution.get("duration_ms", 0)}
                            }
                        }
                        await websocket.send(json.dumps(result_payload))
                        print(f"    [<] Result Sent: {result_status} ({result_val})")

        except (websockets.exceptions.ConnectionClosed, ConnectionRefusedError):
            print("[-] Connection lost/refused. Retrying in 5s...")
            await asyncio.sleep(5)
        except Exception as e:
            print(f"[-] Unexpected Error: {e}. Retrying in 5s...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
