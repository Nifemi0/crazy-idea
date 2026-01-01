from typing import Dict, List
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # Maps worker_id -> WebSocket
        self.active_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, worker_id: str):
        await websocket.accept()
        self.active_connections[worker_id] = websocket
        print(f"Worker {worker_id} connected.")

    def disconnect(self, worker_id: str):
        if worker_id in self.active_connections:
            del self.active_connections[worker_id]
            print(f"Worker {worker_id} disconnected.")

    async def send_personal_message(self, message: str, worker_id: str):
        if worker_id in self.active_connections:
            await self.active_connections[worker_id].send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections.values():
            await connection.send_text(message)
