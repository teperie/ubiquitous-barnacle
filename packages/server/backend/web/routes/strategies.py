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


class VolumeSurgeScalpingRequest(BaseModel):
    """고거래량 급등주 스캘핑 매매 요청 (초단위 스켈핑용)"""
    amount_per_trade: float = 50000          # 거래당 금액
    max_daily_trades: int = 100              # 일일 최대 거래 수
    take_profit_percent: float = 3.0         # 익절 비율 (%) - 초단위용: 3%
    stop_loss_percent: float = -1.5          # 손절 비율 (%) - 초단위용: -1.5%
    volume_multiplier: float = 3.0           # 거래량 배수
    enabled_coins: Optional[list] = None     # 활성화 코인 (None = 모든 코인)


@router.post("/volume-surge-scalping/start")
async def start_volume_surge_scalping(request: VolumeSurgeScalpingRequest):
    """
    고거래량 급등주 초단위 스켈핑 자동매매 시작

    이 API는 거래량이 많은 급등주를 자동으로 감지하고 초단위 스켈핑 거래를 시작합니다.

    Parameters:
    - amount_per_trade: 한 번의 거래당 사용할 금액 (기본값: 50,000 KRW)
    - max_daily_trades: 하루 최대 거래 횟수 (기본값: 100)
    - take_profit_percent: 익절 목표 수익률 (기본값: 3% - 초단위 스켈핑용)
    - stop_loss_percent: 손절 손실률 (기본값: -1.5% - 초단위 스켈핑용)
    - volume_multiplier: 평균 거래량 대비 몇 배 이상을 급등으로 판단할지 (기본값: 3배)
    - enabled_coins: 거래할 코인 목록 (기본값: None = 모든 코인)

    Response:
    - session_id: 자동매매 세션 ID
    - status: 세션 상태
    - config: 적용된 설정
    """
    try:
        from src.config.di_container import get_di_container
        from src.domain.services.auto_trading_manager import (
            AutoTradingManager,
            AutoTradingConfig,
            TradingFrequency
        )

        container = get_di_container()
        auto_trading_manager = container.get("auto_trading_manager")

        if auto_trading_manager is None:
            raise HTTPException(status_code=500, detail="AutoTradingManager not initialized")

        # 설정 생성
        config = AutoTradingConfig(
            name="Volume Surge Scalping",
            strategy_type="volume_surge_scalping",
            amount_per_trade=request.amount_per_trade,
            max_daily_trades=request.max_daily_trades,
            frequency=TradingFrequency.EVERY_1MIN,  # 1분 단위로 모니터링
            auto_take_profit=request.take_profit_percent,
            auto_stop_loss=request.stop_loss_percent,
            enabled_coins=request.enabled_coins,
            min_confidence=70.0  # 최소 신뢰도
        )

        # 전략 매개변수 설정
        params = {
            "volume_multiplier": request.volume_multiplier,
            "take_profit_percent": request.take_profit_percent,
            "stop_loss_percent": abs(request.stop_loss_percent)
        }

        # 세션 생성
        session = auto_trading_manager.create_session(config)

        # 세션 시작
        session = auto_trading_manager.start_session(session.id)

        logger.info(f"Volume Surge Scalping session started: {session.id}")

        return {
            "success": True,
            "session_id": session.id,
            "status": session.status.value,
            "config": {
                "amount_per_trade": request.amount_per_trade,
                "max_daily_trades": request.max_daily_trades,
                "take_profit": f"{request.take_profit_percent}%",
                "stop_loss": f"{request.stop_loss_percent}%",
                "volume_multiplier": f"{request.volume_multiplier}x",
                "enabled_coins": request.enabled_coins or "All coins"
            }
        }

    except Exception as e:
        logger.error(f"Error starting volume surge scalping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/volume-surge-scalping/stop/{session_id}")
async def stop_volume_surge_scalping(session_id: str):
    """
    고거래량 급등주 스캘핑 자동매매 중지

    Parameters:
    - session_id: 중지할 세션 ID

    Response:
    - success: 중지 성공 여부
    - session_id: 세션 ID
    - final_stats: 최종 통계
    """
    try:
        from src.config.di_container import get_di_container

        container = get_di_container()
        auto_trading_manager = container.get("auto_trading_manager")

        if auto_trading_manager is None:
            raise HTTPException(status_code=500, detail="AutoTradingManager not initialized")

        # 세션 중지
        session = auto_trading_manager.stop_session(session_id)

        logger.info(f"Volume Surge Scalping session stopped: {session_id}")

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "final_stats": {
                "total_trades": session.total_trades,
                "total_profit": session.total_profit,
                "total_loss": session.total_loss,
                "daily_trades": session.daily_trades,
                "daily_profit": session.daily_profit,
                "daily_loss": session.daily_loss
            }
        }

    except Exception as e:
        logger.error(f"Error stopping volume surge scalping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/volume-surge-scalping/status/{session_id}")
async def get_volume_surge_status(session_id: str):
    """
    고거래량 급등주 스캘핑 자동매매 상태 조회

    Parameters:
    - session_id: 조회할 세션 ID

    Response:
    - session_id: 세션 ID
    - status: 현재 상태
    - stats: 현재 통계
    - active_positions: 현재 보유 포지션
    """
    try:
        from src.config.di_container import get_di_container

        container = get_di_container()
        auto_trading_manager = container.get("auto_trading_manager")

        if auto_trading_manager is None:
            raise HTTPException(status_code=500, detail="AutoTradingManager not initialized")

        session = auto_trading_manager.get_session(session_id)

        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "stats": {
                "total_trades": session.total_trades,
                "total_profit": session.total_profit,
                "total_loss": session.total_loss,
                "daily_trades": session.daily_trades,
                "daily_profit": session.daily_profit,
                "daily_loss": session.daily_loss
            },
            "active_positions": session.active_positions,
            "start_time": session.start_time.isoformat() if session.start_time else None,
            "error_count": session.error_count
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting volume surge status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


class UltraFastScalpingRequest(BaseModel):
    """극고속 틱 기반 스켈핑 매매 요청"""
    amount_per_trade: float = 50000          # 거래당 금액
    max_daily_trades: int = 100              # 일일 최대 거래 수
    take_profit_percent: float = 3.0         # 익절 비율 (%) - 3%
    stop_loss_percent: float = -1.5          # 손절 비율 (%) - -1.5%
    volume_multiplier: float = 3.0           # 거래량 배수 (3배 이상)
    enabled_coins: Optional[list] = None     # 활성화 코인


@router.post("/ultra-fast-scalping/start")
async def start_ultra_fast_scalping(request: UltraFastScalpingRequest):
    """
    극고속 틱 기반 스켈핑 자동매매 시작

    특징:
    - 거래량 우선 분석 (급등 감지)
    - 매 틱마다 익절/손절 판단
    - 상승 추세 중이면 매도 보류
    - 초단위 거래 최적화

    Parameters:
    - amount_per_trade: 거래당 금액 (기본: 50,000)
    - max_daily_trades: 일일 최대 거래 (기본: 100)
    - take_profit_percent: 익절 목표 % (기본: 3.0%)
    - stop_loss_percent: 손절 한도 % (기본: -1.5%)
    - volume_multiplier: 거래량 배수 (기본: 3.0배)
    - enabled_coins: 거래 코인 목록 (기본: 모든 코인)
    """
    try:
        from backend.strategies.ultra_fast_scalping_manager import get_ultra_fast_manager

        manager = get_ultra_fast_manager()

        # 설정 생성
        config = {
            "amount_per_trade": request.amount_per_trade,
            "max_daily_trades": request.max_daily_trades,
            "take_profit_percent": request.take_profit_percent,
            "stop_loss_percent": request.stop_loss_percent,
            "volume_multiplier": request.volume_multiplier,
            "enabled_coins": request.enabled_coins
        }

        # 세션 생성 및 시작
        session = await manager.create_session(config)
        session = await manager.start_session(session.id)

        logger.info(f"Ultra Fast Scalping session started: {session.id}")

        return {
            "success": True,
            "session_id": session.id,
            "status": session.status.value,
            "strategy_details": {
                "buy_priority": [
                    "1. Volume surge (3x+) - REQUIRED",
                    "2. Price surge (+1%)",
                    "3. RSI bullish (>50)",
                    "4. MACD positive (>0)"
                ],
                "sell_logic": [
                    "Stop loss: -1.5% (immediate)",
                    "Take profit: +3.0% (hold if uptrend)",
                    "Uptrend hold: Keep position if trend active",
                    "Time limit: 30 minutes maximum"
                ]
            },
            "config": {
                "amount_per_trade": request.amount_per_trade,
                "max_daily_trades": request.max_daily_trades,
                "take_profit": f"{request.take_profit_percent}%",
                "stop_loss": f"{request.stop_loss_percent}%",
                "volume_multiplier": f"{request.volume_multiplier}x",
                "enabled_coins": request.enabled_coins or "All coins"
            }
        }

    except Exception as e:
        logger.error(f"Error starting ultra fast scalping: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ultra-fast-scalping/status/{session_id}")
async def get_ultra_fast_status(session_id: str):
    """극고속 스켈핑 자동매매 상태 조회"""
    try:
        from backend.strategies.ultra_fast_scalping_manager import get_ultra_fast_manager

        manager = get_ultra_fast_manager()
        session = await manager.get_session(session_id)

        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "stats": {
                "total_trades": session.total_trades,
                "total_profit": session.total_profit,
                "total_loss": session.total_loss,
                "daily_trades": session.daily_trades,
                "daily_profit": session.daily_profit,
                "daily_loss": session.daily_loss
            },
            "active_positions": session.active_positions,
            "start_time": session.start_time.isoformat() if session.start_time else None,
            "error_count": session.error_count
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting ultra fast scalping status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ultra-fast-scalping/stop/{session_id}")
async def stop_ultra_fast_scalping(session_id: str):
    """극고속 스켈핑 자동매매 중지"""
    try:
        from backend.strategies.ultra_fast_scalping_manager import get_ultra_fast_manager

        manager = get_ultra_fast_manager()
        session = await manager.stop_session(session_id)

        logger.info(f"Ultra Fast Scalping session stopped: {session_id}")

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "final_stats": {
                "total_trades": session.total_trades,
                "total_profit": session.total_profit,
                "total_loss": session.total_loss,
                "daily_trades": session.daily_trades,
                "daily_profit": session.daily_profit,
                "daily_loss": session.daily_loss
            }
        }

    except Exception as e:
        logger.error(f"Error stopping ultra fast scalping: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ultra-fast-scalping/positions/{session_id}")
async def get_ultra_fast_positions(session_id: str):
    """극고속 스켈핑 현재 보유 포지션 조회"""
    try:
        from backend.strategies.ultra_fast_scalping_manager import get_ultra_fast_manager
        from backend.database.database import get_db
        from backend.database.models import UltraFastPosition

        manager = get_ultra_fast_manager()
        session = await manager.get_session(session_id)

        if session is None:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

        # 데이터베이스에서 활성 포지션 조회
        db = next(get_db())
        positions = db.query(UltraFastPosition).filter(
            UltraFastPosition.session_id == session_id,
            UltraFastPosition.is_active == True
        ).all()

        active_positions = []
        total_profit_krw = 0
        total_profit_pct = 0
        average_profit_pct = 0

        for pos in positions:
            active_positions.append({
                "ticker": pos.ticker,
                "buy_price": pos.buy_price,
                "buy_amount": pos.buy_amount,
                "buy_time": pos.buy_time.isoformat(),
                "current_price": pos.current_price,
                "profit_krw": pos.profit_krw,
                "profit_pct": pos.profit_pct,
                "partial_sells": pos.partial_sells,
                "remaining_ratio": 1.0 - pos.total_sold_ratio
            })
            total_profit_krw += pos.profit_krw or 0
            total_profit_pct += pos.profit_pct or 0

        if active_positions:
            average_profit_pct = total_profit_pct / len(active_positions)

        return {
            "success": True,
            "session_id": session_id,
            "status": session.status.value,
            "active_positions": active_positions,
            "summary": {
                "total_positions": len(active_positions),
                "total_invested": sum(pos["buy_amount"] for pos in active_positions),
                "total_profit_krw": total_profit_krw,
                "total_profit_pct": total_profit_pct,
                "average_profit_pct": average_profit_pct
            }
        }

    except Exception as e:
        logger.error(f"Error getting ultra fast scalping positions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/ultra-fast-scalping/history/{session_id}")
async def get_ultra_fast_history(session_id: str, limit: int = 50):
    """극고속 스켈핑 거래 이력 조회 (완료된 포지션)"""
    try:
        from backend.database.database import get_db
        from backend.database.models import UltraFastPosition

        db = next(get_db())
        completed_positions = db.query(UltraFastPosition).filter(
            UltraFastPosition.session_id == session_id,
            UltraFastPosition.is_active == False
        ).order_by(UltraFastPosition.sell_time.desc()).limit(limit).all()

        history = []
        total_profit = 0

        for pos in completed_positions:
            profit_krw = pos.profit_krw or 0
            history.append({
                "ticker": pos.ticker,
                "buy_price": pos.buy_price,
                "buy_amount": pos.buy_amount,
                "buy_time": pos.buy_time.isoformat(),
                "sell_price": pos.sell_price,
                "sell_time": pos.sell_time.isoformat() if pos.sell_time else None,
                "sell_reason": pos.sell_reason,
                "profit_krw": profit_krw,
                "profit_pct": pos.profit_pct,
                "partial_sells": pos.partial_sells,
                "duration_minutes": (pos.sell_time - pos.buy_time).total_seconds() / 60 if pos.sell_time else 0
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
        logger.error(f"Error getting ultra fast scalping history: {e}")
        raise HTTPException(status_code=500, detail=str(e))
