import requests
import base64
import time
import random

QUEEN_URL = "http://localhost:8000/admin/inject_task"
WASM_FILE = "sub_agent/training.wasm"

# Hyperparameters
LEARNING_RATE = 0.05
EPOCHS = 20
TARGET_W = 2.0
TARGET_B = 1.0

def load_wasm_b64():
    with open(WASM_FILE, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def get_batch():
    x = random.uniform(0, 5)
    noise = random.gauss(0, 0.1)
    y = TARGET_W * x + TARGET_B + noise
    return x, y

def run_training():
    print("[*] Loading AI Kernel...")
    wasm_b64 = load_wasm_b64()
    
    # Init Weights
    w = 0.0
    b = 0.0
    
    print(f"[*] Starting Distributed Training (Target: W={TARGET_W}, B={TARGET_B})")
    print("-" * 60)
    print(f"{'EPOCH':<6} | {'LOSS':<8} | {'WEIGHT Update':<30} | {'BIAS Update'}")
    print("-" * 60)
    
    for epoch in range(1, EPOCHS + 1):
        x, y = get_batch()
        
        # 1. Compute Gradients (Consensus verified)
        
        # dW
        task_dw = {
            "task_type": "TRAINING",
            "input_data": {
                "wasm_bytes": wasm_b64,
                "function_name": "compute_dw",
                "params": [x, y, w, b]
            }
        }
        
        try:
            # We assume Queen handles the task and waits for consensus
            resp = requests.post(QUEEN_URL, json=task_dw, timeout=30)
            res_json = resp.json()
            
            if res_json.get("status") == "CONSENSUS_REACHED":
                dw = float(res_json["consensus_result"]["output"])
            else:
                print(f"[!] Consensus Failed on dW: {res_json.get('status')}")
                continue
                
            # dB
            task_db = {
                "task_type": "TRAINING",
                "input_data": {
                    "wasm_bytes": wasm_b64,
                    "function_name": "compute_db",
                    "params": [x, y, w, b]
                }
            }
            resp = requests.post(QUEEN_URL, json=task_db, timeout=30)
            res_json = resp.json()
            
            if res_json.get("status") == "CONSENSUS_REACHED":
                db = float(res_json["consensus_result"]["output"])
            else:
                print(f"[!] Consensus Failed on dB: {res_json.get('status')}")
                continue

            # Update
            w_new = w - LEARNING_RATE * dw
            b_new = b - LEARNING_RATE * db
            
            # Loss for display
            pred = x * w + b
            loss = (pred - y) ** 2
            
            print(f"{epoch:02d}     | {loss:.4f}   | {w:.4f} -> {w_new:.4f}                   | {b:.4f} -> {b_new:.4f}")
            
            w = w_new
            b = b_new
            
        except Exception as e:
            print(f"[-] Error: {e}")
            time.sleep(1)

    print("-" * 60)
    print(f"[+] Training Complete!")
    print(f"    Final Model: y = {w:.2f}x + {b:.2f}")
    print(f"    Target:      y = {TARGET_W:.2f}x + {TARGET_B:.2f}")

if __name__ == "__main__":
    run_training()
