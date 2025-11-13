"""Buy Order Use Case

매수 주문 실행 유스케이스
"""

from src.application.dto.trading_dto import CreateBuyOrderDTO, OrderDTO
from src.domain.services.trading_service import TradingService
from src.domain.models.trading import OrderSide, OrderStatus


class BuyOrderUseCase:
    """매수 주문 유스케이스"""

    def __init__(self, trading_service: TradingService, market_provider):
        """
        Args:
            trading_service: 거래 서비스 (도메인)
            market_provider: 시장 데이터 제공자
        """
        self.trading_service = trading_service
        self.market_provider = market_provider

    def execute(self, request: CreateBuyOrderDTO) -> OrderDTO:
        """매수 주문 실행

        Args:
            request: 매수 주문 요청

        Returns:
            OrderDTO: 생성된 주문

        Raises:
            ValueError: 유효하지 않은 요청
            Exception: 거래 실행 중 오류
        """
        # 1. 입력 검증
        self._validate_request(request)

        # 2. 현재 가격 조회
        try:
            current_price = self.market_provider.get_current_price(request.ticker)
        except Exception as e:
            raise Exception(f"Failed to get current price for {request.ticker}: {e}")

        # 3. 거래 서비스로 매수 주문 실행
        try:
            order = self.trading_service.execute_buy_order(
                ticker=request.ticker,
                amount=request.amount,
                price=current_price,
                strategy_name=request.strategy_name
            )
        except Exception as e:
            raise Exception(f"Failed to execute buy order: {e}")

        # 4. DTO로 변환
        return self._map_order_to_dto(order)

    @staticmethod
    def _validate_request(request: CreateBuyOrderDTO):
        """요청 검증"""
        if not request.ticker:
            raise ValueError("Ticker is required")

        if request.amount <= 0:
            raise ValueError("Amount must be positive")

        # 최소 매수 금액 (예: 5,000원)
        if request.amount < 5000:
            raise ValueError("Amount must be at least 5,000 KRW")

        # 최대 매수 금액 (예: 1,000,000원)
        if request.amount > 1000000:
            raise ValueError("Amount must not exceed 1,000,000 KRW")

    @staticmethod
    def _map_order_to_dto(order) -> OrderDTO:
        """도메인 모델을 DTO로 변환"""
        return OrderDTO(
            id=order.id,
            ticker=order.ticker,
            side=order.side.value,
            price=order.price,
            quantity=order.quantity,
            amount=order.amount,
            status=order.status.value,
            strategy_name=order.strategy_name,
            timestamp=order.timestamp,
            executed_at=order.executed_at
        )
