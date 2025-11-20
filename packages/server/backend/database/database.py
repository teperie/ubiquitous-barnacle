"""Database connection and session management"""
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from backend.database.models import Base
from backend.utils.config import get_config
from backend.utils.logger import get_logger

logger = get_logger(__name__)

# Database URL for initialization scripts
DATABASE_URL = "sqlite:///./trading_bot.db"


class Database:
    """Database connection manager"""

    def __init__(self, database_url: str = None):
        """Initialize database connection"""
        db_config = get_config("database", {})
        self.database_url = database_url or db_config.get("url", "sqlite:///./data/trading.db")

        # Create data directory if it doesn't exist
        if self.database_url.startswith("sqlite"):
            db_path = self.database_url.replace("sqlite:///", "")
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

        # Create engine
        if self.database_url.startswith("sqlite"):
            # SQLite specific settings
            self.engine = create_engine(
                self.database_url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=False
            )
        else:
            self.engine = create_engine(
                self.database_url,
                pool_pre_ping=True,
                echo=False
            )

        # Create session factory
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )

        logger.info(f"Database initialized: {self.database_url}")

    def create_tables(self):
        """Create all tables"""
        Base.metadata.create_all(bind=self.engine)
        logger.info("Database tables created")

    def drop_tables(self):
        """Drop all tables"""
        Base.metadata.drop_all(bind=self.engine)
        logger.warning("Database tables dropped")

    def get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()


# Global database instance
_db_instance: Database = None


def get_database() -> Database:
    """Get or create global database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
        _db_instance.create_tables()
    return _db_instance


def get_db_session() -> Session:
    """
    Get database session (for FastAPI dependency injection)

    Usage in FastAPI:
        @app.get("/items")
        def read_items(db: Session = Depends(get_db_session)):
            ...
    """
    db = get_database()
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()


def get_db() -> Session:
    """
    Get database session (alias for compatibility)

    Usage:
        db = next(get_db())
        ...
    """
    db = get_database()
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()


# ============================================================================
# Export for direct usage
# ============================================================================

def _get_default_db() -> Database:
    """Get the default database instance"""
    return get_database()


# Create default database instance
_default_db = _get_default_db()

# Export engine and SessionLocal for direct usage
engine = _default_db.engine
SessionLocal = _default_db.SessionLocal
Base = Base
