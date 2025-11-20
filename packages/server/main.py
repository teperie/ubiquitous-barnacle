"""Main application entry point"""
import uvicorn
from backend.web.app import create_app
from backend.utils.config import get_config
from backend.utils.logger import get_logger

logger = get_logger(__name__)


def main():
    """Run the application"""
    # Load configuration from config.yaml
    server_config = get_config("server", {})
    trading_config = get_config("trading", {})

    # Create FastAPI app
    app = create_app()

    # Add WebSocket route
    from backend.web.routes import websocket as ws_route
    app.include_router(ws_route.router, tags=["websocket"])

    logger.info("Starting Upbit Trading Bot...")
    logger.info(f"Trading Mode: {trading_config.get('mode', 'real')}")
    host = server_config.get("host", "0.0.0.0")
    port = server_config.get("port", 8000)
    logger.info(f"Server will run on {host}:{port}")

    # Run server
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )


if __name__ == "__main__":
    main()
