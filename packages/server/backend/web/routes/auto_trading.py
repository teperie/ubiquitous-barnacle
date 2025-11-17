"""
Auto Trading Routes - FastAPI Endpoints for Automated Trading Control
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# ==================== Request/Response Models ====================


class StartSessionRequest(BaseModel):
    """Start automated trading session"""
    enabled_coins: Optional[List[str]] = None  # None = all coins
    position_size_pct: float = 0.35  # 30-40%
    max_positions: int = 5
    max_daily_trades: int = 100
    trading_window_start: int = 9  # 09:00
    trading_window_end: int = 17  # 17:00


class SessionResponse(BaseModel):
    """Trading session info"""
    session_id: str
    status: str
    started_at: Optional[str]
    is_running: bool


class PositionResponse(BaseModel):
    """Active position info"""
    position_id: str
    ticker: str
    pattern_type: str
    entry_price: float
    entry_amount_krw: float
    current_price: float
    profit_pct: float
    profit_krw: float
    hold_seconds: float
    stop_loss: float
    take_profit: float
    status: str


class TradeHistoryResponse(BaseModel):
    """Completed trade info"""
    position_id: str
    ticker: str
    pattern_type: str
    entry_price: float
    exit_price: float
    profit_pct: float
    profit_krw: float
    hold_seconds: float
    exit_reason: str
    entry_time: str
    exit_time: str


class PatternMetricsResponse(BaseModel):
    """Pattern-specific metrics"""
    pattern_type: str
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_profit_pct: float
    avg_hold_seconds: float


class SessionStatsResponse(BaseModel):
    """Session statistics"""
    session_id: str
    is_running: bool
    started_at: Optional[str]
    open_positions: int
    closed_positions: int
    total_positions: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_pnl_krw: float
    avg_profit_pct: float
    patterns: Dict[str, Dict]  # Pattern A/B/C stats
    exit_breakdown: Dict  # TP/SL/TIME breakdown


class ExitStatsResponse(BaseModel):
    """Exit statistics"""
    total_exits: int
    tp_exits: int
    tp_exit_rate: float
    sl_exits: int
    sl_exit_rate: float
    time_exits: int
    time_exit_rate: float
    winning_exits: int
    win_rate: float
    avg_profit_pct: float


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: Optional[str] = None


# ==================== Router ====================

router = APIRouter(prefix="/api/auto-trading", tags=["auto-trading"])

# Global instances (will be injected via dependency)
_trader = None
_exit_controller = None
_pattern_detector = None


def set_trader(trader, exit_controller, pattern_detector):
    """Set global instances"""
    global _trader, _exit_controller, _pattern_detector
    _trader = trader
    _exit_controller = exit_controller
    _pattern_detector = pattern_detector


# ==================== Endpoints ====================


@router.post("/start", response_model=SessionResponse, summary="Start automated trading session")
async def start_session(request: StartSessionRequest):
    """
    Start automated trading session

    Parameters:
    - enabled_coins: List of coins to trade (None = all)
    - position_size_pct: Position size as % of balance (30-40%)
    - max_positions: Maximum concurrent positions
    - max_daily_trades: Daily trade limit

    Returns:
    - Session ID and status
    """
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        session_id = f"session-{int(datetime.now().timestamp() * 1000)}"

        config = {
            "position_size_pct": request.position_size_pct,
            "max_positions": request.max_positions,
            "max_daily_trades": request.max_daily_trades,
            "trading_window_start": request.trading_window_start,
            "trading_window_end": request.trading_window_end,
        }

        await _trader.start_session(session_id, config)
        await _exit_controller.start_monitoring()

        logger.info(f"[API] Started session: {session_id}")

        return SessionResponse(
            session_id=session_id,
            status="RUNNING",
            started_at=datetime.now().isoformat(),
            is_running=True,
        )

    except Exception as e:
        logger.error(f"[API] Start session error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{session_id}", response_model=SessionResponse, summary="Get session status")
async def get_session_status(session_id: str):
    """Get current session status"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        return SessionResponse(
            session_id=session_id,
            status="RUNNING" if _trader.is_running else "STOPPED",
            started_at=_trader.session_start_time.isoformat() if _trader.session_start_time else None,
            is_running=_trader.is_running,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get status error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/positions/{session_id}",
    response_model=List[PositionResponse],
    summary="Get active positions"
)
async def get_positions(session_id: str):
    """Get all active positions in session"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        positions = []
        for pos_id, position in _trader.positions.items():
            if position.is_active:
                positions.append(
                    PositionResponse(
                        position_id=pos_id,
                        ticker=position.ticker,
                        pattern_type=position.pattern_type,
                        entry_price=position.entry_price,
                        entry_amount_krw=position.entry_amount_krw,
                        current_price=position.current_price,
                        profit_pct=position.profit_pct,
                        profit_krw=position.profit_krw,
                        hold_seconds=position.hold_seconds,
                        stop_loss=position.stop_loss_price,
                        take_profit=position.take_profit_price,
                        status=position.status.value,
                    )
                )

        return positions

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get positions error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/history/{session_id}",
    response_model=List[TradeHistoryResponse],
    summary="Get trade history"
)
async def get_trade_history(
    session_id: str,
    limit: int = Query(100, ge=1, le=1000),
    ticker: Optional[str] = None,
):
    """
    Get completed trades in session

    Parameters:
    - limit: Maximum trades to return (1-1000)
    - ticker: Filter by ticker (optional)
    """
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        trades = []
        for pos_id, position in _trader.positions.items():
            if position.is_closed:
                if ticker and position.ticker != ticker:
                    continue

                trades.append(
                    TradeHistoryResponse(
                        position_id=pos_id,
                        ticker=position.ticker,
                        pattern_type=position.pattern_type,
                        entry_price=position.entry_price,
                        exit_price=position.exit_price or 0,
                        profit_pct=position.profit_pct,
                        profit_krw=position.profit_krw,
                        hold_seconds=position.hold_seconds,
                        exit_reason=position.exit_reason or "UNKNOWN",
                        entry_time=position.entry_time.isoformat(),
                        exit_time=position.exit_time.isoformat() if position.exit_time else "",
                    )
                )

        # Sort by exit time, most recent first
        trades.sort(key=lambda x: x.exit_time, reverse=True)
        return trades[:limit]

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get history error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/patterns/{session_id}",
    response_model=List[PatternMetricsResponse],
    summary="Get pattern metrics"
)
async def get_pattern_metrics(session_id: str):
    """Get success rate for each pattern (A, B, C)"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        pattern_stats = {}

        # Aggregate by pattern
        for pos_id, position in _trader.positions.items():
            if not position.is_closed:
                continue

            pattern = position.pattern_type
            if pattern not in pattern_stats:
                pattern_stats[pattern] = {
                    "total": 0,
                    "winning": 0,
                    "total_hold": 0,
                    "total_profit": 0,
                }

            stats = pattern_stats[pattern]
            stats["total"] += 1
            if position.profit_pct > 0:
                stats["winning"] += 1
            stats["total_hold"] += position.hold_seconds
            stats["total_profit"] += position.profit_pct

        # Convert to response
        results = []
        for pattern, stats in pattern_stats.items():
            results.append(
                PatternMetricsResponse(
                    pattern_type=pattern,
                    total_trades=stats["total"],
                    winning_trades=stats["winning"],
                    losing_trades=stats["total"] - stats["winning"],
                    win_rate=(stats["winning"] / stats["total"] * 100) if stats["total"] > 0 else 0,
                    avg_profit_pct=stats["total_profit"] / stats["total"] if stats["total"] > 0 else 0,
                    avg_hold_seconds=stats["total_hold"] / stats["total"] if stats["total"] > 0 else 0,
                )
            )

        return sorted(results, key=lambda x: x.pattern_type)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get patterns error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{session_id}", response_model=SessionStatsResponse, summary="Get session statistics")
async def get_session_stats(session_id: str):
    """Get comprehensive session statistics"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        stats = _trader.get_session_stats()
        exit_stats = _exit_controller.get_exit_statistics()

        # Build pattern breakdown
        pattern_breakdown = {}
        for pattern in ["A", "B", "C"]:
            pattern_trades = [p for p in _trader.positions.values() if p.is_closed and p.pattern_type == pattern]
            if pattern_trades:
                pattern_breakdown[pattern] = {
                    "count": len(pattern_trades),
                    "win_rate": (
                        len([p for p in pattern_trades if p.profit_pct > 0]) / len(pattern_trades) * 100
                    ),
                    "avg_profit_pct": sum([p.profit_pct for p in pattern_trades]) / len(pattern_trades),
                }
            else:
                pattern_breakdown[pattern] = {"count": 0, "win_rate": 0, "avg_profit_pct": 0}

        return SessionStatsResponse(
            session_id=session_id,
            is_running=stats["is_running"],
            started_at=_trader.session_start_time.isoformat() if _trader.session_start_time else None,
            open_positions=stats["open_positions"],
            closed_positions=stats["closed_positions"],
            total_positions=stats["total_positions"],
            winning_trades=stats["winning_trades"],
            losing_trades=stats["closed_positions"] - stats["winning_trades"],
            win_rate=stats["win_rate"],
            total_pnl_krw=stats["total_pnl_krw"],
            avg_profit_pct=(
                stats["total_pnl_krw"] / (stats["closed_positions"] * 1000000) * 100
                if stats["closed_positions"] > 0
                else 0
            ),
            patterns=pattern_breakdown,
            exit_breakdown={
                "take_profit": {
                    "count": exit_stats["tp_exits"],
                    "rate": exit_stats["tp_exit_rate"],
                },
                "stop_loss": {
                    "count": exit_stats["sl_exits"],
                    "rate": exit_stats["sl_exit_rate"],
                },
                "time_limit": {
                    "count": exit_stats["time_exits"],
                    "rate": exit_stats["time_exit_rate"],
                },
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/exit-stats/{session_id}", response_model=ExitStatsResponse, summary="Get exit statistics")
async def get_exit_stats(session_id: str):
    """Get detailed exit statistics (TP/SL/TIME breakdown)"""
    if _exit_controller is None:
        raise HTTPException(status_code=500, detail="Exit controller not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        stats = _exit_controller.get_exit_statistics()

        return ExitStatsResponse(
            total_exits=stats["total_exits"],
            tp_exits=stats["tp_exits"],
            tp_exit_rate=stats["tp_exit_rate"],
            sl_exits=stats["sl_exits"],
            sl_exit_rate=stats["sl_exit_rate"],
            time_exits=stats["time_exits"],
            time_exit_rate=stats["time_exit_rate"],
            winning_exits=stats["winning_exits"],
            win_rate=stats["win_rate"],
            avg_profit_pct=stats["avg_profit_pct"],
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Get exit stats error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pause/{session_id}", response_model=SessionResponse, summary="Pause trading")
async def pause_trading(session_id: str):
    """Pause trading but keep positions open"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        _trader.is_running = False
        logger.info(f"[API] Paused session: {session_id}")

        return SessionResponse(
            session_id=session_id,
            status="PAUSED",
            started_at=_trader.session_start_time.isoformat() if _trader.session_start_time else None,
            is_running=False,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Pause error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resume/{session_id}", response_model=SessionResponse, summary="Resume trading")
async def resume_trading(session_id: str):
    """Resume trading after pause"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        _trader.is_running = True
        logger.info(f"[API] Resumed session: {session_id}")

        return SessionResponse(
            session_id=session_id,
            status="RUNNING",
            started_at=_trader.session_start_time.isoformat() if _trader.session_start_time else None,
            is_running=True,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Resume error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop/{session_id}", response_model=SessionResponse, summary="Stop trading")
async def stop_trading(session_id: str):
    """Stop trading and close all positions"""
    if _trader is None:
        raise HTTPException(status_code=500, detail="Trading system not initialized")

    try:
        if session_id != _trader.session_id:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        await _trader.stop_session()
        await _exit_controller.stop_monitoring()

        logger.info(f"[API] Stopped session: {session_id}")

        return SessionResponse(
            session_id=session_id,
            status="STOPPED",
            started_at=_trader.session_start_time.isoformat() if _trader.session_start_time else None,
            is_running=False,
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Stop error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", summary="Health check")
async def health_check():
    """Check if trading system is initialized"""
    return {
        "status": "ok" if _trader and _exit_controller else "not_initialized",
        "timestamp": datetime.now().isoformat(),
    }
