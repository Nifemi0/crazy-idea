# The Antigravity Network 🚀

**A Distributed, Browser-Based AI Training Grid.**

The Antigravity Network allows you to coordinate a swarm of "Sub-Agents" (running in CLI or Chrome Extensions) to perform distributed computation and Federated Learning.

## 🌟 Features

*   **Queen Node**: Centralized command server (FastAPI + WebSockets) handling consensus and rewards.
*   **Browser Worker**: A Chrome Extension (Manifest V3) that turns any browser into a compute node using native WebAssembly.
*   **CLI Worker**: A headless Python worker for server-grade deployment.
*   **Federated Learning**: Built-in flow to train AI models (Linear Regression demo included) by aggregating gradients from the swarm.
*   **Consensus Engine**: Verifies results using Majority Voting (K=3) to slash malicious nodes.
*   **Control Plane**: A Web Dashboard (`localhost:9000`) to manage the entire fleet.

## 📂 Project Structure

*   `queen_server/`: The Brain. Manages connections, tasks, and the ledger (SQLite).
*   `sub_agent/`: The CLI Worker. Runs WASM tasks in a secure sandbox.
*   `browser_worker/`: The Chrome Extension. Runs WASM tasks in the background.
*   `train_controller.py`: The script that orchestrates the Distributed Training loop.
*   `manage_server.py`: The Process Orchestrator & Dashboard backend.
*   `launch_system.bat`: One-click startup script.

## ⚡ Quick Start

### 1. Start the Network
Run the Orchestrator via Python:
```bash
python manage_server.py
```
Then visit **http://localhost:9000** to see the Dashboard.

### 2. Connect Workers
*   **CLI**: Use the dashboard to scale the swarm up/down.
*   **Browser**: Load the `browser_worker/` folder as an Unpacked Extension in Chrome.

### 3. Run a Job
Train the AI model:
```bash
python train_controller.py
```

## 📜 Documentation
See [walkthrough.md](walkthrough.md) for a deep dive into the architecture and verification steps.
