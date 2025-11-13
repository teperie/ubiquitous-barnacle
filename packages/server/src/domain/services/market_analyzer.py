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
        """트렌드 판정"""
        if len(price_history) < 10:
            return TrendType.NEUTRAL

        closes = [p["close"] for p in price_history[-10:]]
        recent_high = max(closes[-5:])
        recent_low = min(closes[-5:])
        sma_20 = sum(closes) / len(closes)

        current = closes[-1]

        # RSI와 가격으로 트렌드 판단
        if current > sma_20 and rsi > 60:
            return TrendType.STRONG_UPTREND
        elif current > sma_20 and rsi > 50:
            return TrendType.UPTREND
        elif current < sma_20 and rsi < 40:
            return TrendType.STRONG_DOWNTREND
        elif current < sma_20 and rsi < 50:
            return TrendType.DOWNTREND
        else:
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
        """모멘텀 점수 계산 (0-100)"""
        # 1시간 변화율 점수 (-5~5% → 0~100)
        change_score = max(0, min(100, (change_rate_1h + 5) / 0.1))

        # RSI 점수 (30~70 → 0~100)
        rsi_score = max(0, min(100, (rsi - 30) / 0.4))

        # MACD 점수 (양수면 점수 높음)
        macd_score = 50 + min(50, abs(macd) * 100)

        # 거래량 점수 (1.5배 이상이면 높음)
        volume_score = min(100, volume_ratio * 50)

        # 가중 평균
        momentum = (
            change_score * 0.3 +
            rsi_score * 0.3 +
            macd_score * 0.2 +
            volume_score * 0.2
        )

        return max(0, min(100, momentum))

    @staticmethod
    def _calculate_safety_score(
        volatility: Volatility,
        trend: TrendType,
        rsi: float
    ) -> float:
        """안전도 점수 계산 (0-100)"""
        # 변동성 점수 (낮을수록 높음)
        volatility_scores = {
            Volatility.LOW: 100,
            Volatility.MODERATE: 75,
            Volatility.HIGH: 50,
            Volatility.VERY_HIGH: 25
        }
        vol_score = volatility_scores.get(volatility, 50)

        # 트렌드 점수 (안정적일수록 높음)
        trend_scores = {
            TrendType.STRONG_UPTREND: 80,
            TrendType.UPTREND: 70,
            TrendType.NEUTRAL: 60,
            TrendType.DOWNTREND: 40,
            TrendType.STRONG_DOWNTREND: 20
        }
        trend_score = trend_scores.get(trend, 50)

        # RSI 점수 (30~70이 안전)
        if 30 <= rsi <= 70:
            rsi_score = 100
        elif 20 <= rsi or rsi <= 80:
            rsi_score = 75
        else:
            rsi_score = 50

        safety = (vol_score * 0.3 + trend_score * 0.4 + rsi_score * 0.3)
        return max(0, min(100, safety))

    @staticmethod
    def _calculate_opportunity_score(
        change_rate_24h: float,
        volatility: Volatility,
        bollinger_position: float
    ) -> float:
        """기회도 점수 계산 (0-100)"""
        # 변화율 점수 (큰 변동일수록 높음)
        change_score = min(100, abs(change_rate_24h) * 5)

        # 변동성 점수 (적절한 변동성이 높음)
        volatility_scores = {
            Volatility.LOW: 30,
            Volatility.MODERATE: 100,
            Volatility.HIGH: 80,
            Volatility.VERY_HIGH: 40
        }
        vol_score = volatility_scores.get(volatility, 50)

        # 볼린저 밴드 점수 (극단에 있을수록 높음)
        bb_score = 100 - (abs(bollinger_position - 0.5) * 100)

        opportunity = (change_score * 0.4 + vol_score * 0.3 + bb_score * 0.3)
        return max(0, min(100, opportunity))
