"""Portfolio API routes"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from backend.api.upbit_client import get_upbit_client
from backend.trading.portfolio import Portfolio
from backend.database.database import get_db_session
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/current")
async def get_current_portfolio(db: Session = Depends(get_db_session)):
    """Get current portfolio state"""
    try:
        client = get_upbit_client()
        portfolio = Portfolio(db, client)

        result = portfolio.get_current_portfolio()

        return result
    except Exception as e:
        logger.error(f"Error getting current portfolio: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/snapshot")
async def take_portfolio_snapshot(db: Session = Depends(get_db_session)):
    """Take a snapshot of current portfolio"""
    try:
        client = get_upbit_client()
        portfolio = Portfolio(db, client)

        success = portfolio.take_snapshot()

        if not success:
            raise HTTPException(status_code=500, detail="Failed to take snapshot")

        return {"success": True, "message": "Portfolio snapshot saved"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error taking portfolio snapshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/performance")
async def get_performance_summary(
    days: int = 30,
    db: Session = Depends(get_db_session)
):
    """Get portfolio performance summary"""
    try:
        client = get_upbit_client()
        portfolio = Portfolio(db, client)

        result = portfolio.get_performance_summary(days=days)

        return result
    except Exception as e:
        logger.error(f"Error getting performance summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/holdings/{ticker}")
async def get_holdings_by_ticker(
    ticker: str,
    db: Session = Depends(get_db_session)
):
    """Get holdings information for a specific ticker"""
    try:
        client = get_upbit_client()
        portfolio = Portfolio(db, client)

        holding = portfolio.get_holdings_by_ticker(ticker)

        if holding is None:
            return {"ticker": ticker, "holding": None, "message": "No holdings found"}

        return {"ticker": ticker, "holding": holding}
    except Exception as e:
        logger.error(f"Error getting holdings: {e}")
        raise HTTPException(status_code=500, detail=str(e))
