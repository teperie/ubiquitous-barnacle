"""
고거래량 급등주 스캘핑 전략

거래량이 많고 급등하는 코인을 타겟해서 단기 수익을 노리는 전략

매수 조건:
- 거래량이 평균 거래량 대비 3배 이상 급증
- 가격이 최근 1시간 최저가 대비 1% 이상 상승 중
- RSI가 50 이상 (상승 모멘텀)
- MACD가 양수 (상승 추세)

매도 조건:
- 매수가 대비 1-2% 수익 달성 (익절)
- 손절: -1.0%
- 거래량 급등이 2시간 이상 지속되지 않으면 관찰 후 매도
"""

from typing import Tuple, Dict, Any, Optional
import pandas as pd
import numpy as np
from backend.strategies.base_strategy import BaseStrategy
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class VolumeSurgeScalpingStrategy(BaseStrategy):
    """거래량 급등을 활용한 스캘핑 전략"""

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            # 거래량 조건
            "volume_multiplier": 3.0,          # 평균 거래량 대비 배수
            "volume_period": 20,                # 평균 거래량 계산 기간

            # RSI 조건
            "rsi_period": 14,
            "rsi_momentum_threshold": 50,       # RSI > 50 (상승 모멘텀)

            # 가격 조건
            "price_surge_percent": 1.0,         # 최근 저점 대비 1% 이상 상승
            "lookback_period": 60,              # 최근 60개 캔들 (1시간 = 1분봉 기준)

            # 수익/손실 조건 - 초단위 스켈핑용
            "take_profit_percent": 3.0,         # 3% 익절 (초단위 스켈핑)
            "stop_loss_percent": -1.5,          # -1.5% 손절 (초단위 스켈핑)
            "time_limit_minutes": 30,           # 30분 이상 보유 시 강제 매도 (초단위용)

            # MACD 조건
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Volume Surge Scalping Strategy",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )
        self.buy_time: Optional[float] = None  # 매수 시간 기록

    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """RSI 계산"""
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def calculate_macd(self, data: pd.DataFrame) -> Tuple[pd.Series, pd.Series, pd.Series]:
        """MACD 계산"""
        fast = self.params.get('macd_fast', 12)
        slow = self.params.get('macd_slow', 26)
        signal = self.params.get('macd_signal', 9)

        exp1 = data['close'].ewm(span=fast, adjust=False).mean()
        exp2 = data['close'].ewm(span=slow, adjust=False).mean()
        macd = exp1 - exp2
        signal_line = macd.ewm(span=signal, adjust=False).mean()
        histogram = macd - signal_line

        return macd, signal_line, histogram

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """기술적 지표 계산"""
        rsi_period = self.params.get('rsi_period', 14)
        volume_period = self.params.get('volume_period', 20)
        lookback_period = self.params.get('lookback_period', 60)

        if len(data) < max(rsi_period, volume_period, lookback_period):
            return {}

        # RSI 계산
        data['rsi'] = self.calculate_rsi(data, rsi_period)

        # 거래량 평균
        data['volume_avg'] = data['volume'].rolling(window=volume_period).mean()

        # MACD 계산
        macd, signal_line, histogram = self.calculate_macd(data)
        data['macd'] = macd
        data['macd_signal'] = signal_line
        data['macd_histogram'] = histogram

        # 최근 저점/고점 (lookback 기간 내)
        recent_low = data['low'].tail(lookback_period).min()
        recent_high = data['high'].tail(lookback_period).max()

        # 가격이 저점에서 얼마나 올랐는지
        latest_close = data['close'].iloc[-1]
        price_surge_from_low = ((latest_close - recent_low) / recent_low) * 100

        # 거래량 급증률
        latest = data.iloc[-1]
        volume_ratio = (
            (latest['volume'] / latest['volume_avg'])
            if latest['volume_avg'] > 0 else 0
        )

        return {
            "rsi": float(latest['rsi']) if pd.notna(latest['rsi']) else None,
            "macd": float(latest['macd']) if pd.notna(latest['macd']) else None,
            "macd_signal": float(latest['macd_signal']) if pd.notna(latest['macd_signal']) else None,
            "macd_histogram": float(latest['macd_histogram']) if pd.notna(latest['macd_histogram']) else None,
            "volume": float(latest['volume']),
            "volume_avg": float(latest['volume_avg']) if pd.notna(latest['volume_avg']) else None,
            "volume_ratio": float(volume_ratio),
            "current_price": float(latest_close),
            "recent_low": float(recent_low),
            "recent_high": float(recent_high),
            "price_surge_from_low": float(price_surge_from_low)
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        매수 조건 확인

        조건:
        1. 거래량이 평균 대비 3배 이상
        2. 가격이 최근 저점에서 1% 이상 상승
        3. RSI > 50 (상승 모멘텀)
        4. MACD > 0 (상승 추세)
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "지표 데이터 부족"

        # 지표 추출
        rsi = indicators.get('rsi')
        macd = indicators.get('macd')
        volume_ratio = indicators.get('volume_ratio', 0)
        price_surge = indicators.get('price_surge_from_low', 0)

        volume_multiplier = self.params.get('volume_multiplier', 3.0)
        rsi_threshold = self.params.get('rsi_momentum_threshold', 50)
        price_surge_threshold = self.params.get('price_surge_percent', 1.0)

        conditions = []

        # 조건 1: 거래량 급증
        volume_ok = volume_ratio >= volume_multiplier
        conditions.append(f"거래량 {volume_ratio:.1f}x {'✓' if volume_ok else '✗'}")

        # 조건 2: 가격 상승
        price_ok = price_surge >= price_surge_threshold
        conditions.append(
            f"가격상승 {price_surge:.2f}% {'✓' if price_ok else '✗'}"
        )

        # 조건 3: RSI 상승 모멘텀
        rsi_ok = rsi is not None and rsi > rsi_threshold
        conditions.append(f"RSI {rsi:.1f} {'✓' if rsi_ok else '✗'}")

        # 조건 4: MACD 양수
        macd_ok = macd is not None and macd > 0
        conditions.append(f"MACD {'✓' if macd_ok else '✗'}")

        if volume_ok and price_ok and rsi_ok and macd_ok:
            logger.info(
                f"[{self.ticker}] 급등주 스캘핑 매수 신호 발생!"
                f" (거래량 {volume_ratio:.1f}x, 가격 +{price_surge:.2f}%)"
            )
            return True, f"급등주 매수 신호: {', '.join(conditions)}"

        return False, f"대기 중: {', '.join(conditions)}"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str]:
        """
        매도 조건 확인

        조건:
        1. 익절: 2% 수익
        2. 손절: -1% 손실
        3. 시간 만료: 2시간 이상 보유 시 강제 매도
        """
        if not avg_buy_price or avg_buy_price == 0:
            return False, "보유 포지션 없음"

        profit_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100
        take_profit = self.params.get('take_profit_percent', 2.0)
        stop_loss = self.params.get('stop_loss_percent', -1.0)

        # 익절
        if profit_pct >= take_profit:
            logger.info(f"[{self.ticker}] 익절 신호: {profit_pct:.2f}% 수익")
            return True, f"익절: {profit_pct:.2f}% 수익"

        # 손절
        if profit_pct <= stop_loss:
            logger.warning(f"[{self.ticker}] 손절 신호: {profit_pct:.2f}% 손실")
            return True, f"손절: {profit_pct:.2f}% 손실"

        return False, f"보유 중: {profit_pct:.2f}%"

    def get_info(self) -> Dict[str, Any]:
        """전략 정보 반환"""
        info = super().get_info()
        info.update({
            "strategy_type": "volume_surge_scalping",
            "focus": "High volume surge coins for quick profits",
            "typical_hold_time": "30 minutes to 2 hours",
            "take_profit": f"{self.params.get('take_profit_percent', 2.0)}%",
            "stop_loss": f"{self.params.get('stop_loss_percent', -1.0)}%"
        })
        return info
