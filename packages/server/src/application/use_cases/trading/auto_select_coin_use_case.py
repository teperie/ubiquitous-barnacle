"""Auto Select Coin Use Case

시장 분석을 통해 최적의 코인을 자동으로 선택하는 유스케이스
"""

from typing import List, Optional
from src.application.dto.trading_dto import OrderDTO, CreateBuyOrderDTO
from src.domain.services.market_analyzer import MarketAnalyzer, CoinRanking
from src.domain.services.trading_service import TradingService


class AutoSelectCoinUseCaseRequest:
    """자동 코인 선택 요청"""

    def __init__(
        self,
        strategy_type: str = "scalping",  # scalping, swing, safe
        amount: float = 10000,
        limit: int = 5,
        min_score: float = 60.0
    ):
        self.strategy_type = strategy_type
        self.amount = amount
        self.limit = limit
        self.min_score = min_score


class AutoSelectCoinResult:
    """자동 코인 선택 결과"""

    def __init__(
        self,
        selected_coin: str,
        ranking: CoinRanking,
        order: Optional[OrderDTO] = None,
        reason: str = ""
    ):
        self.selected_coin = selected_coin
        self.ranking = ranking
        self.order = order
        self.reason = reason

    def to_dict(self):
        return {
            "selected_coin": self.selected_coin,
            "rank": self.ranking.rank,
            "confidence": self.ranking.confidence,
            "strategy_type": self.ranking.strategy_type,
            "reason": self.ranking.reason,
            "metrics": {
                "rsi": self.ranking.metrics.rsi,
                "momentum_score": self.ranking.metrics.momentum_score,
                "safety_score": self.ranking.metrics.safety_score,
                "opportunity_score": self.ranking.metrics.opportunity_score,
                "trend": self.ranking.metrics.trend.value,
                "volatility": self.ranking.metrics.volatility.value,
                "change_rate_24h": self.ranking.metrics.change_rate_24h,
            },
            "order": self.order.dict() if self.order else None
        }


class AutoSelectCoinUseCase:
    """자동 코인 선택 및 매매 유스케이스"""

    def __init__(
        self,
        market_analyzer: MarketAnalyzer,
        trading_service: TradingService,
        market_provider
    ):
        """
        Args:
            market_analyzer: 시장 분석 엔진
            trading_service: 거래 서비스
            market_provider: 시장 데이터 제공자
        """
        self.market_analyzer = market_analyzer
        self.trading_service = trading_service
        self.market_provider = market_provider

    def execute(self, request: AutoSelectCoinUseCaseRequest) -> AutoSelectCoinResult:
        """자동 코인 선택 및 매매 실행

        Args:
            request: 요청

        Returns:
            AutoSelectCoinResult: 결과

        Raises:
            ValueError: 유효하지 않은 요청
            Exception: 분석 또는 거래 중 오류
        """
        # 1. 입력 검증
        self._validate_request(request)

        # 2. 최적의 코인 선택
        best_coin_ranking = self._select_best_coin(request)

        if not best_coin_ranking:
            raise ValueError(
                f"No suitable coins found for {request.strategy_type} strategy"
            )

        # 3. 매매 실행 (선택사항)
        order_dto = None
        try:
            order = self.trading_service.execute_buy_order(
                ticker=best_coin_ranking.ticker,
                amount=request.amount,
                price=best_coin_ranking.metrics.current_price,
                strategy_name=f"auto_{request.strategy_type}"
            )
            order_dto = self._map_order_to_dto(order)
        except Exception as e:
            # 매매 실패해도 선택된 코인 정보는 반환
            pass

        # 4. 결과 반환
        result = AutoSelectCoinResult(
            selected_coin=best_coin_ranking.ticker,
            ranking=best_coin_ranking,
            order=order_dto,
            reason=f"자동 선택: {request.strategy_type} 전략에 최적 "
                   f"({best_coin_ranking.reason})"
        )

        return result

    def get_top_candidates(
        self,
        request: AutoSelectCoinUseCaseRequest
    ) -> List[CoinRanking]:
        """상위 후보 코인 조회

        Args:
            request: 요청

        Returns:
            CoinRanking 리스트
        """
        # 1. 입력 검증
        self._validate_request(request)

        # 2. 전략에 따라 상위 코인 조회
        if request.strategy_type == "scalping" or request.strategy_type == "ultra_fast_scalping":
            return self.market_analyzer.get_best_coins_for_scalping(
                limit=request.limit
            )
        elif request.strategy_type == "swing":
            return self.market_analyzer.get_best_coins_for_swing(
                limit=request.limit
            )
        elif request.strategy_type == "safe":
            return self.market_analyzer.get_best_coins_for_safe_trading(
                limit=request.limit
            )
        else:
            raise ValueError(f"Unknown strategy type: {request.strategy_type}")

    def _select_best_coin(
        self,
        request: AutoSelectCoinUseCaseRequest
    ) -> Optional[CoinRanking]:
        """최적의 코인 선택

        Args:
            request: 요청

        Returns:
            선택된 코인 순위, 없으면 None
        """
        candidates = self.get_top_candidates(request)

        # 신뢰도 필터링
        for ranking in candidates:
            if ranking.confidence >= request.min_score:
                return ranking

        # 신뢰도 조건을 만족하는 코인이 없으면 최고점인 코인 반환
        return candidates[0] if candidates else None

    @staticmethod
    def _validate_request(request: AutoSelectCoinUseCaseRequest):
        """요청 검증"""
        if request.strategy_type not in ["scalping", "swing", "safe", "ultra_fast_scalping"]:
            raise ValueError(
                f"Invalid strategy type: {request.strategy_type}. "
                "Must be one of: scalping, swing, safe, ultra_fast_scalping"
            )

        if request.amount <= 0:
            raise ValueError("Amount must be positive")

        if request.amount < 5000:
            raise ValueError("Amount must be at least 5,000 KRW")

        if request.amount > 1000000:
            raise ValueError("Amount must not exceed 1,000,000 KRW")

        if request.limit <= 0:
            raise ValueError("Limit must be positive")

        if not (0 <= request.min_score <= 100):
            raise ValueError("Min score must be between 0 and 100")

    @staticmethod
    def _map_order_to_dto(order) -> OrderDTO:
        """도메인 모델을 DTO로 변환"""
        from src.application.dto.trading_dto import OrderSideDTO, OrderStatusDTO

        return OrderDTO(
            id=order.id,
            ticker=order.ticker,
            side=OrderSideDTO(order.side.value),
            price=order.price,
            quantity=order.quantity,
            amount=order.amount,
            status=OrderStatusDTO(order.status.value),
            strategy_name=order.strategy_name,
            timestamp=order.timestamp,
            executed_at=order.executed_at
        )
