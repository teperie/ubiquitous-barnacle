"""
WebSocket Pattern Detector
Real-time entry signal detection for ultra-fast scalping
Detects Pattern A, B, C and filters forbidden patterns
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class EntryPattern(Enum):
    """진입 패턴"""
    PATTERN_A = "A"  # 5초 거래량 스파이크 + 매수 비율
    PATTERN_B = "B"  # 1분 거래량 + 조정 + 재상승
    PATTERN_C = "C"  # 급락 + 거래량 폭발 + V자 복구
    NONE = "NONE"


@dataclass
class PatternSignal:
    """패턴 신호"""
    ticker: str
    pattern: EntryPattern
    entry_price: float
    confidence: float  # 0.0 ~ 1.0
    reason: str
    indicators: Dict


class WebsocketPatternDetector:
    """웹소켓 기반 패턴 인식 엔진"""

    def __init__(self):
        # 설정
        self.pattern_a_volume_threshold = 2.5  # 2.5배 이상
        self.pattern_a_fill_ratio = 0.65  # 매수 비율 65% 이상 (150-200%)
        self.pattern_a_spread_max = 0.002  # 0.2% 이하
        self.pattern_a_price_surge = 0.01  # 1% 이상 상승

        self.pattern_b_adjustment = (-0.02, -0.01)  # -1% ~ -2% 조정
        self.pattern_b_retest_window = 40  # 20-40초

        self.pattern_c_drop = -0.05  # -5% 이상 급락
        self.pattern_c_volume = 2.0  # 200%+ 거래량
        self.pattern_c_recovery = 0.01  # 1% 이상 복구

        # 금지 패턴
        self.forbidden_spread = 0.003  # 0.3% 이상
        self.forbidden_pump = 0.30  # 30% 이상 급등
        self.forbidden_market_cap = 50_000_000  # 5천만 KRW 이하

    def detect_pattern_a(
        self,
        ticker: str,
        current_price: float,
        recent_ticks: List,  # 최근 5초 틱 데이터
        prev_avg_volume: float,
        spread: float,
        fill_ratio: float
    ) -> Optional[PatternSignal]:
        """
        Pattern A 감지: 5초 거래량 스파이크 + 매수 비율

        조건:
        - 거래량 2.5배 이상
        - 매수 비율 65% 이상 (150-200%)
        - 스프레드 0.2% 이하
        - 가격 상승 1% 이상
        """
        try:
            if not recent_ticks or len(recent_ticks) < 5:
                return None

            # 거래량 체크
            current_volume = sum(t.trade_volume for t in recent_ticks)
            volume_ratio = current_volume / prev_avg_volume if prev_avg_volume > 0 else 0

            if volume_ratio < self.pattern_a_volume_threshold:
                return None

            # 스프레드 체크
            if spread > self.pattern_a_spread_max:
                return None

            # 매수 비율 체크 (150% = 0.60, 200% = 0.67)
            if fill_ratio < self.pattern_a_fill_ratio:
                return None

            # 가격 상승 체크
            first_price = recent_ticks[0].trade_price
            price_surge = (current_price - first_price) / first_price if first_price > 0 else 0

            if price_surge < self.pattern_a_price_surge:
                return None

            # 신호 생성
            confidence = min(1.0, volume_ratio / 5.0)  # 5배 이상이면 1.0

            return PatternSignal(
                ticker=ticker,
                pattern=EntryPattern.PATTERN_A,
                entry_price=current_price,
                confidence=confidence,
                reason=f"Pattern A: Vol {volume_ratio:.1f}x | Fill {fill_ratio:.1%} | Price +{price_surge:.2%}",
                indicators={
                    "volume_ratio": volume_ratio,
                    "fill_ratio": fill_ratio,
                    "spread": spread,
                    "price_surge": price_surge,
                    "tick_count": len(recent_ticks)
                }
            )

        except Exception as e:
            logger.debug(f"[Pattern A] Error for {ticker}: {str(e)}")
            return None

    def detect_pattern_b(
        self,
        ticker: str,
        current_price: float,
        minute_high: float,
        minute_volume: float,
        prev_avg_volume: float,
        low_price: float,
        recent_volume: float
    ) -> Optional[PatternSignal]:
        """
        Pattern B 감지: 1분 거래량 + 조정 + 재상승

        조건:
        - 1분 거래량 2.5배 이상
        - 고가에서 1-2% 하락 조정
        - 재상승 시작 (현재가 >= 고가 * 0.995)
        - 최근 거래량 증가 중
        """
        try:
            # 1분 거래량 체크
            minute_volume_ratio = minute_volume / prev_avg_volume if prev_avg_volume > 0 else 0

            if minute_volume_ratio < self.pattern_a_volume_threshold:
                return None

            # 조정 깊이 체크
            adjustment = (minute_high - low_price) / minute_high if minute_high > 0 else 0

            if not (self.pattern_b_adjustment[0] <= -adjustment <= self.pattern_b_adjustment[1]):
                return None

            # 재상승 시작 체크 (고가의 99.5% 이상)
            retest_threshold = minute_high * 0.995

            if current_price < retest_threshold:
                return None

            # 최근 거래량 증가 체크
            if recent_volume < prev_avg_volume * 1.5:
                return None

            confidence = min(1.0, minute_volume_ratio / 5.0)

            return PatternSignal(
                ticker=ticker,
                pattern=EntryPattern.PATTERN_B,
                entry_price=current_price,
                confidence=confidence,
                reason=f"Pattern B: MinVol {minute_volume_ratio:.1f}x | Adjustment {adjustment:.2%} | Retest +{(current_price/retest_threshold - 1):.2%}",
                indicators={
                    "minute_volume_ratio": minute_volume_ratio,
                    "adjustment": adjustment,
                    "retest_level": retest_threshold,
                    "current_vs_high": (current_price / minute_high - 1)
                }
            )

        except Exception as e:
            logger.debug(f"[Pattern B] Error for {ticker}: {str(e)}")
            return None

    def detect_pattern_c(
        self,
        ticker: str,
        current_price: float,
        lowest_price: float,
        recent_volume: float,
        prev_avg_volume: float,
        recovery_speed_seconds: int = 10
    ) -> Optional[PatternSignal]:
        """
        Pattern C 감지: 급락 + 거래량 폭발 + V자 복구

        조건:
        - 급락 5% 이상
        - 거래량 200% 이상
        - 1% 이상 복구 (10초 내)
        """
        try:
            # 급락 체크
            drop = (current_price - lowest_price) / lowest_price if lowest_price > 0 else 0

            if drop > self.pattern_c_drop:  # 더 급락해야 함
                return None

            # 거래량 폭발 체크
            volume_ratio = recent_volume / prev_avg_volume if prev_avg_volume > 0 else 0

            if volume_ratio < self.pattern_c_volume:
                return None

            # V자 복구 체크 (최저점에서 1% 이상 상승)
            recovery = (current_price - lowest_price) / lowest_price

            if recovery < self.pattern_c_recovery:
                return None

            confidence = min(1.0, volume_ratio / 5.0)

            return PatternSignal(
                ticker=ticker,
                pattern=EntryPattern.PATTERN_C,
                entry_price=current_price,
                confidence=confidence,
                reason=f"Pattern C: Drop {drop:.2%} | Vol {volume_ratio:.1f}x | Recovery +{recovery:.2%}",
                indicators={
                    "drop": drop,
                    "volume_ratio": volume_ratio,
                    "recovery": recovery,
                    "lowest_price": lowest_price,
                    "recovery_speed": recovery_speed_seconds
                }
            )

        except Exception as e:
            logger.debug(f"[Pattern C] Error for {ticker}: {str(e)}")
            return None

    def check_forbidden_patterns(
        self,
        ticker: str,
        current_price: float,
        spread: float,
        recent_pump_pct: float,
        market_cap: float,
        last_candle_color: str  # 'red' or 'green'
    ) -> Tuple[bool, str]:
        """
        금지 패턴 체크

        Returns:
            (is_allowed, reason)
        """
        try:
            # 1. 빨간 초 거래량 스파이크 (분배 신호)
            if last_candle_color == "red":
                return False, "Red candle volume spike (distribution signal)"

            # 2. 스프레드 > 0.3%
            if spread > self.forbidden_spread:
                return False, f"Spread too wide: {spread:.3%} (max 0.3%)"

            # 3. 30% 이상 급등 (저시가 펌프)
            if recent_pump_pct > self.forbidden_pump:
                return False, f"Excessive pump: {recent_pump_pct:.1%} (max 30%)"

            # 4. 저시가 코인 (5천만 이하)
            if market_cap > 0 and market_cap < self.forbidden_market_cap:
                return False, f"Low market cap: {market_cap:,.0f} KRW (min 50M)"

            return True, "All checks passed"

        except Exception as e:
            logger.debug(f"[Forbidden] Error for {ticker}: {str(e)}")
            return False, f"Error: {str(e)}"

    def evaluate_signal(self, signal: PatternSignal) -> bool:
        """신호 유효성 평가"""
        try:
            # 최소 신뢰도 체크
            min_confidence = {
                EntryPattern.PATTERN_A: 0.5,
                EntryPattern.PATTERN_B: 0.4,
                EntryPattern.PATTERN_C: 0.6
            }

            if signal.pattern in min_confidence:
                required = min_confidence[signal.pattern]
                if signal.confidence < required:
                    return False

            return True

        except Exception as e:
            logger.debug(f"[Evaluate] Error: {str(e)}")
            return False

    def get_entry_price(self, signal: PatternSignal) -> float:
        """진입 가격 반환"""
        return signal.entry_price

    def get_stop_loss(self, entry_price: float, pattern: EntryPattern) -> float:
        """손절 가격 반환"""
        sl_pct = {
            EntryPattern.PATTERN_A: -0.005,  # -0.5%
            EntryPattern.PATTERN_B: -0.007,  # -0.7%
            EntryPattern.PATTERN_C: -0.003   # -0.3%
        }

        pct = sl_pct.get(pattern, -0.005)
        return entry_price * (1 + pct)

    def get_take_profit(self, entry_price: float, pattern: EntryPattern) -> float:
        """익절 가격 반환"""
        tp_pct = {
            EntryPattern.PATTERN_A: 0.015,  # +1.5%
            EntryPattern.PATTERN_B: 0.010,  # +1.0%
            EntryPattern.PATTERN_C: 0.008   # +0.8%
        }

        pct = tp_pct.get(pattern, 0.010)
        return entry_price * (1 + pct)

    def get_holding_time_limit(self, pattern: EntryPattern) -> int:
        """최대 보유 시간 (초)"""
        limits = {
            EntryPattern.PATTERN_A: 10,  # 10초
            EntryPattern.PATTERN_B: 20,  # 20초
            EntryPattern.PATTERN_C: 40   # 40초
        }
        return limits.get(pattern, 30)


# 글로벌 패턴 감지기 인스턴스
_detector: Optional[WebsocketPatternDetector] = None


def get_pattern_detector() -> WebsocketPatternDetector:
    """패턴 감지기 싱글톤"""
    global _detector
    if _detector is None:
        _detector = WebsocketPatternDetector()
    return _detector
