"""
극고속 틱 기반 스켈핑 전략 (Ultra-Fast Tick-Based Scalping)

특징:
- 거래량을 최우선으로 분석 (급등 감지)
- 매 틱마다 익절/손절 판단
- 상승 추세 중이면 매도 보류
- 초단위 거래 최적화

매수 조건:
1. 거래량 급증 (우선순위 1 - 필수)
   - 현재 거래량 > 평균 거래량의 3배 이상

2. 가격 상승 (우선순위 2)
   - 현재 가격 > 최근 저점 대비 1% 이상 상승

3. RSI 모멘텀 (우선순위 3)
   - RSI > 50 (상승 모멘텀)

4. MACD 확인 (우선순위 4)
   - MACD > 0 (상승 추세)

매도 조건:
- +3% 익절 (단, 상승 추세면 보류)
- -1.5% 손절 (무조건 실행)
- 상승 추세 중단 + 수익 조건 만족 → 매도
"""

from typing import Tuple, Dict, Any, Optional, List
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from backend.strategies.base_strategy import BaseStrategy
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class UltraFastScalpingStrategy(BaseStrategy):
    """극고속 틱 기반 스켈핑 전략"""

    def __init__(self, ticker: str, params: Dict[str, Any] = None, upbit_client=None):
        default_params = {
            # === 거래량 분석 (우선순위 1 - 최우선) ===
            "volume_multiplier": 2.5,          # 평균 거래량 대비 배수 (최적화: 3.0→2.5)
            "volume_period": 20,                # 평균 거래량 계산 기간 (틱 기준)
            "volume_surge_threshold": 2.5,      # 급등 인정 임계값 (동기화: 3.0→2.5)

            # === 가격 액션 (우선순위 2) ===
            "price_surge_percent": 1.0,         # 최근 저점 대비 상승률
            "lookback_period": 60,              # 최근 저점 확인 기간

            # === RSI 모멘텀 (우선순위 3) ===
            "rsi_period": 14,
            "rsi_momentum_threshold": 50,       # RSI > 50

            # === MACD 확인 (우선순위 4) ===
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,

            # === 익절/손절 (매 틱마다 판단) ===
            "take_profit_percent": 3.0,         # 익절: +3%
            "stop_loss_percent": -1.5,          # 손절: -1.5%
            "max_hold_seconds": 1800,           # 최대 30분 보유

            # === 추세 기반 매도 보류 ===
            "trend_check_period": 5,            # 추세 판단 기간 (최근 5틱)
            "uptrend_rsi_threshold": 45,        # 상승 추세: RSI > 45
            "uptrend_macd_threshold": 0,        # 상승 추세: MACD > 0
        }
        if params:
            default_params.update(params)

        super().__init__(
            name="Ultra Fast Scalping Strategy (Tick-Based)",
            ticker=ticker,
            params=default_params,
            upbit_client=upbit_client
        )

        # 틱 기반 상태 추적
        self.buy_price: Optional[float] = None
        self.buy_time: Optional[datetime] = None
        self.tick_count: int = 0
        self.last_volume: float = 0
        self.price_history: List[float] = []  # 최근 가격 이력
        self.volume_history: List[float] = []  # 최근 거래량 이력
        self.rsi_history: List[float] = []    # 최근 RSI 이력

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

    def is_volume_surge(self, current_volume: float, avg_volume: float) -> bool:
        """거래량 급증 판단 (우선순위 1 - 최우선)"""
        multiplier = self.params.get('volume_multiplier', 3.0)
        is_surge = avg_volume > 0 and current_volume >= avg_volume * multiplier

        if is_surge:
            logger.debug(f"[{self.ticker}] VOLUME SURGE DETECTED: {current_volume/avg_volume:.2f}x")

        return is_surge

    def is_price_surging(self, current_price: float, recent_low: float) -> bool:
        """가격 상승 확인 (우선순위 2)"""
        threshold = self.params.get('price_surge_percent', 1.0) / 100
        surge = (current_price - recent_low) / recent_low if recent_low > 0 else 0
        is_surging = surge >= threshold

        if is_surging:
            logger.debug(f"[{self.ticker}] PRICE SURGE: +{surge*100:.2f}%")

        return is_surging

    def is_rsi_bullish(self, rsi: Optional[float]) -> bool:
        """RSI 모멘텀 판단 (우선순위 3)"""
        if rsi is None:
            return False

        threshold = self.params.get('rsi_momentum_threshold', 50)
        is_bullish = rsi > threshold

        if is_bullish:
            logger.debug(f"[{self.ticker}] RSI BULLISH: {rsi:.1f}")

        return is_bullish

    def is_macd_positive(self, macd: Optional[float]) -> bool:
        """MACD 양수 확인 (우선순위 4)"""
        if macd is None:
            return False

        is_positive = macd > 0

        if is_positive:
            logger.debug(f"[{self.ticker}] MACD POSITIVE: {macd:.6f}")

        return is_positive

    def is_uptrend(self, rsi: Optional[float], macd: Optional[float]) -> bool:
        """상승 추세 판단 (매도 보류 판단용)"""
        rsi_ok = False
        macd_ok = False

        if rsi is not None:
            rsi_threshold = self.params.get('uptrend_rsi_threshold', 45)
            rsi_ok = rsi > rsi_threshold

        if macd is not None:
            macd_threshold = self.params.get('uptrend_macd_threshold', 0)
            macd_ok = macd > macd_threshold

        # 둘 다 만족하면 상승 추세
        is_uptrend = rsi_ok and macd_ok

        if is_uptrend:
            rsi_text = f"{rsi:.1f}" if rsi else "N/A"
            macd_text = "positive" if macd_ok else "negative"
            logger.debug(f"[{self.ticker}] UPTREND ACTIVE: RSI={rsi_text}, MACD={macd_text}")

        return is_uptrend

    def calculate_indicators(self, data: pd.DataFrame) -> Dict[str, Any]:
        """모든 기술적 지표 계산"""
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

        # 최근 저점/고점
        recent_low = data['low'].tail(lookback_period).min()
        recent_high = data['high'].tail(lookback_period).max()

        # 최신 값 추출
        latest = data.iloc[-1]
        current_price = latest['close']
        current_volume = latest['volume']
        volume_avg = latest['volume_avg']
        rsi = latest['rsi'] if pd.notna(latest['rsi']) else None
        macd_val = latest['macd'] if pd.notna(latest['macd']) else None

        # 가격이 저점에서 얼마나 올랐는지
        price_surge = ((current_price - recent_low) / recent_low * 100) if recent_low > 0 else 0

        # 거래량 비율
        volume_ratio = (current_volume / volume_avg) if volume_avg > 0 else 0

        return {
            "current_price": float(current_price),
            "recent_low": float(recent_low),
            "recent_high": float(recent_high),
            "price_surge_percent": float(price_surge),
            "current_volume": float(current_volume),
            "volume_avg": float(volume_avg),
            "volume_ratio": float(volume_ratio),
            "rsi": float(rsi) if rsi else None,
            "macd": float(macd_val) if macd_val else None,
            "is_volume_surge": self.is_volume_surge(current_volume, volume_avg),
            "is_price_surging": self.is_price_surging(current_price, recent_low),
            "is_rsi_bullish": self.is_rsi_bullish(rsi),
            "is_macd_positive": self.is_macd_positive(macd_val),
            "is_uptrend": self.is_uptrend(rsi, macd_val),
        }

    def should_buy(self, current_price: float, data: pd.DataFrame) -> Tuple[bool, str]:
        """
        매수 신호 판단 (현실적인 '확실한 기회' 판단)

        확실한 기회의 조건:
        1. 거래량 급증 (3배 이상) - 필수
        2. 가격 상승 (1% 이상) - 필수
        3. 모멘텀 확인 (RSI>40 또는 MACD>0) - 하나만 만족하면 OK

        논리:
        - 거래량이 폭증하면서 가격이 오르는 것 = 실제 수요가 있다는 증거
        - RSI나 MACD 중 하나라도 양수면 상승 모멘텀이 있다는 의미
        - 이 3가지가 모두 만족 = 실제 거래 기회
        """
        indicators = self.calculate_indicators(data)

        if not indicators:
            return False, "지표 데이터 부족"

        conditions = []

        # === 조건 1: 거래량 급증 (필수) ===
        vol_surge = indicators.get('is_volume_surge', False)
        vol_ratio = indicators.get('volume_ratio', 0)
        conditions.append(f"거래량 {vol_ratio:.2f}x {'✓' if vol_surge else '✗'}")

        if not vol_surge:
            return False, f"대기: {', '.join(conditions)} (거래량 부족)"

        # === 조건 2: 가격 상승 (필수) ===
        price_surge = indicators.get('is_price_surging', False)
        price_pct = indicators.get('price_surge_percent', 0)
        conditions.append(f"가격 +{price_pct:.2f}% {'✓' if price_surge else '✗'}")

        if not price_surge:
            return False, f"대기: {', '.join(conditions)} (가격 상승 부족)"

        # === 조건 3: 모멘텀 확인 (RSI>40 또는 MACD>0) ===
        rsi = indicators.get('rsi')
        macd = indicators.get('macd')

        # RSI 느슨한 조건: 40 이상 (50보다 낮춤)
        rsi_ok = rsi is not None and rsi > 40
        rsi_text = "{:.1f}".format(rsi) if rsi else 'N/A'

        # MACD 양수 확인
        macd_ok = macd is not None and macd > 0

        conditions.append("RSI {} {}".format(rsi_text, '✓' if rsi_ok else '✗'))
        conditions.append(f"MACD {'✓' if macd_ok else '✗'}")

        # 거래량+가격 + (RSI or MACD) 만족 시 매수
        if rsi_ok or macd_ok:
            logger.warning(f"[{self.ticker}] BUY SIGNAL - 확실한 기회 감지!")
            self.buy_price = current_price
            self.buy_time = datetime.now()
            self.tick_count = 0
            return True, f"매수 신호: {', '.join(conditions)}"

        return False, f"대기: {', '.join(conditions)} (모멘텀 부족)"

    def should_sell(
        self,
        current_price: float,
        data: pd.DataFrame,
        avg_buy_price: float = None
    ) -> Tuple[bool, str, float]:
        """
        매도 신호 판단 (매 틱마다 실행)

        반환값: (should_sell, reason, sell_quantity_ratio)
        - sell_quantity_ratio: 0.0 (보유) ~ 1.0 (전량 매도)
          * 손절/시간만료: 1.0 (전량)
          * 익절 (상승추세 종료): 1.0 (전량)
          * 익절 (상승추세 중): 0.5 (50% 부분 매도 - 수익 보호 + 추가 이익 기회)

        로직:
        1. 손절: -1.5% 도달 → 전량 매도 (무조건, 리스크 관리)
        2. 익절: +3% 도달 AND 상승 추세 종료 → 전량 매도
        3. 익절: +3% 도달 AND 상승 추세 중 → 부분 매도 (50%)
        4. 상승 추세 지속 → 보유
        5. 시간 만료 → 전량 매도
        """
        if not avg_buy_price or avg_buy_price == 0:
            return False, "보유 포지션 없음", 0.0

        self.tick_count += 1
        profit_pct = ((current_price - avg_buy_price) / avg_buy_price) * 100

        indicators = self.calculate_indicators(data)
        rsi = indicators.get('rsi')
        macd = indicators.get('macd')
        is_uptrend = indicators.get('is_uptrend', False)

        take_profit = self.params.get('take_profit_percent', 3.0)
        stop_loss = self.params.get('stop_loss_percent', -1.5)
        max_hold_seconds = self.params.get('max_hold_seconds', 1800)

        # === 1. 손절: 무조건 전량 매도 ===
        if profit_pct <= stop_loss:
            logger.error(f"[{self.ticker}] STOP LOSS: {profit_pct:.2f}% 손실 - 전량 매도")
            return True, f"손절: {profit_pct:.2f}% 손실", 1.0

        # === 2. 익절: 수익 조건 만족 시 ===
        if profit_pct >= take_profit:
            # 2-1. 상승 추세 체크
            if is_uptrend:
                # 상승 추세 중: 50% 부분 매도 (수익 보호 + 더 큰 이익 기회)
                logger.info(f"[{self.ticker}] PROFIT AVAILABLE but UPTREND ACTIVE - 50% 부분 매도 (수익: {profit_pct:.2f}%)")
                return True, f"부분익절: {profit_pct:.2f}% 수익 (상승 추세 중 50% 매도)", 0.5
            else:
                # 상승 추세 종료: 전량 매도
                logger.warning(f"[{self.ticker}] TAKE PROFIT: {profit_pct:.2f}% 수익 - 전량 매도 (상승 추세 종료)")
                return True, f"익절: {profit_pct:.2f}% 수익 (상승 추세 종료)", 1.0

        # === 3. 시간 만료 체크 ===
        if self.buy_time:
            elapsed_seconds = (datetime.now() - self.buy_time).total_seconds()
            if elapsed_seconds > max_hold_seconds:
                logger.warning(f"[{self.ticker}] TIME LIMIT EXCEEDED: {elapsed_seconds:.0f}초 경과 - 전량 매도")
                return True, f"시간 만료: {elapsed_seconds:.0f}초 경과 (수익: {profit_pct:.2f}%)", 1.0

        # === 4. 보유 계속 ===
        uptrend_text = 'Yes' if is_uptrend else 'No'
        rsi_text = '{:.1f}'.format(rsi) if rsi else 'N/A'
        log_msg = "HOLDING: {}% | Uptrend={} | RSI={} | Ticks={}".format(
            profit_pct, uptrend_text, rsi_text, self.tick_count
        )
        logger.debug(f"[{self.ticker}] {log_msg}")
        uptrend_ko = '예' if is_uptrend else '아니오'
        return False, "보유 중: {:.2f}% (상승 추세: {})".format(profit_pct, uptrend_ko), 0.0

    def check_signal(self, df: Optional[pd.DataFrame] = None) -> Tuple[str, str, Dict[str, Any]]:
        """
        매수 신호 확인 (API 최적화 버전)

        Args:
            df: 외부에서 미리 로드된 OHLCV 데이터 (None이면 자동 조회)

        Returns:
            (signal, reason, indicators) 튜플
        """
        try:
            # OHLCV 데이터 조회
            if df is None:
                df = self.get_data()

            if df is None or df.empty:
                return "hold", "지표 데이터 부족", {}

            # 현재가 조회
            current_price = self.client.get_current_price(self.ticker)
            if current_price is None:
                return "hold", "현재가 조회 실패", {}

            # 매수 신호 확인
            indicators = self.calculate_indicators(df)
            should_buy, buy_reason = self.should_buy(current_price, df)

            if should_buy:
                self.last_signal = "buy"
                self.last_check_time = datetime.now()
                logger.warning(f"[{self.ticker}] BUY SIGNAL CONFIRMED: {buy_reason}")
                return "buy", buy_reason, indicators

            return "hold", buy_reason, indicators

        except Exception as e:
            logger.debug(f"[{self.ticker}] check_signal error: {str(e)}")
            return "hold", str(e), {}

    def get_info(self) -> Dict[str, Any]:
        """전략 정보 반환"""
        info = super().get_info()
        info.update({
            "strategy_type": "ultra_fast_scalping",
            "description": "Tick-based ultra-fast scalping with volume priority",
            "focus": "Volume surge detection + Profit trailing with uptrend hold",
            "buy_priority": [
                "1. Volume surge (3x+)",
                "2. Price surge (+1%)",
                "3. RSI bullish (>50)",
                "4. MACD positive (>0)"
            ],
            "sell_logic": [
                "Stop loss: -1.5% (immediate)",
                "Take profit: +3.0% (if downtrend detected)",
                "Hold on uptrend: Even if +3% profit",
                "Time limit: 30 minutes max"
            ],
            "typical_hold_time": "15 seconds to 30 minutes",
            "expected_tick_per_trade": "5-50 ticks"
        })
        return info
