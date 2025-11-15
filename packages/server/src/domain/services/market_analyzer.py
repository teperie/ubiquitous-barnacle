"""Market Analyzer Service

시장 분석을 통해 최적의 매매 코인을 선택하는 서비스
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class TrendType(Enum):
    """트렌드 타입"""
    STRONG_UPTREND = "strong_uptrend"      # 강한 상승
    UPTREND = "uptrend"                    # 상승
    NEUTRAL = "neutral"                    # 횡보
    DOWNTREND = "downtrend"                # 하강
    STRONG_DOWNTREND = "strong_downtrend"  # 강한 하강


class Volatility(Enum):
    """변동성 수준"""
    LOW = "low"              # 낮음 (안정적)
    MODERATE = "moderate"    # 중간
    HIGH = "high"           # 높음
    VERY_HIGH = "very_high" # 매우 높음


@dataclass
class CoinMetrics:
    """코인 메트릭"""
    ticker: str
    current_price: float
    change_rate_24h: float          # 24시간 변화율
    change_rate_1h: float           # 1시간 변화율
    volatility: Volatility          # 변동성
    trend: TrendType                # 트렌드
    rsi: float                      # RSI (0-100)
    macd: float                     # MACD
    bollinger_position: float       # 볼린저 밴드 위치 (0-1)
    trading_volume: float           # 거래량
    volume_average: float           # 거래량 평균
    market_cap_rank: Optional[int]  # 시가총액 순위
    momentum_score: float           # 모멘텀 점수 (0-100)
    safety_score: float             # 안전도 점수 (0-100)
    opportunity_score: float        # 기회도 점수 (0-100)
    analyzed_at: datetime = field(default_factory=datetime.utcnow)

    def is_good_for_scalping(self, min_momentum: float = 70.0) -> bool:
        """스캘핑에 적합한지 확인"""
        return (
            self.momentum_score >= min_momentum and
            self.trend in [TrendType.UPTREND, TrendType.STRONG_UPTREND] and
            self.volatility in [Volatility.MODERATE, Volatility.HIGH]
        )

    def is_good_for_swing(self, min_opportunity: float = 60.0) -> bool:
        """스윙 트레이딩에 적합한지 확인"""
        return (
            self.opportunity_score >= min_opportunity and
            abs(self.change_rate_24h) > 2.0
        )

    def is_good_for_safe_trading(self, min_safety: float = 70.0) -> bool:
        """안전한 매매에 적합한지 확인"""
        return (
            self.safety_score >= min_safety and
            self.volatility in [Volatility.LOW, Volatility.MODERATE]
        )

    def get_overall_score(self) -> float:
        """전체 점수 계산 (0-100)"""
        return (
            self.momentum_score * 0.4 +
            self.opportunity_score * 0.3 +
            self.safety_score * 0.3
        )


@dataclass
class CoinRanking:
    """코인 순위"""
    rank: int
    ticker: str
    metrics: CoinMetrics
    reason: str                   # 순위 이유
    strategy_type: str           # 추천 전략 (scalping, swing, safe)
    confidence: float            # 신뢰도 (0-100)


class MarketAnalyzer:
    """시장 분석 엔진"""

    def __init__(self, top_n: int = 100):
        """
        Args:
            top_n: 분석할 상위 N개 코인
        """
        self.top_n = top_n
        self.analyzed_coins: Dict[str, CoinMetrics] = {}

    def analyze_coin(
        self,
        ticker: str,
        current_price: float,
        price_history: List[Dict[str, Any]],
        trading_data: Dict[str, Any]
    ) -> CoinMetrics:
        """코인 분석

        Args:
            ticker: 코인 심볼
            current_price: 현재가
            price_history: 가격 이력 (open, high, low, close, volume)
            trading_data: 거래 데이터

        Returns:
            CoinMetrics: 분석 결과
        """
        if not price_history or len(price_history) < 2:
            raise ValueError(f"Insufficient price history for {ticker}")

        # 1. 기본 지표 계산
        change_rate_24h = self._calculate_change_rate(price_history, 24)
        change_rate_1h = self._calculate_change_rate(price_history, 1)

        # 2. 기술적 지표 계산
        rsi = self._calculate_rsi(price_history)
        macd = self._calculate_macd(price_history)
        bollinger_position = self._calculate_bollinger_position(price_history, current_price)

        # 3. 변동성 계산
        volatility = self._calculate_volatility(price_history)

        # 4. 트렌드 판단
        trend = self._determine_trend(price_history, rsi)

        # 5. 거래량 분석
        volume_ratio = self._analyze_volume(trading_data)

        # 6. 점수 계산
        momentum_score = self._calculate_momentum_score(
            change_rate_1h, rsi, macd, volume_ratio
        )
        safety_score = self._calculate_safety_score(
            volatility, trend, rsi
        )
        opportunity_score = self._calculate_opportunity_score(
            change_rate_24h, volatility, bollinger_position
        )

        # 메트릭 생성
        metrics = CoinMetrics(
            ticker=ticker,
            current_price=current_price,
            change_rate_24h=change_rate_24h,
            change_rate_1h=change_rate_1h,
            volatility=volatility,
            trend=trend,
            rsi=rsi,
            macd=macd,
            bollinger_position=bollinger_position,
            trading_volume=trading_data.get("volume", 0),
            volume_average=trading_data.get("volume_average", 0),
            market_cap_rank=trading_data.get("market_cap_rank"),
            momentum_score=momentum_score,
            safety_score=safety_score,
            opportunity_score=opportunity_score
        )

        self.analyzed_coins[ticker] = metrics
        return metrics

    def get_best_coins_for_scalping(
        self,
        min_momentum: float = 70.0,
        limit: int = 5
    ) -> List[CoinRanking]:
        """스캘핑에 최적의 코인 순위

        Args:
            min_momentum: 최소 모멘텀 점수
            limit: 반환할 코인 수

        Returns:
            CoinRanking 리스트
        """
        candidates = []

        for ticker, metrics in self.analyzed_coins.items():
            if metrics.is_good_for_scalping(min_momentum):
                score = metrics.get_overall_score()
                candidates.append((ticker, metrics, score))

        # 점수로 정렬
        candidates.sort(key=lambda x: x[2], reverse=True)

        rankings = []
        for rank, (ticker, metrics, score) in enumerate(candidates[:limit], 1):
            ranking = CoinRanking(
                rank=rank,
                ticker=ticker,
                metrics=metrics,
                reason=f"강한 모멘텀 ({metrics.momentum_score:.1f}), "
                       f"상승 트렌드, 적절한 변동성",
                strategy_type="scalping",
                confidence=score
            )
            rankings.append(ranking)

        return rankings

    def get_best_coins_for_swing(
        self,
        min_opportunity: float = 60.0,
        limit: int = 5
    ) -> List[CoinRanking]:
        """스윙 트레이딩에 최적의 코인 순위

        Args:
            min_opportunity: 최소 기회도 점수
            limit: 반환할 코인 수

        Returns:
            CoinRanking 리스트
        """
        candidates = []

        for ticker, metrics in self.analyzed_coins.items():
            if metrics.is_good_for_swing(min_opportunity):
                score = metrics.get_overall_score()
                candidates.append((ticker, metrics, score))

        # 점수로 정렬
        candidates.sort(key=lambda x: x[2], reverse=True)

        rankings = []
        for rank, (ticker, metrics, score) in enumerate(candidates[:limit], 1):
            ranking = CoinRanking(
                rank=rank,
                ticker=ticker,
                metrics=metrics,
                reason=f"높은 기회도 ({metrics.opportunity_score:.1f}), "
                       f"큰 가격 변동 ({abs(metrics.change_rate_24h):.2f}%)",
                strategy_type="swing",
                confidence=score
            )
            rankings.append(ranking)

        return rankings

    def get_best_coins_for_safe_trading(
        self,
        min_safety: float = 70.0,
        limit: int = 5
    ) -> List[CoinRanking]:
        """안전한 매매에 최적의 코인 순위

        Args:
            min_safety: 최소 안전도 점수
            limit: 반환할 코인 수

        Returns:
            CoinRanking 리스트
        """
        candidates = []

        for ticker, metrics in self.analyzed_coins.items():
            if metrics.is_good_for_safe_trading(min_safety):
                score = metrics.get_overall_score()
                candidates.append((ticker, metrics, score))

        # 점수로 정렬
        candidates.sort(key=lambda x: x[2], reverse=True)

        rankings = []
        for rank, (ticker, metrics, score) in enumerate(candidates[:limit], 1):
            ranking = CoinRanking(
                rank=rank,
                ticker=ticker,
                metrics=metrics,
                reason=f"높은 안전도 ({metrics.safety_score:.1f}), "
                       f"낮은 변동성, 안정적 트렌드",
                strategy_type="safe",
                confidence=score
            )
            rankings.append(ranking)

        return rankings

    # ============= 기술적 지표 계산 =============

    @staticmethod
    def _calculate_change_rate(price_history: List[Dict], hours: int) -> float:
        """변화율 계산 (%)"""
        if len(price_history) < hours:
            return 0.0

        current = price_history[-1]["close"]
        past = price_history[-hours]["close"] if hours <= len(price_history) else price_history[0]["close"]

        return ((current - past) / past) * 100 if past != 0 else 0.0

    @staticmethod
    def _calculate_rsi(price_history: List[Dict], period: int = 14) -> float:
        """RSI 계산"""
        if len(price_history) < period + 1:
            return 50.0

        closes = [p["close"] for p in price_history]
        deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]

        gains = [d if d > 0 else 0 for d in deltas[-period:]]
        losses = [-d if d < 0 else 0 for d in deltas[-period:]]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100.0 if avg_gain > 0 else 50.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return max(0, min(100, rsi))

    @staticmethod
    def _calculate_macd(price_history: List[Dict]) -> float:
        """MACD 계산 (MACD - Signal)"""
        if len(price_history) < 26:
            return 0.0

        closes = [p["close"] for p in price_history]

        # EMA 12
        ema_12 = MarketAnalyzer._calculate_ema(closes, 12)
        # EMA 26
        ema_26 = MarketAnalyzer._calculate_ema(closes, 26)

        macd = ema_12 - ema_26
        return macd

    @staticmethod
    def _calculate_ema(values: List[float], period: int) -> float:
        """EMA 계산"""
        if not values:
            return 0.0

        multiplier = 2 / (period + 1)
        ema = sum(values[:period]) / period

        for value in values[period:]:
            ema = (value - ema) * multiplier + ema

        return ema

    @staticmethod
    def _calculate_bollinger_position(
        price_history: List[Dict],
        current_price: float,
        period: int = 20
    ) -> float:
        """볼린저 밴드 위치 계산 (0: 하단, 0.5: 중앙, 1: 상단)"""
        if len(price_history) < period:
            return 0.5

        closes = [p["close"] for p in price_history[-period:]]

        sma = sum(closes) / period
        std = (sum((x - sma) ** 2 for x in closes) / period) ** 0.5

        if std == 0:
            return 0.5

        upper_band = sma + (std * 2)
        lower_band = sma - (std * 2)

        position = (current_price - lower_band) / (upper_band - lower_band)
        return max(0, min(1, position))

    @staticmethod
    def _calculate_volatility(price_history: List[Dict]) -> Volatility:
        """변동성 계산"""
        if len(price_history) < 20:
            return Volatility.MODERATE

        closes = [p["close"] for p in price_history[-20:]]
        returns = [
            (closes[i] - closes[i-1]) / closes[i-1]
            for i in range(1, len(closes))
        ]

        volatility = (sum(r ** 2 for r in returns) / len(returns)) ** 0.5

        if volatility < 0.01:
            return Volatility.LOW
        elif volatility < 0.03:
            return Volatility.MODERATE
        elif volatility < 0.06:
            return Volatility.HIGH
        else:
            return Volatility.VERY_HIGH

    @staticmethod
    def _determine_trend(price_history: List[Dict], rsi: float) -> TrendType:
        """트렌드 판정 (SMA + RSI + 최고가/최저가 활용)"""
        if len(price_history) < 10:
            return TrendType.NEUTRAL

        closes = [p["close"] for p in price_history[-10:]]
        recent_high = max(closes[-5:])  # 최근 5일 최고가
        recent_low = min(closes[-5:])   # 최근 5일 최저가
        sma_20 = sum(closes) / len(closes)

        current = closes[-1]

        # 현재가가 최근 최고가에 가까운지 확인 (상승 모멘텀)
        high_range = recent_high - recent_low
        price_position = (current - recent_low) / high_range if high_range > 0 else 0.5

        # RSI와 가격으로 트렌드 판단 (최고가/최저가 활용)
        if current > sma_20 and rsi > 60 and price_position > 0.7:
            # 강한 상승: SMA 위, RSI 강함, 최고가 근처
            return TrendType.STRONG_UPTREND
        elif current > sma_20 and rsi > 50:
            # 상승: SMA 위, RSI 양호
            return TrendType.UPTREND
        elif current < sma_20 and rsi < 40 and price_position < 0.3:
            # 강한 하강: SMA 아래, RSI 약함, 최저가 근처
            return TrendType.STRONG_DOWNTREND
        elif current < sma_20 and rsi < 50:
            # 하강: SMA 아래, RSI 약함
            return TrendType.DOWNTREND
        else:
            # 중립: 방향성 불명확
            return TrendType.NEUTRAL

    @staticmethod
    def _analyze_volume(trading_data: Dict[str, Any]) -> float:
        """거래량 분석 (거래량 / 평균거래량)"""
        volume = trading_data.get("volume", 0)
        volume_average = trading_data.get("volume_average", 1)

        if volume_average == 0:
            return 1.0

        return volume / volume_average

    @staticmethod
    def _calculate_momentum_score(
        change_rate_1h: float,
        rsi: float,
        macd: float,
        volume_ratio: float
    ) -> float:
        """모멘텀 점수 계산 (0-100) - 더 정교한 가중치"""
        # 1시간 변화율 점수 (S-curve 적용)
        # 양수일 때: 0~5% → 50~100
        # 음수일 때: -5~0% → 0~50
        if change_rate_1h > 0:
            change_score = min(100, 50 + (change_rate_1h / 5) * 50)
        else:
            change_score = max(0, 50 + (change_rate_1h / 5) * 50)

        # RSI 점수 (40~70이 최적)
        # RSI < 30: 과매도 (오히려 기회)
        # RSI 30~40: 낮음 (20점)
        # RSI 40~70: 좋음 (70~100점)
        # RSI > 70: 과매수 (낮아짐)
        if rsi < 30:
            rsi_score = 50  # 과매도는 반등 기회
        elif rsi < 40:
            rsi_score = 40
        elif rsi <= 70:
            rsi_score = 50 + ((rsi - 40) / 30) * 50  # 40~70 → 50~100
        else:
            rsi_score = max(30, 100 - (rsi - 70) * 5)  # 70 이상 감소

        # MACD 점수 (더 정교한 계산)
        # MACD > 0: 상승 모멘텀 (30~100)
        # MACD < 0: 하강 모멘텀 (0~30)
        if macd > 0:
            macd_score = 30 + min(70, abs(macd) * 100)
        else:
            macd_score = max(0, 30 - abs(macd) * 100)

        # 거래량 점수 (더 세밀한 구간)
        # 1배: 0점, 1.5배: 75점, 2배 이상: 100점
        if volume_ratio < 1.0:
            volume_score = volume_ratio * 30  # 1배 미만은 낮음
        elif volume_ratio < 1.5:
            volume_score = 30 + ((volume_ratio - 1.0) / 0.5) * 45  # 30~75
        else:
            volume_score = min(100, 75 + (volume_ratio - 1.5) * 20)  # 75~100

        # 가중 평균 (모멘텀 60%, 거래량 40%)
        momentum = (
            change_score * 0.25 +
            rsi_score * 0.35 +
            macd_score * 0.25 +
            volume_score * 0.15
        )

        return max(0, min(100, momentum))

    @staticmethod
    def _calculate_safety_score(
        volatility: Volatility,
        trend: TrendType,
        rsi: float
    ) -> float:
        """안전도 점수 계산 (0-100) - 더 정교한 리스크 평가"""
        # 변동성 점수 (극값에서는 위험, 적절한 변동성이 안전)
        volatility_scores = {
            Volatility.LOW: 90,        # 너무 낮으면 거래량 부족 위험
            Volatility.MODERATE: 100,  # 최적
            Volatility.HIGH: 60,       # 위험 증가
            Volatility.VERY_HIGH: 20   # 매우 위험
        }
        vol_score = volatility_scores.get(volatility, 50)

        # 트렌드 점수 (상승 추세가 더 안전)
        # 강한 상승: 가장 안전
        # 상승: 안전
        # 중립: 중간
        # 하강: 위험
        # 강한 하강: 매우 위험
        trend_scores = {
            TrendType.STRONG_UPTREND: 95,
            TrendType.UPTREND: 80,
            TrendType.NEUTRAL: 50,
            TrendType.DOWNTREND: 25,
            TrendType.STRONG_DOWNTREND: 10
        }
        trend_score = trend_scores.get(trend, 50)

        # RSI 점수 (더 세분화된 평가)
        # RSI < 20: 극도의 과매도 (위험)
        # RSI 20~30: 과매도 (반등 기회)
        # RSI 30~50: 저점권 (안전성 중간)
        # RSI 50~70: 최적 (가장 안전)
        # RSI 70~80: 과매수 (주의)
        # RSI > 80: 극도의 과매수 (위험)
        if rsi < 20:
            rsi_score = 20  # 극도의 과매도는 위험
        elif rsi < 30:
            rsi_score = 40  # 과매도
        elif rsi < 50:
            rsi_score = 70  # 저점
        elif rsi <= 70:
            rsi_score = 100  # 최적
        elif rsi < 80:
            rsi_score = 75  # 과매수 주의
        else:
            rsi_score = 30  # 극도의 과매수 위험

        # 가중 평균 (트렌드 50%, 변동성 30%, RSI 20%)
        # 트렌드의 방향성이 가장 중요
        safety = (
            trend_score * 0.5 +
            vol_score * 0.3 +
            rsi_score * 0.2
        )
        return max(0, min(100, safety))

    @staticmethod
    def _calculate_opportunity_score(
        change_rate_24h: float,
        volatility: Volatility,
        bollinger_position: float
    ) -> float:
        """기회도 점수 계산 (0-100) - 수익 기회 평가"""
        # 변화율 점수 (상승 기회 평가)
        # 양수 변화: 이미 상승했으므로 기회 낮음
        # 음수 변화: 반등 기회 높음
        if change_rate_24h < 0:
            # 하락: 반등 기회 (큰 하락일수록 높음)
            change_score = min(100, abs(change_rate_24h) * 10)
        else:
            # 상승: 추세 추종 기회 (작은 가중치)
            change_score = min(50, change_rate_24h * 10)

        # 변동성 점수 (적절한 변동성에서 수익 기회 높음)
        # LOW: 거래량 부족 (기회 낮음)
        # MODERATE: 최적 (기회 높음)
        # HIGH: 변동성 크지만 리스크도 큼 (기회 중간)
        # VERY_HIGH: 변동성 극심 (기회이나 위험)
        volatility_scores = {
            Volatility.LOW: 40,
            Volatility.MODERATE: 100,  # 최적
            Volatility.HIGH: 75,       # 좋음
            Volatility.VERY_HIGH: 55   # 기회이나 위험
        }
        vol_score = volatility_scores.get(volatility, 50)

        # 볼린저 밴드 점수 (평균 회귀 기회)
        # 0.1 이하: 하단 (상승 기회 높음) → 100점
        # 0.1~0.4: 하단권 (상승 기회) → 80점
        # 0.4~0.6: 중앙권 (기회 낮음) → 40점
        # 0.6~0.9: 상단권 (하락 기회) → 60점
        # 0.9 이상: 상단 (큰 하락 기회) → 90점
        if bollinger_position <= 0.1:
            bb_score = 100  # 극도의 저점
        elif bollinger_position <= 0.4:
            bb_score = 80 - (bollinger_position - 0.1) / 0.3 * 20  # 80~60
        elif bollinger_position <= 0.6:
            bb_score = 40  # 중앙 (기회 낮음)
        elif bollinger_position <= 0.9:
            bb_score = 40 + (bollinger_position - 0.6) / 0.3 * 50  # 40~90
        else:
            bb_score = 90  # 극도의 고점

        # 가중 평균 (변동성 50%, 볼린저밴드 35%, 변화율 15%)
        # 적절한 변동성과 극값 매매가 수익 기회
        opportunity = (
            vol_score * 0.5 +
            bb_score * 0.35 +
            change_score * 0.15
        )
        return max(0, min(100, opportunity))
