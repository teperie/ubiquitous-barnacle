"""WebSocket handler for real-time updates"""
import asyncio
import json
from typing import List, Set
from fastapi import WebSocket, WebSocketDisconnect
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class WebSocketManager:
    """Manages WebSocket connections and broadcasts"""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """Accept and register new WebSocket connection"""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send message to specific client"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")

    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        disconnected = set()

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except WebSocketDisconnect:
                disconnected.add(connection)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.add(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            self.disconnect(connection)

    async def broadcast_notification(
        self,
        event_type: str,
        title: str,
        message: str,
        severity: str = "info",
        data: dict = None
    ):
        """Broadcast notification to all clients"""
        notification = {
            "type": "notification",
            "event_type": event_type,
            "title": title,
            "message": message,
            "severity": severity,
            "data": data or {},
            "timestamp": asyncio.get_event_loop().time()
        }

        await self.broadcast(notification)

    async def broadcast_price_update(self, ticker: str, price: float, change_percent: float = None):
        """Broadcast price update"""
        update = {
            "type": "price_update",
            "ticker": ticker,
            "price": price,
            "change_percent": change_percent,
            "timestamp": asyncio.get_event_loop().time()
        }

        await self.broadcast(update)

    async def broadcast_trade_update(self, trade_data: dict):
        """Broadcast trade execution update"""
        update = {
            "type": "trade_update",
            "data": trade_data,
            "timestamp": asyncio.get_event_loop().time()
        }

        await self.broadcast(update)

    async def broadcast_strategy_signal(self, strategy_name: str, signal: str, reason: str, ticker: str):
        """Broadcast strategy signal"""
        update = {
            "type": "strategy_signal",
            "strategy_name": strategy_name,
            "signal": signal,
            "reason": reason,
            "ticker": ticker,
            "timestamp": asyncio.get_event_loop().time()
        }

        await self.broadcast(update)


# Global WebSocket manager
ws_manager = WebSocketManager()


def get_websocket_manager() -> WebSocketManager:
    """Get WebSocket manager instance"""
    return ws_manager
