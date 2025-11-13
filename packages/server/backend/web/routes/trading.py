"""Trading API routes"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.api.upbit_client import get_upbit_client
from backend.trading.trader import TradingEngine
from backend.database.database import get_db_session
from backend.database.repository import TradeRepository
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class BuyOrderRequest(BaseModel):
    ticker: str
    amount: float
    strategy_name: Optional[str] = None


class SellOrderRequest(BaseModel):
    ticker: str
    volume: Optional[float] = None
    strategy_name: Optional[str] = None


@router.post("/buy")
async def execute_buy(
    request: BuyOrderRequest,
    db: Session = Depends(get_db_session)
):
    """Execute buy order"""
    try:
        client = get_upbit_client()
        trader = TradingEngine(db, client)

        trade = trader.execute_buy(
            ticker=request.ticker,
            amount=request.amount,
            strategy_name=request.strategy_name
        )

        if trade is None:
            raise HTTPException(status_code=400, detail="Failed to execute buy order")

        return {
            "success": True,
            "trade": {
                "id": trade.id,
                "ticker": trade.ticker,
                "side": trade.side.value,
                "price": trade.price,
                "volume": trade.volume,
                "total_amount": trade.total_amount,
                "fee": trade.fee,
                "status": trade.status.value
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing buy order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sell")
async def execute_sell(
    request: SellOrderRequest,
    db: Session = Depends(get_db_session)
):
    """Execute sell order"""
    try:
        client = get_upbit_client()
        trader = TradingEngine(db, client)

        trade = trader.execute_sell(
            ticker=request.ticker,
            volume=request.volume,
            strategy_name=request.strategy_name
        )

        if trade is None:
            raise HTTPException(status_code=400, detail="Failed to execute sell order")

        return {
            "success": True,
            "trade": {
                "id": trade.id,
                "ticker": trade.ticker,
                "side": trade.side.value,
                "price": trade.price,
                "volume": trade.volume,
                "total_amount": trade.total_amount,
                "fee": trade.fee,
                "profit_loss": trade.profit_loss,
                "profit_loss_percent": trade.profit_loss_percent,
                "status": trade.status.value
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing sell order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trades")
async def get_trades(
    ticker: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db_session)
):
    """Get trade history"""
    try:
        trades = TradeRepository.get_all(db, ticker=ticker, limit=limit, offset=offset)

        return {
            "trades": [
                {
                    "id": t.id,
                    "ticker": t.ticker,
                    "side": t.side.value,
                    "order_type": t.order_type.value,
                    "status": t.status.value,
                    "price": t.price,
                    "volume": t.volume,
                    "total_amount": t.total_amount,
                    "fee": t.fee,
                    "profit_loss": t.profit_loss,
                    "profit_loss_percent": t.profit_loss_percent,
                    "strategy_name": t.strategy_name,
                    "trading_mode": t.trading_mode.value,
                    "created_at": t.created_at.isoformat(),
                    "executed_at": t.executed_at.isoformat() if t.executed_at else None
                }
                for t in trades
            ]
        }
    except Exception as e:
        logger.error(f"Error getting trades: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trades/statistics")
async def get_trade_statistics(
    ticker: Optional[str] = None,
    db: Session = Depends(get_db_session)
):
    """Get trade statistics"""
    try:
        stats = TradeRepository.get_statistics(db, ticker=ticker)
        return stats
    except Exception as e:
        logger.error(f"Error getting trade statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/balance")
async def get_balance():
    """Get account balance"""
    try:
        client = get_upbit_client()

        if not client.is_authenticated():
            raise HTTPException(status_code=401, detail="Not authenticated")

        balances = client.get_balances()

        return {"balances": balances}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting balance: {e}")
        raise HTTPException(status_code=500, detail=str(e))
