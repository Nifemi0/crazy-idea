import subprocess
import time
import sys
import os
import signal
import socket
import psutil

# Configuration
QUEEN_PORT = 8000
WORKER_COUNT = 3

processes = []

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def kill_process_on_port(port):
    print(f"[*] Checking for processes on port {port}...")
    for proc in psutil.process_iter(['pid', 'name', 'connections']):
        try:
            for conn in proc.info['connections']:
                if conn.laddr.port == port:
                    print(f"    [!] Killing stale process {proc.info['name']} (PID: {proc.info['pid']})")
                    proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass

def start_queen():
    print(f"[*] Starting Queen Server on port {QUEEN_PORT}...")
    # we use sys.executable to ensure we use the same python
    p = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "queen_server.main:app", "--host", "127.0.0.1", "--port", str(QUEEN_PORT)],
        cwd=os.getcwd()
    )
    processes.append(p)
    return p

def start_worker(idx):
    print(f"[*] Starting Worker {idx+1}...")
    # We need to make sure the worker connects to the right port.
    # The current code hardcodes 8001 or 8000. 
    # We should update the code OR use env vars. 
    # For now, let's assume we reverted to 8000 (canonical).
    env = os.environ.copy()
    env["QUEEN_URL"] = f"ws://localhost:{QUEEN_PORT}/ws"
    
    p = subprocess.Popen(
        [sys.executable, "sub_agent/main.py"],
        cwd=os.getcwd(),
        env=env
    )
    processes.append(p)

def cleanup(signum, frame):
    print("\n\n[*] Shutting down Network...")
    for p in processes:
        p.terminate()
    print("[+] All processes terminated.")
    sys.exit(0)

def main():
    # 1. Register Signal Handlers
    signal.signal(signal.SIGINT, cleanup)
    signal.signal(signal.SIGTERM, cleanup)

    # 2. Pre-flight Check
    kill_process_on_port(QUEEN_PORT)
    time.sleep(1) # Wait for OS to release port

    # 3. Start Queen
    start_queen()
    
    # Wait for Queen to be ready
    print("[*] Waiting for Queen to initialize...")
    retries = 0
    while not is_port_in_use(QUEEN_PORT):
        time.sleep(1)
        retries += 1
        if retries > 10:
            print("[-] Queen failed to start.")
            cleanup(None, None)
    print("[+] Queen is UP.")

    # 4. Start Workers
    for i in range(WORKER_COUNT):
        start_worker(i)
        time.sleep(0.5)

    print("\n" + "="*40)
    print(f" SYSTEM RUNNING. Press Ctrl+C to Stop.")
    print("="*40 + "\n")

    # 5. Keep Alive
    try:
        while True:
            time.sleep(1)
            # Check if Queen died
            if processes[0].poll() is not None:
                print("[-] Queen process died! Shutting down.")
                cleanup(None, None)
                
    except KeyboardInterrupt:
        cleanup(None, None)

if __name__ == "__main__":
    # Ensure psutil is installed
    try:
        import psutil
    except ImportError:
        print("[!] Installing 'psutil' for process management...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil"])
        import psutil
        
    main()
