from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import subprocess
import sys
import os
import signal
import psutil
import uvicorn
from typing import List

app = FastAPI()

# State
QUEEN_PORT = 8000
queen_process = None
worker_processes: List[subprocess.Popen] = []

def kill_proc_tree(pid, including_parent=True):
    try:
        parent = psutil.Process(pid)
        children = parent.children(recursive=True)
        for child in children:
            child.kill()
        if including_parent:
            parent.kill()
    except psutil.NoSuchProcess:
        pass

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    with open("templates/dashboard.html", "r") as f:
        return f.read()

@app.get("/api/status")
async def get_status():
    global queen_process
    
    # 1. Check if Process is Alive (Local view)
    queen_proc_status = "STOPPED"
    if queen_process and queen_process.poll() is None:
        queen_proc_status = "RUNNING"
    elif queen_process:
        queen_proc_status = "CRASHED"
        
    # 2. Check Queen API (Network view)
    # This gives us the Truth about connected workers
    import requests
    real_worker_count = 0
    api_reachable = False
    
    if queen_proc_status == "RUNNING":
        try:
            resp = requests.get(f"http://127.0.0.1:{QUEEN_PORT}/", timeout=0.5)
            if resp.status_code == 200:
                data = resp.json()
                real_worker_count = data.get("workers", 0)
                api_reachable = True
        except:
            pass

    return {
        "queen_status": "RUNNING" if api_reachable else queen_proc_status,
        "worker_count": real_worker_count, # The Truth from the Queen
        "local_process_count": len([p for p in worker_processes if p.poll() is None])
    }

@app.post("/api/queen/start")
async def start_queen():
    global queen_process
    if queen_process and queen_process.poll() is None:
        return {"message": "Queen already running"}
    
    # Kill anything blocking port 8000
    for proc in psutil.process_iter(['pid', 'name', 'connections']):
        try:
            for conn in proc.info['connections']:
                if conn.laddr.port == QUEEN_PORT:
                    proc.kill()
        except:
            pass
            
    # Start Queen
    env = os.environ.copy()
    queen_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "queen_server.main:app", "--host", "127.0.0.1", "--port", str(QUEEN_PORT)],
        cwd=os.getcwd(),
        env=env,
        # creationflags=subprocess.CREATE_NEW_CONSOLE # Uncomment to see in new window
    )
    return {"message": "Queen started"}

@app.post("/api/queen/stop")
async def stop_queen():
    global queen_process
    if queen_process:
        kill_proc_tree(queen_process.pid)
        queen_process = None
    return {"message": "Queen stopped"}

@app.post("/api/swarm/scale")
async def scale_swarm(payload: dict):
    target_count = int(payload.get("count", 0))
    
    # Clean up dead workers from list
    global worker_processes
    worker_processes = [p for p in worker_processes if p.poll() is None]
    
    current_count = len(worker_processes)
    
    if target_count > current_count:
        # Scale UP
        needed = target_count - current_count
        env = os.environ.copy()
        env["QUEEN_URL"] = f"ws://localhost:{QUEEN_PORT}/ws"
        
        for i in range(needed):
            p = subprocess.Popen(
                [sys.executable, "sub_agent/main.py"],
                cwd=os.getcwd(),
                env=env
                # creationflags=subprocess.CREATE_NO_WINDOW
            )
            worker_processes.append(p)
            
    elif target_count < current_count:
        # Scale DOWN
        to_kill = current_count - target_count
        for _ in range(to_kill):
            p = worker_processes.pop()
            kill_proc_tree(p.pid)
            
    return {"message": f"Scaled to {len(worker_processes)} workers"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9000)
