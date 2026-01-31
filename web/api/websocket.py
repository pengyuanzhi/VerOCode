"""
WebSocket Connection Manager

Manages WebSocket connections for real-time monitoring.
"""

from fastapi import WebSocket
from typing import List, Dict
import json
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages active WebSocket connections"""

    def __init__(self):
        # Store active connections
        self.active_connections: List[WebSocket] = []
        # Store subscriptions by project_id
        self.project_subscribers: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket):
        """Accept and register new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

        # Remove from project subscriptions
        for project_id, subscribers in self.project_subscribers.items():
            if websocket in subscribers:
                subscribers.remove(websocket)

        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to specific WebSocket"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.append(connection)

        # Remove disconnected clients
        for connection in disconnected:
            self.disconnect(connection)

        logger.info(f"Broadcast message to {len(self.active_connections)} clients")

    async def subscribe_to_project(self, project_id: int, websocket: WebSocket):
        """Subscribe to project-specific updates"""
        if project_id not in self.project_subscribers:
            self.project_subscribers[project_id] = []

        if websocket not in self.project_subscribers[project_id]:
            self.project_subscribers[project_id].append(websocket)

        await websocket.send_json({
            "type": "subscribed",
            "project_id": project_id,
            "message": f"Subscribed to project {project_id}"
        })

        logger.info(f"Client subscribed to project {project_id}")

    async def broadcast_to_project(self, project_id: int, message: dict):
        """Broadcast message to subscribers of specific project"""
        if project_id not in self.project_subscribers:
            return

        disconnected = []
        for subscriber in self.project_subscribers[project_id]:
            try:
                await subscriber.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to project subscriber: {e}")
                disconnected.append(subscriber)

        # Remove disconnected clients
        for subscriber in disconnected:
            self.project_subscribers[project_id].remove(subscriber)
            self.disconnect(subscriber)

    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)

    def get_project_subscriber_count(self, project_id: int) -> int:
        """Get number of subscribers for project"""
        if project_id not in self.project_subscribers:
            return 0
        return len(self.project_subscribers[project_id])


# Global connection manager instance
manager = ConnectionManager()
