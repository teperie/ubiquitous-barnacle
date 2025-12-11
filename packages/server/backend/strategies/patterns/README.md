# Pattern Detection Framework

모듈화된 패턴 감지 시스템입니다. 각 패턴은 독립적이며 쉽게 추가/수정할 수 있습니다.

## 구조

```
patterns/
├── __init__.py                 # 패키지 진입점
├── base_pattern.py            # 기본 패턴 인터페이스 (필수 상속)
├── pattern_a.py               # Pattern A: 초단타 매수 추격
├── pattern_b.py               # Pattern B: 풀백 후 브레이크아웃
├── pattern_c.py               # Pattern C: 급락 후 반등
├── pattern_manager.py         # 패턴 자동 발견 및 관리
└── README.md                  # 이 파일
```

## 사용법

### 1. PatternManager 초기화

```python
from backend.strategies.patterns import PatternManager

manager = PatternManager(ws_client, volume_analyzer, patterns_config)

# 로드된 패턴 확인
print(manager.get_loaded_patterns())  # ['A', 'B', 'C']
```

### 2. 패턴 감지 (모두 감지)

```python
# 모든 패턴 감지
signals = await manager.detect_all(
    ticker="KRW-BTC",
    current_price=50000,
    recent_ticks=tick_data,
    minute_high=50500,
    minute_volume=1000,
)

for signal in signals:
    print(f"Pattern {signal.pattern_type}: {signal.entry_price}")
```

### 3. 특정 패턴만 감지

```python
# Pattern A만 감지
signal_a = await manager.detect_pattern(
    "A",
    ticker="KRW-BTC",
    current_price=50000,
    recent_ticks=tick_data,
)

if signal_a:
    print(f"Entry at {signal_a.entry_price}")
```

## 새로운 패턴 추가하기

### Step 1: 패턴 파일 생성 (`patterns/pattern_d.py`)

```python
from patterns.base_pattern import BasePattern, PatternSignal
from typing import Dict, Optional
from datetime import datetime

class PatternD(BasePattern):
    """Your pattern description"""

    def __init__(self, ws_client, volume_analyzer, config: Dict):
        super().__init__("D", config)
        self.ws_client = ws_client
        self.volume_analyzer = volume_analyzer

    async def detect(
        self,
        ticker: str,
        current_price: float,
        **kwargs
    ) -> Optional[PatternSignal]:
        """Your detection logic"""
        try:
            # Your checks here
            # ...

            return PatternSignal(
                ticker=ticker,
                pattern_type="D",
                entry_price=current_price,
                signal_timestamp=datetime.now(),
                confidence=0.85,
                indicators={},
                reason="Your reason here"
            )

        except Exception as e:
            logger.error(f"[PATTERN_D] {ticker}: {str(e)}")
            return None

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """Reset internal state"""
        pass
```

### Step 2: `config.yaml`에 설정 추가

```yaml
patterns:
  pattern_d:
    your_param: value
    another_param: 123
```

### Step 3: 끝! PatternManager가 자동으로 로드합니다

```python
manager = PatternManager(ws_client, volume_analyzer, patterns_config)
print(manager.get_loaded_patterns())  # ['A', 'B', 'C', 'D']
```

## 패턴 인터페이스

모든 패턴은 `BasePattern`을 상속하고 다음 메서드를 구현해야 합니다:

### 필수 메서드

```python
class MyPattern(BasePattern):
    async def detect(
        self,
        ticker: str,
        current_price: float,
        **kwargs
    ) -> Optional[PatternSignal]:
        """패턴 감지 로직"""
        pass

    def reset_state(self, ticker: Optional[str] = None) -> None:
        """내부 상태 초기화"""
        pass
```

### 선택적 메서드

```python
def get_state_info(self) -> Dict:
    """디버깅용 상태 정보 반환"""
    return super().get_state_info()
```

## 패턴 신호 (PatternSignal)

모든 패턴은 다음 구조의 신호를 반환합니다:

```python
PatternSignal(
    ticker="KRW-BTC",                    # 거래쌍
    pattern_type="A",                    # 패턴 타입
    entry_price=50000,                   # 진입 가격
    signal_timestamp=datetime.now(),     # 신호 시각
    confidence=0.85,                     # 확신도 (0.0-1.0)
    indicators={                         # 패턴별 지표
        "volume_ratio": 2.5,
        "fill_ratio": 0.55,
    },
    reason="Vol 2.5x, Fill 55%"         # 감지 이유
)
```

## 기존 패턴

### Pattern A: 초단타 매수 추격 (하루 수십 회)

**설정**: `config.yaml`의 `patterns.pattern_a`

- 거래량 1.2배 이상
- BID 비율 45% 이상
- 가격 상승 0.1% 이상
- 10초 쿨다운

**사용 데이터**: `recent_ticks`

### Pattern B: 풀백 후 브레이크아웃 (하루 5회 이상)

**설정**: `config.yaml`의 `patterns.pattern_b`

- 1분 거래량 2.5배 이상
- 하락폭 -0.7% ~ -1.6%
- 조정 시간 15-40초
- 재돌파 고점의 99.6% 이상

**사용 데이터**: `minute_high`, `minute_volume`

### Pattern C: 급락 후 반등 (하루 3~10회)

**설정**: `config.yaml`의 `patterns.pattern_c`

- 낙폭 -2% 이상
- 회복 거래량 1.8배 이상
- 회복률 0.3% 이상
- 회복 시간 15초 이내

**사용 데이터**: `recent_price_high`, `recent_volume`

## 상태 관리

### 패턴 상태 확인

```python
state = manager.get_state_info()
# {
#   'A': {'pattern_type': 'A', 'last_entries': {...}},
#   'B': {'pattern_type': 'B', 'adjustment_starts': {...}},
#   'C': {'pattern_type': 'C', 'drop_starts': {...}, 'drop_lows': {...}},
# }
```

### 특정 티커의 상태 초기화

```python
# 모든 패턴에서 특정 티커의 상태 초기화
manager.reset_state("KRW-BTC")

# 모든 상태 초기화
manager.reset_state()
```

## 장점

1. **모듈화**: 각 패턴이 독립적인 파일로 분리
2. **확장성**: 새 패턴 추가 = 파일 1개만 추가
3. **유지보수**: 기존 패턴에 영향 없음
4. **자동 발견**: PatternManager가 자동으로 패턴 로드
5. **표준화**: BasePattern으로 일관된 인터페이스 제공
6. **디버깅**: 각 패턴의 상태 정보 조회 가능

## 마이그레이션 (기존 코드에서)

기존 `PatternDetector` 클래스 대신 `PatternManager`를 사용하세요:

```python
# 기존
detector = PatternDetector(ws_client, volume_analyzer)
signal = await detector.detect_pattern_a(ticker, price, ticks)

# 새로운 방식
manager = PatternManager(ws_client, volume_analyzer, patterns_config)
signal = await manager.detect_pattern("A", ticker, price, recent_ticks=ticks)
```
