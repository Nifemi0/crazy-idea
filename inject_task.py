import requests
import base64
import json
import uuid

# Configuration
QUEEN_API = "http://localhost:8000/admin/inject_task"
WASM_FILE = "sub_agent/sandbox_test.wat"

def inject():
    print(f"[*] Reading WASM file: {WASM_FILE}")
    with open(WASM_FILE, "rb") as f:
        wasm_bytes = f.read()
    
    # Base64 encode for transport
    wasm_b64 = base64.b64encode(wasm_bytes).decode("utf-8")

    task_payload = {
        "task_id": f"task-{uuid.uuid4().hex[:6]}",
        "task_type": "WASM_EXECUTE",
        "input_data": {
            "wasm_bytes": wasm_b64,
            "function_name": "add",
            "params": [10, 32]  # Should return 42
        },
        "constraints": {
            "max_memory_mb": 128
        }
    }

    print("[*] Sending Task to Queen...")
    try:
        response = requests.post(QUEEN_API, json=task_payload)
        if response.status_code == 200:
            print(f"[+] Task Injected Successfully! ID: {task_payload['task_id']}")
            print(f"    Check worker terminal for execution result.")
        else:
            print(f"[-] Failed to inject task: {response.text}")
    except Exception as e:
        print(f"[-] Error: {e}")

if __name__ == "__main__":
    inject()
