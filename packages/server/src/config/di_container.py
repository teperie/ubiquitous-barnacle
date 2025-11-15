"""Dependency Injection Container

의존성 주입 컨테이너
모든 서비스와 저장소의 생명주기 관리
"""

from typing import Optional
from src.domain.services.trading_service import TradingService
from src.domain.services.market_analyzer import MarketAnalyzer
from src.domain.services.auto_trading_manager import AutoTradingManager
from src.application.use_cases.trading.buy_order_use_case import BuyOrderUseCase
from src.application.use_cases.auto_trading.start_auto_trading_use_case import (
    StartAutoTradingUseCase,
    StopAutoTradingUseCase,
    PauseAutoTradingUseCase,
    ResumeAutoTradingUseCase,
    GetAutoTradingStatusUseCase
)


class DIContainer:
    """의존성 주입 컨테이너"""

    def __init__(self):
        """컨테이너 초기화"""
        self._singletons = {}
        self._factories = {}

    def register_singleton(self, key: str, instance):
        """싱글톤으로 등록 (애플리케이션 전체에서 하나의 인스턴스만 사용)

        Args:
            key: 등록 키
            instance: 싱글톤 인스턴스
        """
        self._singletons[key] = instance

    def register_factory(self, key: str, factory_func):
        """팩토리 함수로 등록 (매번 새로운 인스턴스 생성)

        Args:
            key: 등록 키
            factory_func: 인스턴스 생성 함수
        """
        self._factories[key] = factory_func

    def get(self, key: str):
        """등록된 서비스 또는 저장소 조회

        Args:
            key: 조회 키

        Returns:
            등록된 인스턴스

        Raises:
            KeyError: 등록되지 않은 키
        """
        # 싱글톤 먼저 확인
        if key in self._singletons:
            return self._singletons[key]

        # 팩토리 확인
        if key in self._factories:
            instance = self._factories[key]()
            # 팩토리는 매번 새로운 인스턴스를 반환하지만,
            # 필요에 따라 캐싱할 수 있음
            return instance

        raise KeyError(f"Service '{key}' not registered in DI container")

    def get_singleton(self, key: str):
        """싱글톤 조회"""
        if key not in self._singletons:
            raise KeyError(f"Singleton '{key}' not registered")
        return self._singletons[key]

    def is_registered(self, key: str) -> bool:
        """등록 여부 확인"""
        return key in self._singletons or key in self._factories

    def clear(self):
        """컨테이너 초기화"""
        self._singletons.clear()
        self._factories.clear()


# 글로벌 DI 컨테이너 인스턴스
_container: Optional[DIContainer] = None


def get_di_container() -> DIContainer:
    """글로벌 DI 컨테이너 조회"""
    global _container
    if _container is None:
        _container = DIContainer()
    return _container


def setup_di_container(
    db_session,
    trade_repository=None,
    position_repository=None,
    market_provider=None,
    notification_service=None
) -> DIContainer:
    """DI 컨테이너 설정

    Args:
        db_session: 데이터베이스 세션
        trade_repository: 거래 저장소 (선택)
        position_repository: 포지션 저장소 (선택)
        market_provider: 시장 데이터 제공자 (선택)
        notification_service: 알림 서비스 (선택)

    Returns:
        구성된 DI 컨테이너
    """
    container = get_di_container()

    # 인프라 계층 등록 (싱글톤)
    container.register_singleton("db_session", db_session)

    # 저장소 초기화 - 제공되지 않으면 기본 구현 사용
    if trade_repository is None:
        from src.infrastructure.repositories.trade_repository_impl import TradeRepositoryImpl
        trade_repository = TradeRepositoryImpl(db_session)

    if position_repository is None:
        from src.infrastructure.repositories.trade_repository_impl import PositionRepositoryImpl
        position_repository = PositionRepositoryImpl(db_session)

    container.register_singleton("trade_repository", trade_repository)
    container.register_singleton("position_repository", position_repository)
    container.register_singleton("market_provider", market_provider)
    container.register_singleton("notification_service", notification_service)

    # 도메인 서비스 등록 (싱글톤)
    def create_trading_service():
        return TradingService(
            trade_repo=container.get("trade_repository"),
            position_repo=container.get("position_repository")
        )

    container.register_factory("trading_service", create_trading_service)

    # 시장 분석 서비스 등록 (싱글톤)
    def create_market_analyzer():
        return MarketAnalyzer()

    container.register_factory("market_analyzer", create_market_analyzer)

    # 자동 매매 매니저 등록 (싱글톤)
    def create_auto_trading_manager():
        try:
            from backend.api.upbit_client import get_upbit_client
            upbit_client = get_upbit_client()
        except Exception as e:
            print(f"Warning: Failed to initialize UpbitClient: {e}. Using None.")
            upbit_client = None

        return AutoTradingManager(
            market_analyzer=container.get("market_analyzer"),
            trading_service=container.get("trading_service"),
            upbit_client=upbit_client
        )

    container.register_singleton("auto_trading_manager", create_auto_trading_manager())

    # Use Cases 등록 (팩토리)
    def create_buy_order_use_case():
        return BuyOrderUseCase(
            trading_service=container.get("trading_service"),
            market_provider=container.get("market_provider")
        )

    container.register_factory("buy_order_use_case", create_buy_order_use_case)

    # 자동 매매 Use Cases 등록 (팩토리)
    def create_start_auto_trading_use_case():
        return StartAutoTradingUseCase(
            manager=container.get("auto_trading_manager")
        )

    def create_stop_auto_trading_use_case():
        return StopAutoTradingUseCase(
            manager=container.get("auto_trading_manager")
        )

    def create_pause_auto_trading_use_case():
        return PauseAutoTradingUseCase(
            manager=container.get("auto_trading_manager")
        )

    def create_resume_auto_trading_use_case():
        return ResumeAutoTradingUseCase(
            manager=container.get("auto_trading_manager")
        )

    def create_get_auto_trading_status_use_case():
        return GetAutoTradingStatusUseCase(
            manager=container.get("auto_trading_manager")
        )

    container.register_factory("start_auto_trading_use_case", create_start_auto_trading_use_case)
    container.register_factory("stop_auto_trading_use_case", create_stop_auto_trading_use_case)
    container.register_factory("pause_auto_trading_use_case", create_pause_auto_trading_use_case)
    container.register_factory("resume_auto_trading_use_case", create_resume_auto_trading_use_case)
    container.register_factory("get_auto_trading_status_use_case", create_get_auto_trading_status_use_case)

    return container


class ServiceProvider:
    """서비스 공급자 (Dependency Injection 헬퍼)"""

    def __init__(self, container: DIContainer):
        """
        Args:
            container: DI 컨테이너
        """
        self.container = container

    def get_trading_service(self) -> TradingService:
        """거래 서비스 조회"""
        return self.container.get("trading_service")

    def get_buy_order_use_case(self) -> BuyOrderUseCase:
        """매수 주문 use case 조회"""
        return self.container.get("buy_order_use_case")

    def get_trade_repository(self):
        """거래 저장소 조회"""
        return self.container.get("trade_repository")

    def get_position_repository(self):
        """포지션 저장소 조회"""
        return self.container.get("position_repository")

    def get_market_provider(self):
        """시장 데이터 제공자 조회"""
        return self.container.get("market_provider")

    def get_notification_service(self):
        """알림 서비스 조회"""
        return self.container.get("notification_service")

    def get_auto_trading_manager(self):
        """자동 매매 매니저 조회"""
        return self.container.get("auto_trading_manager")

    def get_start_auto_trading_use_case(self) -> StartAutoTradingUseCase:
        """자동 매매 시작 use case 조회"""
        return self.container.get("start_auto_trading_use_case")

    def get_stop_auto_trading_use_case(self) -> StopAutoTradingUseCase:
        """자동 매매 중지 use case 조회"""
        return self.container.get("stop_auto_trading_use_case")

    def get_pause_auto_trading_use_case(self) -> PauseAutoTradingUseCase:
        """자동 매매 일시중지 use case 조회"""
        return self.container.get("pause_auto_trading_use_case")

    def get_resume_auto_trading_use_case(self) -> ResumeAutoTradingUseCase:
        """자동 매매 재개 use case 조회"""
        return self.container.get("resume_auto_trading_use_case")

    def get_get_auto_trading_status_use_case(self) -> GetAutoTradingStatusUseCase:
        """자동 매매 상태 조회 use case 조회"""
        return self.container.get("get_auto_trading_status_use_case")


def create_service_provider(container: DIContainer) -> ServiceProvider:
    """서비스 공급자 생성

    Args:
        container: DI 컨테이너

    Returns:
        ServiceProvider 인스턴스
    """
    return ServiceProvider(container)
