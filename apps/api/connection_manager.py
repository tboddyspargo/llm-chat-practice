"""
WebSocket connection manager for real-time chat.
"""

import json
from typing import Any, Dict, List

from fastapi import WebSocket


class ConnectionManager:
    """Manages WebSocket connections for real-time chat."""

    def __init__(self):
        # conversation_id -> list of websockets
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, conversation_id: str):
        """Accept a new WebSocket connection."""
        await websocket.accept()

        if conversation_id not in self.active_connections:
            self.active_connections[conversation_id] = []

        self.active_connections[conversation_id].append(websocket)

        # Send connection confirmation
        await websocket.send_text(
            json.dumps(
                {"type": "connection_established", "conversation_id": conversation_id}
            )
        )

    def disconnect(self, websocket: WebSocket, conversation_id: str):
        """Remove a WebSocket connection."""
        if conversation_id in self.active_connections:
            if websocket in self.active_connections[conversation_id]:
                self.active_connections[conversation_id].remove(websocket)

            # Clean up empty conversation lists
            if not self.active_connections[conversation_id]:
                del self.active_connections[conversation_id]

    async def send_message(self, message: Dict[str, Any], conversation_id: str):
        """Send a message to all connections in a conversation."""
        if conversation_id in self.active_connections:
            # Create a copy of the list to avoid modification during iteration
            connections = self.active_connections[conversation_id].copy()

            for connection in connections:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception:
                    # Remove broken connections
                    self.disconnect(connection, conversation_id)

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast a message to all active connections."""
        for conversation_id in list(self.active_connections.keys()):
            await self.send_message(message, conversation_id)

    def get_connection_count(self, conversation_id: str) -> int:
        """Get the number of active connections for a conversation."""
        return len(self.active_connections.get(conversation_id, []))

    def get_total_connections(self) -> int:
        """Get the total number of active connections."""
        return sum(len(connections) for connections in self.active_connections.values())
