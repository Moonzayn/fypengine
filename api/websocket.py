"""
WebSocket Support
Real-time updates for dashboard
"""

from typing import List
import json
import asyncio

from fastapi import WebSocket, WebSocketDisconnect
from utils.logger import get_logger

logger = get_logger(__name__)


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        """Accept new connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove connection"""
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send message to specific client"""
        await websocket.send_text(message)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all clients"""
        message_text = json.dumps(message)
        
        for connection in self.active_connections:
            try:
                await connection.send_text(message_text)
            except:
                # Connection might be closed
                pass


manager = ConnectionManager()


async def notify_clients(event_type: str, data: dict):
    """Notify all connected clients of an event"""
    message = {
        "type": event_type,
        "data": data,
        "timestamp": asyncio.get_event_loop().time()
    }
    await manager.broadcast(message)


# Add WebSocket endpoint to server.py
from api.server import app

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    await manager.connect(websocket)
    
    try:
        while True:
            # Wait for messages from client
            data = await websocket.receive_text()
            
            # Echo back for now
            await manager.send_personal_message(
                f"Echo: {data}",
                websocket
            )
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)