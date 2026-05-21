import asyncio
import json
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    """Manages WebSocket connections for real-time dashboard updates."""

    def __init__(self):
        self.connections: dict[str, list] = {}

    async def connect(self, review_id: str, websocket):
        """Register a WebSocket connection for review updates."""
        if review_id not in self.connections:
            self.connections[review_id] = []
        self.connections[review_id].append(websocket)
        logger.info(f"WebSocket connected for review {review_id}")

    async def disconnect(self, review_id: str, websocket):
        """Remove a WebSocket connection."""
        if review_id in self.connections:
            self.connections[review_id].remove(websocket)
            if not self.connections[review_id]:
                del self.connections[review_id]

    async def broadcast(self, review_id: str, event: dict):
        """Send an event to all connected clients for a review."""
        if review_id not in self.connections:
            return

        message = json.dumps(event)
        dead = []
        for ws in self.connections[review_id]:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)

        for ws in dead:
            await self.disconnect(review_id, ws)

    async def send_review_progress(self, review_id: str, phase: str, agent: str, status: str):
        """Send a progress update."""
        await self.broadcast(review_id, {
            "type": "review_progress",
            "review_id": review_id,
            "phase": phase,
            "agent": agent,
            "status": status,
        })

    async def send_review_complete(self, review_id: str, summary: dict):
        """Send review completion notification."""
        await self.broadcast(review_id, {
            "type": "review_complete",
            "review_id": review_id,
            "summary": summary,
        })
