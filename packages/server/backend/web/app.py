"""FastAPI application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.utils.logger import get_logger
from backend.utils.config import get_settings
from backend.database.database import get_database
from src.config.di_container import setup_di_container

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure FastAPI application"""

    app = FastAPI(
        title="Upbit Trading Bot",
        description="Automated cryptocurrency trading bot for Upbit",
        version="1.0.0"
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # In production, specify allowed origins
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Initialize database
    db = get_database()
    logger.info("Database initialized")

    # Initialize DI Container
    try:
        setup_di_container(
            db_session=db,
            trade_repository=None,  # Will be implemented in infrastructure layer
            position_repository=None,  # Will be implemented in infrastructure layer
            market_provider=None,  # Will be implemented in infrastructure layer
            notification_service=None  # Will be implemented in infrastructure layer
        )
        logger.info("DI Container initialized")
    except Exception as e:
        logger.warning(f"DI Container initialization warning: {e}")

    # Import and include routers
    from backend.web.routes import market, trading, strategies, portfolio, backtest, notifications, websocket_trading
    from src.interfaces.http.controllers import auto_trading_controller

    app.include_router(market.router, prefix="/api/market", tags=["market"])
    app.include_router(trading.router, prefix="/api/trading", tags=["trading"])
    app.include_router(strategies.router, prefix="/api/strategies", tags=["strategies"])
    app.include_router(portfolio.router, prefix="/api/portfolio", tags=["portfolio"])
    app.include_router(backtest.router, prefix="/api/backtest", tags=["backtest"])
    app.include_router(notifications.router, prefix="/api/notifications", tags=["notifications"])
    app.include_router(auto_trading_controller.router, prefix="/api/auto-trading", tags=["auto-trading"])
    app.include_router(websocket_trading.router)

    @app.get("/")
    async def root():
        """Root endpoint"""
        return {
            "name": "Upbit Trading Bot API",
            "version": "1.0.0",
            "status": "running"
        }

    @app.get("/health")
    async def health_check():
        """Health check endpoint"""
        return {"status": "healthy"}

    logger.info("FastAPI application created")

    return app
