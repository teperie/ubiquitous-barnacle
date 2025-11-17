# 내 자산 (MyAsset)

내 자산 데이터를 WebSocket으로 수신하기 위한 요청 및 구독 데이터 예시를 제공합니다.

## 내 자산 실시간 스트림 전송 방식 안내

내 자산 데이터는 실제 자산에 변동이 발생할 때만 실시간 스트림으로 전송됩니다. 따라서 **연결 후 자산 변동이 없으면 데이터 수신이 이루어지지 않는 것이 정상**입니다. [WebSocket 사용 안내의 연결 유지 항목](/kr/reference/websocket-guide)를 참고하여 데이터 미전송시에도 연결이 유지되도록 클라이언트 구현을 확인하세요.

> ⚠️ 내 자산 WebSocket 스트림 최초 이용시 주의사항  
> 최초 구독 시 자산 변동 여부와 상관없이 수분간 데이터 수신이 지연될 수 있습니다.  
> 계정 최초 1회 연결 후 재연결을 통해 **데이터 수신 확인 후 사용**하시기 바랍니다.  
> 예: 2025-05-01 00:00 최초 연결 시 자산 변동이 있어도 00:05부터 데이터 전송 가능. 00:10 재접속 시 즉시 데이터 수신 가능.

## Request 메세지 형식

WebSocket 연결 후, 아래 JSON Object를 생성하여 Data Type Object로 포함해 전송합니다. 전체 요청 메세지 명세는 [WebSocket 사용 안내](/kr/reference/websocket-guide)를 참고하세요.

> ⚠️ 내 자산 타입 데이터 구독 요청은 페어 코드("codes") 파라미터를 지원하지 않습니다.  
> 포함 시 "WRONG_FORMAT" 에러 발생.

| 필드명 | 타입 | 내용 | 필수 여부 | 기본 값 |
|--------|------|------|------------|---------|
| type   | String | 데이터 타입 `myAsset` | Required | - |

### 예시

```json
// format - "DEFAULT"
[
  {
    "ticket": "0e66c0ac-7e13-43ef-91fb-2a87c2956c49"
  },
  {
    "type": "myAsset"
  }
]

// format - "JSON_LIST"
[
  {
    "ticket": "0e66c0ac-7e13-43ef-91fb-2a87c2956c49"
  },
  {
    "type": "myAsset"
  },
  {
    "format": "JSON_LIST"
  }
]
```

## 구독 데이터 명세

| 필드명 | 축약형 | 내용 | 타입 | 값 |
|--------|--------|------|------|----|
| type | ty | 타입 | String | `myAsset` |
| asset_uuid | astuid | 자산 고유 식별자 | String | - |
| assets | ast | 자산 목록 | List of Objects | - |
| assets.currency | ast.cu | 화폐 코드 | String | - |
| assets.balance | ast.b | 주문 가능 수량 | Double | - |
| assets.locked | ast.l | 주문 중 묶여있는 수량 | Double | - |
| asset_timestamp | asttms | 자산 타임스탬프 (ms) | Long | - |
| timestamp | tms | 타임스탬프 (ms) | Long | - |
| stream_type | st | 스트림 타입 | String | `REALTIME` |

### 예시

```json
// format - "DEFAULT"
{
  "type": "myAsset",
  "asset_uuid": "e635f223-1609-4969-8fb6-4376937baad6",
  "assets": [
    {
      "currency": "KRW",
      "balance": 1386929.37231066771348207123,
      "locked": 10329.670127489597585685
    }
  ],
  "asset_timestamp": 1710146517259,
  "timestamp": 1710146517267,
  "stream_type": "REALTIME"
}

// format - "JSON_LIST"
[
  {
    "type": "myAsset",
    "asset_uuid": "e635f223-1609-4969-8fb6-4376937baad6",
    "assets": [
      {
        "currency": "KRW",
        "balance": 1386929.37231066771348207123,
        "locked": 10329.670127489597585685
      }
    ],
    "asset_timestamp": 1710146517259,
    "timestamp": 1710146517267,
    "stream_type": "REALTIME"
  }
]
```
