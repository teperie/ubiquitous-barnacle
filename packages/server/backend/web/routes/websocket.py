"""WebSocket endpoint"""
import asyncio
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

    async def send_heartbeat():
        """Send periodic heartbeat to keep connection alive"""
        try:
            while True:
                await asyncio.sleep(30)  # Send heartbeat every 30 seconds
                await manager.send_personal_message({
                    "type": "heartbeat",
                    "message": "Connection alive"
                }, websocket)
        except Exception as e:
            logger.debug(f"Heartbeat task ended: {e}")

    # Start heartbeat task
    heartbeat_task = asyncio.create_task(send_heartbeat())

    try:
        while True:
            # Wait for incoming messages with timeout
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=60.0  # 60 second timeout
                )

                # Handle ping/pong
                if data == "ping":
                    await manager.send_personal_message({"type": "pong"}, websocket)
                else:
                    # Echo back for testing
                    await manager.send_personal_message({
                        "type": "echo",
                        "data": data
                    }, websocket)

            except asyncio.TimeoutError:
                # Timeout is normal - connection is still alive thanks to heartbeat
                continue

    except WebSocketDisconnect:
        heartbeat_task.cancel()
        manager.disconnect(websocket)
        logger.info("Client disconnected normally")
    except Exception as e:
        heartbeat_task.cancel()
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
    finally:
        # Ensure heartbeat task is cancelled
        if not heartbeat_task.done():
            heartbeat_task.cancel()
