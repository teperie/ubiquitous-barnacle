# WebSocket 사용 및 에러 안내

업비트 WebSocket 연결 및 데이터 수신을 위한 사용 안내입니다.

---

## Endpoint

업비트 WebSocket Endpoint는 아래와 같습니다. 조회하고자 하는 데이터의 분류에 따라 세부 Endpoint가 구분됩니다.

> **시세(Quotation)**: wss://api.upbit.com/websocket/v1  
> **자산 및 주문(Exchange)**: wss://api.upbit.com/websocket/v1/private

---

## TLS

업비트 Open API는 TLS 1.2 이상만 지원합니다.  
TLS 1.2 미만은 지원되지 않으며, **TLS 1.3 권장**입니다.

---

## 인증

Exchange 데이터를 수신하기 위해  
`wss://api.upbit.com/websocket/v1/private` 로 연결하는 경우 인증이 필요합니다.

JWT 토큰을 Authorization 헤더에 포함해야 하며 Bearer 방식을 사용합니다.

> Authorization: Bearer eyJhb...d8sTw

### 주의
- 일부 WebSocket 클라이언트(wscat 등)는 커스텀 헤더를 지원하지 않음
- Exchange 데이터 수신 테스트가 불가능할 수 있음
- 필요 시 직접 구현 권장

---

## 요청 수 제한

WebSocket 요청 수 제한은 Rate Limits 문서를 참고.

---

## 에러 안내

에러 발생 시 JSON 형식으로 응답됩니다.

### Error Response
```json
{
  "error": {
    "name": "ERROR_CODE",
    "message": "ERROR_MESSAGE"
  }
}
```

### Example - INVALID_AUTH
```json
{
  "error": {
    "name": "INVALID_AUTH",
    "message": "인증 정보가 올바르지 않습니다."
  }
}
```

### 주요 에러 코드

| error.name     | 발생 이유 |
|---------------|----------|
| INVALID_AUTH  | 인증 정보 누락 또는 토큰 검증 실패 |
| WRONG_FORMAT  | 요청 형식 위반 |
| NO_TICKET     | ticket 필드 누락 |
| NO_TYPE       | type 필드 누락 |
| NO_CODES      | codes 필드 누락 |
| INVALID_PARAM | 필수 파라미터 누락 또는 미지원 값 |

---

## 데이터 항목

| type | 설명 | 지원 형식 |
|----|----|----|
| ticker | 현재가 | 스냅샷, 실시간 |
| trade | 체결 | 스냅샷, 실시간 |
| orderbook | 호가 | 스냅샷, 실시간 |
| candle.{unit} | 캔들 | 스냅샷, 실시간 |
| myAsset | 내 자산 | 실시간 |
| myOrder | 내 주문 | 실시간 |

---

## 데이터 유형

- **스냅샷**: 요청 시점의 데이터 1회 수신
- **실시간 스트림**: 연결 유지 중 지속 수신

---

## 요청 메시지 구조

요청 메시지는 JSON Array 형식.

### Ticket Object (배열 첫 요소)

| 필드 | 타입 | 필수 | 설명 |
|----|----|----|----|
| ticket | String | O | 고유 식별자(UUID 권장) |

### Data Type Object (2번째 요소부터)

| 필드 | 타입 | 필수 | 설명 |
|----|----|----|----|
| type | String | O | ticker, trade, orderbook, candle.{unit}, myAsset, myOrder |
| codes | Array | 조건 | 조회 페어 |
| level | String | 선택 | 호가 단위 |
| is_only_snapshot | Boolean | 선택 | 스냅샷만 |
| is_only_realtime | Boolean | 선택 | 실시간만 |

### Format Object (마지막 요소)

| 필드 | 타입 | 필수 | 설명 |
|----|----|----|----|
| format | String | O | DEFAULT, SIMPLE, JSON_LIST, SIMPLE_LIST |

---

## 요청 예제

### 단일 Ticker
```json
[
  {"ticket":"UUID"},
  {"type":"ticker","codes":["KRW-BTC"]}
]
```

### Trade + Orderbook (SIMPLE)
```json
[
  {"ticket":"UUID"},
  {"type":"trade","codes":["KRW-BTC","BTC-BCH"]},
  {"type":"orderbook","codes":["KRW-BTC","BTC-BCH"]},
  {"format":"SIMPLE"}
]
```

---

## 연결 관리

- Idle 120초 → 연결 종료
- PING/PONG 지원
- PING 메시지 전송 시 서버는 10초 간격으로 상태 응답

```shell
PING
{"status":"UP"}
```

---

## 압축

- RFC7692 압축 지원
- 클라이언트에서 자동 해제
- 별도 구현 불필요

---

## 연결 및 테스트

### wscat
```shell
npm install -g wscat
wscat -c wss://api.upbit.com/websocket/v1
```

### telsocket
```shell
telsocket -url wss://api.upbit.com/websocket/v1
```

### 예시 요청
```text
[{"ticket":"test"},{"type":"ticker","codes":["KRW-BTC"]}]
```

---

## 요청 예시 모음

- 체결 스트림  
  `[{"ticket":"UNIQUE"},{"type":"trade","codes":["KRW-BTC","BTC-XRP"]}]`

- 호가 스트림  
  `[{"ticket":"UNIQUE"},{"type":"orderbook","codes":["KRW-BTC","BTC-XRP"]}]`

- 복합 구독  
  `[{"ticket":"UNIQUE"},{"type":"trade","codes":["KRW-BTC"]},{"type":"orderbook","codes":["KRW-ETH"]}]`

---