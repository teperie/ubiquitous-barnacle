"""Auto Trading Controller

자동 매매 API 엔드포인트
"""

from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from src.config.di_container import get_di_container
from src.application.use_cases.auto_trading.start_auto_trading_use_case import (
    StartAutoTradingRequest,
    StartAutoTradingUseCase,
    StopAutoTradingUseCase,
    PauseAutoTradingUseCase,
    ResumeAutoTradingUseCase,
    GetAutoTradingStatusUseCase
)

# Router
router = APIRouter()


# ==================== Pydantic Schemas ====================

class StartAutoTradingRequestSchema(BaseModel):
    """자동 매매 시작 요청"""
    name: str = Field(..., description="자동 매매 이름")
    strategy_type: str = Field(default="scalping", description="전략 타입: scalping, swing, safe")
    amount_per_trade: float = Field(default=50000, description="거래당 금액 (KRW)")
    max_daily_trades: int = Field(default=10, description="일일 최대 거래수")
    max_daily_loss: float = Field(default=-200000, description="일일 최대 손실 (KRW)")
    frequency: str = Field(default="30m", description="거래 빈도: 1m, 5m, 15m, 30m, 1h, 4h, 1d")
    min_confidence: float = Field(default=70.0, description="최소 신뢰도 (0-100)")
    auto_stop_loss: float = Field(default=-1.0, description="자동 손절 (%)")
    auto_take_profit: float = Field(default=2.0, description="자동 익절 (%)")
    enabled_coins: Optional[List[str]] = Field(default=None, description="활성화할 코인 목록")
    disabled_coins: Optional[List[str]] = Field(default=None, description="비활성화할 코인 목록")
    diversification_limit: float = Field(default=0.3, description="단일 코인 최대 비율")

    class Config:
        json_schema_extra = {
            "example": {
                "name": "나의 첫 자동 매매",
                "strategy_type": "scalping",
                "amount_per_trade": 50000,
                "max_daily_trades": 10,
                "frequency": "30m",
                "min_confidence": 70,
            }
        }


class AutoTradingResponseSchema(BaseModel):
    """자동 매매 응답"""
    session_id: str = Field(..., description="세션 ID")
    status: str = Field(..., description="상태")
    config: dict = Field(..., description="설정")
    message: str = Field(default="", description="메시지")


class AutoTradingStatusResponseSchema(BaseModel):
    """자동 매매 상태 응답"""
    session_id: str = Field(..., description="세션 ID")
    name: str = Field(..., description="이름")
    status: str = Field(..., description="상태")
    statistics: dict = Field(..., description="통계")
    config: dict = Field(..., description="설정")


class AutoTradingSessionListResponseSchema(BaseModel):
    """자동 매매 세션 목록 응답"""
    sessions: List[dict] = Field(..., description="세션 목록")
    total: int = Field(..., description="전체 세션 수")


# ==================== Dependency Injection ====================

def get_start_auto_trading_use_case() -> StartAutoTradingUseCase:
    """자동 매매 시작 use case 주입"""
    container = get_di_container()
    return container.get("start_auto_trading_use_case")


def get_stop_auto_trading_use_case() -> StopAutoTradingUseCase:
    """자동 매매 중지 use case 주입"""
    container = get_di_container()
    return container.get("stop_auto_trading_use_case")


def get_pause_auto_trading_use_case() -> PauseAutoTradingUseCase:
    """자동 매매 일시중지 use case 주입"""
    container = get_di_container()
    return container.get("pause_auto_trading_use_case")


def get_resume_auto_trading_use_case() -> ResumeAutoTradingUseCase:
    """자동 매매 재개 use case 주입"""
    container = get_di_container()
    return container.get("resume_auto_trading_use_case")


def get_get_auto_trading_status_use_case() -> GetAutoTradingStatusUseCase:
    """자동 매매 상태 조회 use case 주입"""
    container = get_di_container()
    return container.get("get_auto_trading_status_use_case")


# ==================== Endpoints ====================

@router.post(
    "/start",
    response_model=AutoTradingResponseSchema,
    summary="자동 매매 시작",
    description="자동 매매를 시작합니다. 한 번의 호출로 설정된 전략으로 자동 거래가 활성화됩니다."
)
async def start_auto_trading(
    request_data: StartAutoTradingRequestSchema,
    use_case: StartAutoTradingUseCase = Depends(get_start_auto_trading_use_case)
) -> AutoTradingResponseSchema:
    """
    자동 매매 시작

    ### 예시
    ```bash
    curl -X POST "http://localhost:8000/api/auto-trading/start" \\
      -H "Content-Type: application/json" \\
      -d '{
        "name": "나의 첫 자동 매매"
      }'
    ```

    ### 응답
    ```json
    {
      "session_id": "sess-12345",
      "status": "running",
      "config": {
        "name": "나의 첫 자동 매매",
        "strategy_type": "scalping",
        "amount_per_trade": 50000,
        "frequency": "30m",
        "min_confidence": 70
      },
      "message": "자동 매매 '나의 첫 자동 매매' 시작됨"
    }
    ```
    """
    try:
        # Use Case 실행
        request = StartAutoTradingRequest(
            name=request_data.name,
            strategy_type=request_data.strategy_type,
            amount_per_trade=request_data.amount_per_trade,
            max_daily_trades=request_data.max_daily_trades,
            max_daily_loss=request_data.max_daily_loss,
            frequency=request_data.frequency,
            min_confidence=request_data.min_confidence,
            auto_stop_loss=request_data.auto_stop_loss,
            auto_take_profit=request_data.auto_take_profit,
            enabled_coins=request_data.enabled_coins,
            disabled_coins=request_data.disabled_coins,
            diversification_limit=request_data.diversification_limit
        )

        result = use_case.execute(request)

        return AutoTradingResponseSchema(
            session_id=result.session_id,
            status=result.status,
            config=result.config,
            message=result.message
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"자동 매매 시작 중 오류: {str(e)}")


@router.get(
    "/status/{session_id}",
    response_model=AutoTradingStatusResponseSchema,
    summary="자동 매매 상태 조회",
    description="세션 ID로 자동 매매의 상태와 통계를 조회합니다."
)
async def get_auto_trading_status(
    session_id: str,
    use_case: GetAutoTradingStatusUseCase = Depends(get_get_auto_trading_status_use_case)
) -> AutoTradingStatusResponseSchema:
    """
    자동 매매 상태 조회

    ### 예시
    ```bash
    curl "http://localhost:8000/api/auto-trading/status/sess-12345"
    ```

    ### 응답
    ```json
    {
      "session_id": "sess-12345",
      "name": "나의 첫 자동 매매",
      "status": "running",
      "statistics": {
        "total_trades": 5,
        "daily_trades": 2,
        "total_profit": 125000,
        "total_loss": -15000,
        "roi": 11.0,
        "daily_roi": 11.0
      },
      "config": {
        "strategy_type": "scalping",
        "amount_per_trade": 50000,
        "frequency": "30m",
        "min_confidence": 70,
        "max_daily_trades": 10,
        "max_daily_loss": -200000
      }
    }
    ```
    """
    try:
        result = use_case.execute(session_id)
        return AutoTradingStatusResponseSchema(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"상태 조회 중 오류: {str(e)}")


@router.post(
    "/pause/{session_id}",
    response_model=dict,
    summary="자동 매매 일시중지",
    description="세션을 일시중지합니다. 포지션은 유지되고 새로운 거래는 하지 않습니다."
)
async def pause_auto_trading(
    session_id: str,
    use_case: PauseAutoTradingUseCase = Depends(get_pause_auto_trading_use_case)
) -> dict:
    """
    자동 매매 일시중지

    ### 예시
    ```bash
    curl -X POST "http://localhost:8000/api/auto-trading/pause/sess-12345"
    ```

    ### 응답
    ```json
    {
      "session_id": "sess-12345",
      "status": "paused",
      "message": "자동 매매 일시중지됨"
    }
    ```
    """
    try:
        result = use_case.execute(session_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"일시중지 중 오류: {str(e)}")


@router.post(
    "/resume/{session_id}",
    response_model=dict,
    summary="자동 매매 재개",
    description="일시중지된 세션을 재개합니다."
)
async def resume_auto_trading(
    session_id: str,
    use_case: ResumeAutoTradingUseCase = Depends(get_resume_auto_trading_use_case)
) -> dict:
    """
    자동 매매 재개

    ### 예시
    ```bash
    curl -X POST "http://localhost:8000/api/auto-trading/resume/sess-12345"
    ```

    ### 응답
    ```json
    {
      "session_id": "sess-12345",
      "status": "running",
      "message": "자동 매매 재개됨"
    }
    ```
    """
    try:
        result = use_case.execute(session_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"재개 중 오류: {str(e)}")


@router.post(
    "/stop/{session_id}",
    response_model=dict,
    summary="자동 매매 중지",
    description="세션을 중지합니다. 모든 포지션이 청산됩니다."
)
async def stop_auto_trading(
    session_id: str,
    use_case: StopAutoTradingUseCase = Depends(get_stop_auto_trading_use_case)
) -> dict:
    """
    자동 매매 중지

    ### 예시
    ```bash
    curl -X POST "http://localhost:8000/api/auto-trading/stop/sess-12345"
    ```

    ### 응답
    ```json
    {
      "session_id": "sess-12345",
      "status": "stopped",
      "total_trades": 5,
      "total_profit": 125000,
      "total_loss": -15000,
      "roi": 11.0,
      "message": "자동 매매 중지됨"
    }
    ```
    """
    try:
        result = use_case.execute(session_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"중지 중 오류: {str(e)}")


@router.get(
    "/sessions",
    response_model=AutoTradingSessionListResponseSchema,
    summary="모든 자동 매매 세션 조회",
    description="현재 실행 중인 모든 자동 매매 세션 목록을 조회합니다."
)
async def get_all_auto_trading_sessions() -> AutoTradingSessionListResponseSchema:
    """
    모든 자동 매매 세션 조회

    ### 예시
    ```bash
    curl "http://localhost:8000/api/auto-trading/sessions"
    ```

    ### 응답
    ```json
    {
      "sessions": [
        {
          "session_id": "sess-12345",
          "name": "나의 첫 자동 매매",
          "status": "running",
          "total_trades": 5,
          "total_profit": 125000,
          "roi": 11.0
        }
      ],
      "total": 1
    }
    ```
    """
    try:
        container = get_di_container()
        manager = container.get("auto_trading_manager")

        sessions = manager.list_sessions()
        sessions_list = [
            {
                "session_id": session.id,
                "name": session.config.name,
                "status": session.status.value,
                "total_trades": session.total_trades,
                "total_profit": session.total_profit,
                "total_loss": session.total_loss,
                "roi": session.get_roi(),
                "active_positions": len(session.active_positions)
            }
            for session in sessions
        ]

        return AutoTradingSessionListResponseSchema(
            sessions=sessions_list,
            total=len(sessions_list)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"세션 조회 중 오류: {str(e)}")
