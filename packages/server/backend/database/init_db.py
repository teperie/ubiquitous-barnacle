"""
Database initialization and migration script
"""

import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.database.database import DATABASE_URL, Base
from backend.database.models import (
    Trade,
    StrategyLog,
    PortfolioSnapshot,
    UltraFastPosition,
    BacktestResult
)


def init_database():
    """Initialize database - create all tables if they don't exist"""
    print("=" * 60)
    print("Initializing database...")
    print("=" * 60)

    # Create engine
    engine = create_engine(DATABASE_URL, echo=True)

    print(f"\nDatabase URL: {DATABASE_URL}")
    print(f"Importing models: Trade, StrategyLog, PortfolioSnapshot, UltraFastPosition, BacktestResult")

    # Create all tables
    Base.metadata.create_all(bind=engine)

    print("\n" + "=" * 60)
    print("Database initialization complete!")
    print("=" * 60)
    print("\nTables created:")
    print("  - trades")
    print("  - strategy_logs")
    print("  - portfolio_snapshots")
    print("  - ultra_fast_positions (NEW)")
    print("  - backtest_results")
    print("\n✅ Ready to use!")


if __name__ == "__main__":
    try:
        init_database()
    except Exception as e:
        print(f"Error initializing database: {e}")
        sys.exit(1)
