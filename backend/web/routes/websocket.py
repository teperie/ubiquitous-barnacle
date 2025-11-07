"""WebSocket endpoint"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from backend.web.websocket_handler import get_websocket_manager
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    manager = get_websocket_manager()
    await manager.connect(websocket)

    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()

            # Handle ping/pong
            if data == "ping":
                await manager.send_personal_message({"type": "pong"}, websocket)
            else:
                # Echo back for testing
                await manager.send_personal_message({
                    "type": "echo",
                    "data": data
                }, websocket)

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("Client disconnected normally")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
