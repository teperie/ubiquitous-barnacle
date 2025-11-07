"""
실전 매매 전략 모음
검증된 로직을 기반으로 한 실제 사용 가능한 전략들
"""

from typing import Tuple, Dict, Any
import pandas as pd
import numpy as np
from backend.strategies.base_strategy import BaseStrategy
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class ScalpingStrategy(BaseStrategy):
    """
    스캘핑 전략 (단기 매매)

    매수 조건:
    - RSI가 과매도 구간 (기본 30 이하)
    - 거래량이 평균 거래량의 1.5배 이상
    - 현재가가 5분봉 저점 근처

    매도 조건:
    - 매수가 대비 1-2% 수익 달성
    - 손절: -0.5%
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "rsi_period": 14,
            "rsi_oversold": 30,
            "volume_multiplier": 1.5,
            "take_profit_percent": 1.5,  # 1.5% 익절
            "stop_loss_percent": -0.5     # -0.5% 손절
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Scalping Strategy",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """RSI 계산"""
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """기술적 지표 계산"""
        period = self.params.get('rsi_period', 14)

        if len(data) < period + 1:
            return {}

        # RSI
        data['rsi'] = self.calculate_rsi(data, period)

        # 평균 거래량
        data['volume_avg'] = data['volume'].rolling(window=20).mean()

        # 5분봉 저점/고점 (최근 10개 캔들)
        recent_low = data['low'].tail(10).min()
        recent_high = data['high'].tail(10).max()

        latest = data.iloc[-1]

        return {
            "rsi": float(latest['rsi']) if pd.notna(latest['rsi']) else None,
            "volume": float(latest['volume']),
            "volume_avg": float(latest['volume_avg']) if pd.notna(latest['volume_avg']) else None,
            "current_price": float(latest['close']),
            "recent_low": float(recent_low),
            "recent_high": float(recent_high)
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """매수 조건 확인"""
        indicators = self.calculate_indicators(data)

        if not indicators or indicators.get('rsi') is None:
            return False, "지표 데이터 부족"

        rsi = indicators['rsi']
        volume = indicators['volume']
        volume_avg = indicators.get('volume_avg', 0)
        recent_low = indicators['recent_low']

        rsi_oversold = self.params.get('rsi_oversold', 30)
        volume_multiplier = self.params.get('volume_multiplier', 1.5)

        # 조건 체크
        conditions = []

        # 1. RSI 과매도
        rsi_ok = rsi < rsi_oversold
        conditions.append(f"RSI {rsi:.1f} {'✓' if rsi_ok else '✗'}")

        # 2. 거래량 급증
        volume_ok = volume_avg > 0 and volume > volume_avg * volume_multiplier
        conditions.append(f"Volume {'✓' if volume_ok else '✗'}")

        # 3. 저점 근처
        price_near_low = current_price <= recent_low * 1.005  # 저점 대비 0.5% 이내
        conditions.append(f"Price near low {'✓' if price_near_low else '✗'}")

        if rsi_ok and volume_ok and price_near_low:
            return True, f"매수 신호 발생: {', '.join(conditions)}"

        return False, f"대기 중: {', '.join(conditions)}"

    def should_sell(self, current_price: float, data: pd.DataFrame, avg_buy_price: float = None) -> Tuple[bool, str]:
        """매도 조건 확인"""
        if not avg_buy_price or avg_buy_price == 0:
            return False, "보유 포지션 없음"

        # 수익률 계산
        profit_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        take_profit = self.params.get('take_profit_percent', 1.5)
        stop_loss = self.params.get('stop_loss_percent', -0.5)

        # 익절
        if profit_pct >= take_profit:
            return True, f"익절: {profit_pct:.2f}% 수익"

        # 손절
        if profit_pct <= stop_loss:
            return True, f"손절: {profit_pct:.2f}% 손실"

        return False, f"보유 중: {profit_pct:.2f}%"


class TrendFollowingStrategy(BaseStrategy):
    """
    추세 추종 전략

    매수 조건:
    - 골든크로스 (단기 이평선이 장기 이평선 상향 돌파)
    - MACD > 0 (상승 모멘텀)
    - ADX > 25 (강한 추세)

    매도 조건:
    - 데드크로스 (단기 이평선이 장기 이평선 하향 돌파)
    - 또는 5% 익절, 3% 손절
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "fast_ma": 10,
            "slow_ma": 30,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "adx_period": 14,
            "adx_threshold": 25,
            "take_profit_percent": 5.0,
            "stop_loss_percent": -3.0
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Trend Following",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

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

    def calculate_adx(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """ADX (Average Directional Index) 계산"""
        high = data['high']
        low = data['low']
        close = data['close']

        plus_dm = high.diff()
        minus_dm = -low.diff()

        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm < 0] = 0

        tr = pd.concat([
            high - low,
            abs(high - close.shift()),
            abs(low - close.shift())
        ], axis=1).max(axis=1)

        atr = tr.rolling(window=period).mean()
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / atr)
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / atr)

        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()

        return adx

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """지표 계산"""
        fast_period = self.params.get('fast_ma', 10)
        slow_period = self.params.get('slow_ma', 30)

        if len(data) < slow_period:
            return {}

        # 이동평균
        data['fast_ma'] = data['close'].rolling(window=fast_period).mean()
        data['slow_ma'] = data['close'].rolling(window=slow_period).mean()

        # MACD
        macd, signal, histogram = self.calculate_macd(data)
        data['macd'] = macd
        data['macd_signal'] = signal
        data['macd_histogram'] = histogram

        # ADX
        data['adx'] = self.calculate_adx(data, self.params.get('adx_period', 14))

        latest = data.iloc[-1]
        previous = data.iloc[-2]

        # 골든크로스/데드크로스 확인
        golden_cross = (previous['fast_ma'] <= previous['slow_ma'] and
                       latest['fast_ma'] > latest['slow_ma'])
        death_cross = (previous['fast_ma'] >= previous['slow_ma'] and
                      latest['fast_ma'] < latest['slow_ma'])

        return {
            "fast_ma": float(latest['fast_ma']) if pd.notna(latest['fast_ma']) else None,
            "slow_ma": float(latest['slow_ma']) if pd.notna(latest['slow_ma']) else None,
            "macd": float(latest['macd']) if pd.notna(latest['macd']) else None,
            "macd_signal": float(latest['macd_signal']) if pd.notna(latest['macd_signal']) else None,
            "adx": float(latest['adx']) if pd.notna(latest['adx']) else None,
            "golden_cross": golden_cross,
            "death_cross": death_cross,
            "current_price": float(latest['close'])
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """매수 조건 확인"""
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "지표 데이터 부족"

        golden_cross = indicators.get('golden_cross', False)
        macd = indicators.get('macd')
        adx = indicators.get('adx')
        adx_threshold = self.params.get('adx_threshold', 25)

        conditions = []

        # 1. 골든크로스
        gc_ok = golden_cross
        conditions.append(f"골든크로스 {'✓' if gc_ok else '✗'}")

        # 2. MACD > 0
        macd_ok = macd is not None and macd > 0
        conditions.append(f"MACD>0 {'✓' if macd_ok else '✗'}")

        # 3. ADX > 임계값 (강한 추세)
        adx_ok = adx is not None and adx > adx_threshold
        conditions.append(f"ADX>{adx_threshold} {'✓' if adx_ok else '✗'}")

        if gc_ok and macd_ok and adx_ok:
            return True, f"강한 상승 추세 시작: {', '.join(conditions)}"

        return False, f"대기 중: {', '.join(conditions)}"

    def should_sell(self, current_price: float, data: pd.DataFrame, avg_buy_price: float = None) -> Tuple[bool, str]:
        """매도 조건 확인"""
        if not avg_buy_price or avg_buy_price == 0:
            return False, "보유 포지션 없음"

        indicators = self.calculate_indicators(data)
        profit_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        # 익절/손절
        take_profit = self.params.get('take_profit_percent', 5.0)
        stop_loss = self.params.get('stop_loss_percent', -3.0)

        if profit_pct >= take_profit:
            return True, f"익절: {profit_pct:.2f}% 수익"

        if profit_pct <= stop_loss:
            return True, f"손절: {profit_pct:.2f}% 손실"

        # 데드크로스
        if indicators.get('death_cross', False):
            return True, f"데드크로스 발생 (수익률: {profit_pct:.2f}%)"

        return False, f"추세 추종 중: {profit_pct:.2f}%"


class BreakoutStrategy(BaseStrategy):
    """
    돌파 매매 전략

    매수 조건:
    - 20일 최고가 돌파
    - 거래량이 평균의 2배 이상
    - RSI < 70 (과매수 아님)

    매도 조건:
    - 20일 최저가 하향 돌파
    - 또는 7% 익절, 3% 손절
    """

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            "breakout_period": 20,
            "volume_multiplier": 2.0,
            "rsi_period": 14,
            "rsi_overbought": 70,
            "take_profit_percent": 7.0,
            "stop_loss_percent": -3.0
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Breakout Strategy",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

    def calculate_rsi(self, data: pd.DataFrame, period: int = 14) -> pd.Series:
        """RSI 계산"""
        delta = data['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """지표 계산"""
        period = self.params.get('breakout_period', 20)
        rsi_period = self.params.get('rsi_period', 14)

        if len(data) < period:
            return {}

        # RSI
        data['rsi'] = self.calculate_rsi(data, rsi_period)

        # 평균 거래량
        data['volume_avg'] = data['volume'].rolling(window=20).mean()

        # N일 최고가/최저가
        high_max = data['high'].rolling(window=period).max()
        low_min = data['low'].rolling(window=period).min()

        data['high_max'] = high_max
        data['low_min'] = low_min

        latest = data.iloc[-1]
        previous = data.iloc[-2]

        # 돌파 확인
        breakout_high = previous['close'] <= previous['high_max'] and latest['close'] > latest['high_max']
        breakdown_low = previous['close'] >= previous['low_min'] and latest['close'] < latest['low_min']

        return {
            "high_max": float(latest['high_max']) if pd.notna(latest['high_max']) else None,
            "low_min": float(latest['low_min']) if pd.notna(latest['low_min']) else None,
            "rsi": float(latest['rsi']) if pd.notna(latest['rsi']) else None,
            "volume": float(latest['volume']),
            "volume_avg": float(latest['volume_avg']) if pd.notna(latest['volume_avg']) else None,
            "breakout_high": breakout_high,
            "breakdown_low": breakdown_low,
            "current_price": float(latest['close'])
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """매수 조건 확인"""
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "지표 데이터 부족"

        breakout = indicators.get('breakout_high', False)
        rsi = indicators.get('rsi')
        volume = indicators.get('volume', 0)
        volume_avg = indicators.get('volume_avg', 0)

        rsi_overbought = self.params.get('rsi_overbought', 70)
        volume_multiplier = self.params.get('volume_multiplier', 2.0)

        conditions = []

        # 1. 최고가 돌파
        breakout_ok = breakout
        conditions.append(f"돌파 {'✓' if breakout_ok else '✗'}")

        # 2. 거래량 급증
        volume_ok = volume_avg > 0 and volume > volume_avg * volume_multiplier
        conditions.append(f"Volume {'✓' if volume_ok else '✗'}")

        # 3. RSI 과매수 아님
        rsi_ok = rsi is not None and rsi < rsi_overbought
        conditions.append(f"RSI<{rsi_overbought} {'✓' if rsi_ok else '✗'}")

        if breakout_ok and volume_ok and rsi_ok:
            return True, f"강한 돌파: {', '.join(conditions)}"

        return False, f"대기 중: {', '.join(conditions)}"

    def should_sell(self, current_price: float, data: pd.DataFrame, avg_buy_price: float = None) -> Tuple[bool, str]:
        """매도 조건 확인"""
        if not avg_buy_price or avg_buy_price == 0:
            return False, "보유 포지션 없음"

        indicators = self.calculate_indicators(data)
        profit_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        # 익절/손절
        take_profit = self.params.get('take_profit_percent', 7.0)
        stop_loss = self.params.get('stop_loss_percent', -3.0)

        if profit_pct >= take_profit:
            return True, f"익절: {profit_pct:.2f}% 수익"

        if profit_pct <= stop_loss:
            return True, f"손절: {profit_pct:.2f}% 손실"

        # 하향 돌파
        if indicators.get('breakdown_low', False):
            return True, f"지지선 이탈 (수익률: {profit_pct:.2f}%)"

        return False, f"보유 중: {profit_pct:.2f}%"
