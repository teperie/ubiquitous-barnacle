"""Main application entry point"""
import uvicorn
from backend.web.app import create_app
from backend.utils.config import get_settings
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """Run the application"""
    settings = get_settings()

    # Create FastAPI app
    app = create_app()

    # Add WebSocket route
    from backend.web.routes import websocket as ws_route
    app.include_router(ws_route.router, tags=["websocket"])

    logger.info("Starting Upbit Trading Bot...")
    logger.info(f"Trading Mode: {settings.trading_mode}")
    logger.info(f"Server will run on {settings.host}:{settings.port}")

    # Run server
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
