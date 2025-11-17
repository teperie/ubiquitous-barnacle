"""
WebSocket Trading API Routes
Real-time ultra-fast scalping management endpoints
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

from backend.strategies.websocket_scalping_manager import (
    get_websocket_scalping_manager,
    WebsocketScalpingSession,
    EntryPattern
)
from backend.database.database import get_db
from backend.database.models import WebsocketTrade
from backend.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/websocket-trading", tags=["websocket-trading"])


class StartWebsocketTradingRequest(BaseModel):
    """WebSocket 거래 시작 요청"""
    enabled_coins: Optional[List[str]] = None
    position_size_pct: float = 0.35  # 30-40%
    max_positions: int = 3
    max_daily_trades: int = 50


class WebsocketPositionResponse(BaseModel):
    """활성 포지션 응답"""
    ticker: str
    entry_pattern: str
    entry_price: float
    entry_amount: float
    entry_time: str
    stop_loss: float
    take_profit: float
    max_holding_seconds: int
    duration_seconds: int
    is_expired: bool


class WebsocketSessionResponse(BaseModel):
    """WebSocket 세션 응답"""
    session_id: str
    status: str
    created_at: str
    started_at: Optional[str]
    active_positions: Dict[str, WebsocketPositionResponse]
    stats: Dict[str, Any]


@router.post("/start")
async def start_websocket_trading(request: StartWebsocketTradingRequest):
    """
    WebSocket 극고속 스켈핑 거래 시작

    Args:
        enabled_coins: 거래할 코인 목록 (미지정 시 전체 코인)
        position_size_pct: 포지션 크기 비율 (30-40%, 기본 35%)
        max_positions: 최대 동시 포지션 수 (기본: 3)
        max_daily_trades: 일일 최대 거래 수 (기본: 50)

    Returns:
        세션 ID와 초기 상태
    """
    try:
        manager = get_websocket_scalping_manager()

        # 설정 구성
        config = {
            "enabled_coins": request.enabled_coins,
            "position_size_pct": request.position_size_pct,
            "max_positions": request.max_positions,
            "max_daily_trades": request.max_daily_trades
        }

        # 세션 생성
        session = await manager.create_session(config)

        # 세션 시작
        session = await manager.start_session(session.id)

        logger.info(f"WebSocket trading session started: {session.id}")

        return {
            "success": True,
            "session_id": session.id,
            "status": session.status.value,
            "created_at": session.created_at.isoformat(),
            "config": {
                "position_size_pct": f"{request.position_size_pct:.0%}",
                "max_positions": request.max_positions,
                "max_daily_trades": request.max_daily_trades,
                "enabled_coins": request.enabled_coins or "All coins"
            }
        }

    except Exception as e:
        logger.error(f"Error starting WebSocket trading: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status/{session_id}")
async def get_websocket_status(session_id: str):
    """
    WebSocket 거래 세션 상태 조회

    Args:
        session_id: 세션 ID

    Returns:
        세션 상태 및 활성 포지션
    """
    try:
        manager = get_websocket_scalping_manager()
        session = await manager.get_session(session_id)

        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        # 활성 포지션 변환
        active_positions = {}

        for ticker, position in session.active_positions.items():
            active_positions[ticker] = {
                "ticker": ticker,
                "entry_pattern": position.entry_pattern.value,
                "entry_price": position.entry_price,
                "entry_amount": position.entry_amount_krw,
                "entry_time": position.entry_time.isoformat(),
                "stop_loss": position.stop_loss,
                "take_profit": position.take_profit,
                "max_holding_seconds": position.max_holding_seconds,
                "duration_seconds": position.duration_seconds,
                "is_expired": position.is_expired
            }

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "created_at": session.created_at.isoformat(),
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "active_positions": active_positions,
            "stats": {
                "total_positions": len(session.active_positions),
                "total_trades": session.total_trades,
                "daily_trades": session.daily_trades,
                "total_profit": session.total_profit,
                "daily_profit": session.daily_profit,
                "total_loss": session.total_loss,
                "daily_loss": session.daily_loss,
                "net_profit": session.total_profit - session.total_loss
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting WebSocket status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop/{session_id}")
async def stop_websocket_trading(session_id: str):
    """
    WebSocket 거래 세션 중지

    Args:
        session_id: 세션 ID

    Returns:
        최종 통계
    """
    try:
        manager = get_websocket_scalping_manager()
        session = await manager.stop_session(session_id)

        logger.info(f"WebSocket trading session stopped: {session_id}")

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "stopped_at": session.stopped_at.isoformat() if session.stopped_at else None,
            "final_stats": {
                "total_trades": session.total_trades,
                "daily_trades": session.daily_trades,
                "total_profit": session.total_profit,
                "daily_profit": session.daily_profit,
                "total_loss": session.total_loss,
                "daily_loss": session.daily_loss,
                "net_profit": session.total_profit - session.total_loss
            }
        }

    except Exception as e:
        logger.error(f"Error stopping WebSocket trading: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/positions/{session_id}")
async def get_active_positions(session_id: str):
    """
    현재 활성 포지션 조회

    Args:
        session_id: 세션 ID

    Returns:
        활성 포지션 목록
    """
    try:
        manager = get_websocket_scalping_manager()
        session = await manager.get_session(session_id)

        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        positions = []
        total_invested = 0.0
        total_profit = 0.0

        for ticker, position in session.active_positions.items():
            positions.append({
                "ticker": ticker,
                "entry_pattern": position.entry_pattern.value,
                "entry_price": position.entry_price,
                "entry_amount": position.entry_amount_krw,
                "entry_time": position.entry_time.isoformat(),
                "duration_seconds": position.duration_seconds,
                "is_expired": position.is_expired,
                "stop_loss": position.stop_loss,
                "take_profit": position.take_profit
            })

            total_invested += position.entry_amount_krw

        return {
            "success": True,
            "session_id": session_id,
            "active_positions": positions,
            "summary": {
                "total_positions": len(positions),
                "total_invested": total_invested
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting active positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{session_id}")
async def get_trade_history(
    session_id: str,
    limit: int = Query(50, ge=1, le=1000)
):
    """
    거래 이력 조회

    Args:
        session_id: 세션 ID
        limit: 최대 조회 수

    Returns:
        완료된 거래 이력
    """
    try:
        db = next(get_db())

        # 완료된 거래 조회
        trades = db.query(WebsocketTrade).filter(
            WebsocketTrade.session_id == session_id,
            WebsocketTrade.is_active == False
        ).order_by(WebsocketTrade.exit_time.desc()).limit(limit).all()

        history = []
        total_profit = 0.0

        for trade in trades:
            profit_krw = trade.profit_krw or 0.0
            history.append({
                "ticker": trade.ticker,
                "entry_pattern": trade.entry_pattern,
                "entry_price": trade.entry_price,
                "entry_amount": trade.entry_amount,
                "entry_time": trade.entry_time.isoformat(),
                "exit_price": trade.exit_price,
                "exit_time": trade.exit_time.isoformat() if trade.exit_time else None,
                "exit_reason": trade.exit_reason,
                "profit_krw": profit_krw,
                "profit_pct": trade.profit_pct,
                "holding_seconds": trade.holding_seconds
            })

            total_profit += profit_krw

        return {
            "success": True,
            "session_id": session_id,
            "completed_trades": len(history),
            "total_profit": total_profit,
            "history": history
        }

    except Exception as e:
        logger.error(f"Error getting trade history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/patterns/{session_id}")
async def get_active_patterns(session_id: str):
    """
    현재 진행 중인 거래의 진입 패턴 분석

    Args:
        session_id: 세션 ID

    Returns:
        활성 포지션의 패턴 정보
    """
    try:
        manager = get_websocket_scalping_manager()
        session = await manager.get_session(session_id)

        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        patterns = {}
        pattern_counts = {
            "PATTERN_A": 0,
            "PATTERN_B": 0,
            "PATTERN_C": 0
        }

        for ticker, position in session.active_positions.items():
            pattern = position.entry_pattern.value.upper()

            patterns[ticker] = {
                "pattern": pattern,
                "entry_price": position.entry_price,
                "entry_time": position.entry_time.isoformat(),
                "duration_seconds": position.duration_seconds,
                "holding_limit": position.max_holding_seconds,
                "time_remaining": max(0, position.max_holding_seconds - position.duration_seconds)
            }

            pattern_key = f"PATTERN_{pattern}"
            if pattern_key in pattern_counts:
                pattern_counts[pattern_key] += 1

        return {
            "success": True,
            "session_id": session_id,
            "active_patterns": patterns,
            "pattern_summary": {
                "pattern_a_count": pattern_counts["PATTERN_A"],
                "pattern_b_count": pattern_counts["PATTERN_B"],
                "pattern_c_count": pattern_counts["PATTERN_C"],
                "total_active": len(patterns)
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting active patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{session_id}")
async def get_session_stats(session_id: str):
    """
    세션 통계 조회

    Args:
        session_id: 세션 ID

    Returns:
        상세 거래 통계
    """
    try:
        manager = get_websocket_scalping_manager()
        session = await manager.get_session(session_id)

        if not session:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        db = next(get_db())

        # 모든 거래 조회 (활성 및 비활성)
        all_trades = db.query(WebsocketTrade).filter(
            WebsocketTrade.session_id == session_id
        ).all()

        completed_trades = [t for t in all_trades if not t.is_active]
        winning_trades = [t for t in completed_trades if t.profit_krw and t.profit_krw > 0]
        losing_trades = [t for t in completed_trades if t.profit_krw and t.profit_krw <= 0]

        total_profit = sum(t.profit_krw or 0 for t in completed_trades)
        avg_profit = total_profit / len(completed_trades) if completed_trades else 0
        win_rate = len(winning_trades) / len(completed_trades) * 100 if completed_trades else 0

        # 패턴별 통계
        pattern_stats = {}
        for trade in completed_trades:
            pattern = trade.entry_pattern or "UNKNOWN"
            if pattern not in pattern_stats:
                pattern_stats[pattern] = {
                    "count": 0,
                    "profit": 0.0,
                    "win_count": 0
                }

            pattern_stats[pattern]["count"] += 1
            pattern_stats[pattern]["profit"] += trade.profit_krw or 0

            if trade.profit_krw and trade.profit_krw > 0:
                pattern_stats[pattern]["win_count"] += 1

        return {
            "success": True,
            "session_id": session_id,
            "session_duration": {
                "started": session.started_at.isoformat() if session.started_at else None,
                "elapsed_seconds": int((datetime.now() - session.started_at).total_seconds()) if session.started_at else 0
            },
            "trade_stats": {
                "total_trades": session.total_trades,
                "daily_trades": session.daily_trades,
                "completed_trades": len(completed_trades),
                "active_trades": len(session.active_positions),
                "winning_trades": len(winning_trades),
                "losing_trades": len(losing_trades),
                "win_rate": f"{win_rate:.1f}%"
            },
            "profit_stats": {
                "total_profit": total_profit,
                "daily_profit": session.daily_profit,
                "total_loss": session.total_loss,
                "daily_loss": session.daily_loss,
                "net_profit": total_profit - session.total_loss,
                "avg_profit_per_trade": avg_profit
            },
            "pattern_stats": pattern_stats
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
