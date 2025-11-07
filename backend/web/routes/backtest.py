"""Backtesting API routes"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.strategies.strategy_manager import get_strategy_manager
from backend.trading.backtester import Backtester
from backend.database.database import get_db_session
from backend.database.repository import BacktestResultRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class BacktestRequest(BaseModel):
    strategy_name: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    interval: str = "day"


@router.post("/run")
async def run_backtest(
    request: BacktestRequest,
    db: Session = Depends(get_db_session)
):
    """Run backtest for a strategy"""
    try:
        # Get strategy
        manager = get_strategy_manager()
        strategy = manager.get_strategy(request.strategy_name)

        if strategy is None:
            raise HTTPException(status_code=404, detail=f"Strategy {request.strategy_name} not found")

        # Parse dates
        start_date = datetime.fromisoformat(request.start_date) if request.start_date else None
        end_date = datetime.fromisoformat(request.end_date) if request.end_date else None

        # Run backtest
        backtester = Backtester(db)
        results = backtester.run_backtest(
            strategy=strategy,
            start_date=start_date,
            end_date=end_date,
            interval=request.interval
        )

        if results is None:
            raise HTTPException(status_code=500, detail="Backtest failed")

        # Don't return full trade history and equity curve in response (too large)
        # They are saved in database
        response = {k: v for k, v in results.items() if k not in ['trade_history', 'equity_curve']}
        response['start_date'] = results['start_date'].isoformat()
        response['end_date'] = results['end_date'].isoformat()

        return {
            "success": True,
            "results": response
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running backtest: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results")
async def get_backtest_results(
    strategy_name: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db_session)
):
    """Get backtest results"""
    try:
        results = BacktestResultRepository.get_all(
            db,
            strategy_name=strategy_name,
            limit=limit
        )

        return {
            "results": [
                {
                    "id": r.id,
                    "strategy_name": r.strategy_name,
                    "ticker": r.ticker,
                    "start_date": r.start_date.isoformat(),
                    "end_date": r.end_date.isoformat(),
                    "initial_balance": r.initial_balance,
                    "final_balance": r.final_balance,
                    "total_return": r.total_return,
                    "total_return_percent": r.total_return_percent,
                    "total_trades": r.total_trades,
                    "winning_trades": r.winning_trades,
                    "losing_trades": r.losing_trades,
                    "win_rate": r.win_rate,
                    "max_drawdown": r.max_drawdown,
                    "sharpe_ratio": r.sharpe_ratio,
                    "created_at": r.created_at.isoformat()
                }
                for r in results
            ]
        }
    except Exception as e:
        logger.error(f"Error getting backtest results: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/{result_id}")
async def get_backtest_result(
    result_id: int,
    db: Session = Depends(get_db_session)
):
    """Get detailed backtest result"""
    try:
        result = BacktestResultRepository.get_by_id(db, result_id)

        if result is None:
            raise HTTPException(status_code=404, detail=f"Backtest result {result_id} not found")

        import json

        return {
            "id": result.id,
            "strategy_name": result.strategy_name,
            "ticker": result.ticker,
            "start_date": result.start_date.isoformat(),
            "end_date": result.end_date.isoformat(),
            "initial_balance": result.initial_balance,
            "final_balance": result.final_balance,
            "total_return": result.total_return,
            "total_return_percent": result.total_return_percent,
            "total_trades": result.total_trades,
            "winning_trades": result.winning_trades,
            "losing_trades": result.losing_trades,
            "win_rate": result.win_rate,
            "max_drawdown": result.max_drawdown,
            "sharpe_ratio": result.sharpe_ratio,
            "parameters": json.loads(result.parameters) if result.parameters else {},
            "trade_history": json.loads(result.trade_history) if result.trade_history else [],
            "equity_curve": json.loads(result.equity_curve) if result.equity_curve else [],
            "created_at": result.created_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting backtest result: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/best")
async def get_best_backtest_results(
    strategy_name: Optional[str] = None,
    limit: int = 10,
    db: Session = Depends(get_db_session)
):
    """Get best performing backtest results"""
    try:
        results = BacktestResultRepository.get_best_results(
            db,
            strategy_name=strategy_name,
            limit=limit
        )

        return {
            "results": [
                {
                    "id": r.id,
                    "strategy_name": r.strategy_name,
                    "ticker": r.ticker,
                    "total_return_percent": r.total_return_percent,
                    "win_rate": r.win_rate,
                    "max_drawdown": r.max_drawdown,
                    "sharpe_ratio": r.sharpe_ratio,
                    "total_trades": r.total_trades,
                    "created_at": r.created_at.isoformat()
                }
                for r in results
            ]
        }
    except Exception as e:
        logger.error(f"Error getting best backtest results: {e}")
        raise HTTPException(status_code=500, detail=str(e))
