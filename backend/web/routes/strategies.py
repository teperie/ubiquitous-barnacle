"""Strategy management API routes"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from backend.strategies.strategy_manager import get_strategy_manager
from backend.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


class CreateStrategyRequest(BaseModel):
    strategy_key: str
    ticker: str
    params: Optional[Dict[str, Any]] = None
    instance_name: Optional[str] = None


@router.get("/available")
async def get_available_strategies():
    """Get list of available strategy types"""
    try:
        manager = get_strategy_manager()
        strategies = manager.get_available_strategies()

        return {"strategies": strategies}
    except Exception as e:
        logger.error(f"Error getting available strategies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def get_all_strategies():
    """Get all loaded strategy instances"""
    try:
        manager = get_strategy_manager()
        info = manager.get_strategy_info()

        return {"strategies": info}
    except Exception as e:
        logger.error(f"Error getting strategies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/create")
async def create_strategy(request: CreateStrategyRequest):
    """Create a new strategy instance"""
    try:
        manager = get_strategy_manager()

        strategy = manager.create_strategy(
            strategy_key=request.strategy_key,
            ticker=request.ticker,
            params=request.params,
            instance_name=request.instance_name
        )

        if strategy is None:
            raise HTTPException(status_code=400, detail="Failed to create strategy")

        return {
            "success": True,
            "strategy": strategy.get_info()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating strategy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{strategy_name}")
async def remove_strategy(strategy_name: str):
    """Remove a strategy instance"""
    try:
        manager = get_strategy_manager()
        success = manager.remove_strategy(strategy_name)

        if not success:
            raise HTTPException(status_code=404, detail=f"Strategy {strategy_name} not found")

        return {"success": True, "message": f"Strategy {strategy_name} removed"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing strategy: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{strategy_name}/signal")
async def check_strategy_signal(strategy_name: str):
    """Check signal for a specific strategy"""
    try:
        manager = get_strategy_manager()
        strategy = manager.get_strategy(strategy_name)

        if strategy is None:
            raise HTTPException(status_code=404, detail=f"Strategy {strategy_name} not found")

        signal, reason, indicators = strategy.check_signal()

        return {
            "strategy": strategy_name,
            "ticker": strategy.ticker,
            "signal": signal,
            "reason": reason,
            "indicators": indicators,
            "timestamp": strategy.last_check_time.isoformat() if strategy.last_check_time else None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking strategy signal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/signals/all")
async def check_all_signals():
    """Check signals for all loaded strategies"""
    try:
        manager = get_strategy_manager()
        results = manager.check_all_signals()

        return {"signals": results}
    except Exception as e:
        logger.error(f"Error checking all signals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/load-from-config")
async def load_strategies_from_config():
    """Load strategies from config file"""
    try:
        manager = get_strategy_manager()
        manager.load_strategies_from_config()

        info = manager.get_strategy_info()

        return {
            "success": True,
            "message": f"Loaded {len(info)} strategies",
            "strategies": info
        }
    except Exception as e:
        logger.error(f"Error loading strategies from config: {e}")
        raise HTTPException(status_code=500, detail=str(e))
