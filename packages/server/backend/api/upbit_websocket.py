"""
Upbit WebSocket API Client
Real-time tick data collection for ultra-fast scalping
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Callable, Any
from collections import defaultdict, deque
import websockets
from dataclasses import dataclass

from backend.utils.config import get_config

logger = logging.getLogger(__name__)


@dataclass
class TickData:
    """개별 체결 데이터"""
    ticker: str
    timestamp: datetime
    trade_price: float
    trade_volume: float
    ask_bid: str  # 'ASK' or 'BID'
    sequential_id: int


@dataclass
class AggregatedTick:
    """5초 집계 데이터"""
    ticker: str
    timestamp: datetime
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float
    trade_count: int
    buy_volume: float
    sell_volume: float

    @property
    def fill_ratio(self) -> float:
        """매수량 비율 (0.0 ~ 1.0)"""
        total = self.buy_volume + self.sell_volume
        if total == 0:
            return 0.5
        return self.buy_volume / total

    @property
    def volume_ratio(self) -> float:
        """거래량 비율"""
        return self.volume


class UpbitWebSocketClient:
    """Upbit WebSocket 클라이언트"""

    def __init__(self):
        self.ws = None  # Public WebSocket (trade ticks)
        self.ws_private = None  # Private WebSocket (myAsset)
        self.subscribed_tickers: List[str] = []

        # Configuration (load from config.yaml)
        ws_config = get_config("websocket", {})
        tick_buffer_size = ws_config.get("tick_buffer_size", 1000)
        agg_buffer_size = ws_config.get("aggregated_buffer_size", 100)
        minute_buffer_size = ws_config.get("minute_buffer_size", 240)

        # 틱 데이터 버퍼 (각 코인별로 5초 윈도우 내 틱 저장)
        self.tick_buffer: Dict[str, deque] = defaultdict(lambda: deque(maxlen=tick_buffer_size))

        # 5초 집계 데이터 저장
        self.aggregated_ticks: Dict[str, deque] = defaultdict(lambda: deque(maxlen=agg_buffer_size))

        # 1분 OHLCV 데이터 저장 (보조용)
        self.minute_ohlcv: Dict[str, deque] = defaultdict(lambda: deque(maxlen=minute_buffer_size))

        # 마지막 5초 윈도우 종료 시간 (각 코인별)
        self.last_window_close: Dict[str, datetime] = {}

        # 콜백 함수 등록
        self.on_tick: Optional[Callable[[TickData], None]] = None
        self.on_aggregated: Optional[Callable[[AggregatedTick], None]] = None
        self.on_myasset: Optional[Callable[[Dict], None]] = None  # MyAsset 콜백

        # 연결 상태
        self.is_connected = False
        self.is_private_connected = False
        self.last_pong = datetime.now()
        self.last_private_pong = datetime.now()

        # 비동기 작업
        self.reconnect_task: Optional[asyncio.Task] = None
        self.heartbeat_task: Optional[asyncio.Task] = None
        self.receive_task: Optional[asyncio.Task] = None
        self.private_reconnect_task: Optional[asyncio.Task] = None
        self.private_heartbeat_task: Optional[asyncio.Task] = None
        self.private_receive_task: Optional[asyncio.Task] = None

        # Timeouts and intervals
        self.ping_interval = ws_config.get("ping_interval", 120)
        self.heartbeat_interval = ws_config.get("heartbeat_interval", 60)
        self.reconnect_initial_delay = ws_config.get("reconnect_initial_delay", 5)
        self.reconnect_max_delay = ws_config.get("reconnect_max_delay", 60)
        self.aggregation_window = ws_config.get("aggregation_window", 5)
        self.message_log_threshold = ws_config.get("message_log_threshold", 200)

        logger.info("UpbitWebSocketClient initialized")

    async def connect(self, codes: List[str], api_client=None) -> bool:
        """
        WebSocket 연결 (논블로킹)

        Args:
            codes: 구독할 코인 목록 (e.g., ["KRW-BTC", "KRW-ETH"])
            api_client: UpbitClient for JWT token generation (private WebSocket)

        Returns:
            연결 성공 여부 (즉시 반환)
        """
        if self.is_connected:
            logger.warning("[WebSocket] Already connected")
            return True

        try:
            uri = "wss://api.upbit.com/websocket/v1"

            # WebSocket 연결 시작 (블로킹 방지)
            self.ws = await websockets.connect(uri)
            self.is_connected = True
            self.subscribed_tickers = codes

            logger.info(f"[WebSocket] Connected to {uri}")

            # 구독 메시지 전송
            await self._subscribe(codes)

            # 메시지 수신 루프를 별도 태스크로 실행 (논블로킹)
            self.receive_task = asyncio.create_task(self._receive_loop())

            # 재연결 루프 시작 (연결이 끊기면 자동 재연결)
            self.reconnect_task = asyncio.create_task(self._reconnect_loop(codes))

            # Heartbeat 루프 시작 (서버 idle 연결 종료 방지)
            self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())

            # Private WebSocket 연결 (myAsset용)
            if api_client:
                jwt_token = api_client.get_jwt_token()
                if jwt_token:
                    asyncio.create_task(self._connect_private(jwt_token))
                else:
                    logger.warning("[WebSocket] JWT token not available - myAsset disabled")

            return True

        except Exception as e:
            logger.error(f"[WebSocket] Connection error: {str(e)}")
            self.is_connected = False
            return False

    async def _subscribe(self, codes: List[str]) -> None:
        """코인 구독 (trade ticks)"""
        if not self.ws:
            return

        try:
            # Upbit WebSocket 구독 메시지 형식 (정확한 Upbit API 스펙)
            # Ticket object (필수) + Data type object + Format object
            subscription_message = [
                {"ticket": "trading_bot"},
                {"type": "trade", "codes": codes},  # 체결 데이터 (가장 낮은 지연)
                {"format": "SIMPLE"}  # 간소화 형식 (대역폭 절약)
            ]

            await self.ws.send(json.dumps(subscription_message))
            logger.info(f"[WebSocket] Subscribed to {len(codes)} coins: {codes[:5]}...")

        except Exception as e:
            logger.error(f"[WebSocket] Subscription error: {str(e)}")

    async def _subscribe_private(self) -> None:
        """private WebSocket - myAsset 구독 (codes 파라미터 없음!)"""
        if not self.ws_private:
            return

        try:
            # MyAsset은 codes 파라미터를 지원하지 않음
            subscription_message = [
                {"ticket": "myasset_monitor"},
                {"type": "myAsset"}
            ]

            await self.ws_private.send(json.dumps(subscription_message))
            logger.info("[WebSocket-Private] Subscribed to myAsset stream")

        except Exception as e:
            logger.error(f"[WebSocket-Private] Subscription error: {str(e)}")

    async def _receive_loop(self) -> None:
        """메시지 수신 루프"""
        import websockets

        ping_interval = 120  # Upbit 120초 타임아웃
        last_ping = datetime.now()

        try:
            while self.is_connected:
                try:
                    # 타임아웃: 메시지가 없으면 PING 전송
                    message = await asyncio.wait_for(self.ws.recv(), timeout=ping_interval)

                    # 메시지 파싱 및 처리
                    await self._process_message(message)

                except asyncio.TimeoutError:
                    # PING 전송
                    try:
                        await self.ws.send("PING")
                        last_ping = datetime.now()
                        logger.debug("[WebSocket] PING sent")
                    except Exception as e:
                        logger.error(f"[WebSocket] PING error: {str(e)}")
                        self.is_connected = False
                        break

        except asyncio.CancelledError:
            logger.info("[WebSocket] Receive loop cancelled")
            self.is_connected = False
        except websockets.exceptions.ConnectionClosed as e:
            # WebSocket 정상 종료 (1000) 또는 비정상 종료
            if e.rcvd and e.rcvd.code == 1000:
                logger.info(f"[WebSocket] Connection closed normally (code: {e.rcvd.code})")
            else:
                logger.warning(f"[WebSocket] Connection closed abnormally: {e}")
            self.is_connected = False
        except Exception as e:
            logger.error(f"[WebSocket] Receive loop error: {str(e)}")
            self.is_connected = False

    async def _process_message(self, message) -> None:
        """메시지 처리"""
        try:
            # 바이트 메시지를 문자열로 변환
            if isinstance(message, bytes):
                try:
                    message = message.decode('utf-8')
                except UnicodeDecodeError:
                    logger.debug(f"[WebSocket] Failed to decode bytes message: {message[:50]}")
                    return

            # 모든 수신 메시지 로깅 (디버깅용)
            if isinstance(message, str):
                if len(message) < 200:
                    logger.info(f"[WebSocket] Received: {message[:100]}")
                elif "trade" in message:
                    # 긴 trade 메시지도 로깅
                    logger.debug(f"[WebSocket] Received trade tick: {message[:150]}")

            # 텍스트 메시지 체크 (PING/PONG 또는 UP 상태)
            if isinstance(message, str):
                if message == "PONG":
                    self.last_pong = datetime.now()
                    logger.debug("[WebSocket] PONG received")
                    return
                elif message == "PING":
                    # 서버의 PING에 응답
                    try:
                        await self.ws.send("PONG")
                        logger.debug("[WebSocket] PONG sent")
                    except Exception as e:
                        logger.error(f"[WebSocket] PONG send error: {str(e)}")
                    return

            # JSON 파싱
            data = json.loads(message)

            # 상태 메시지 체크
            if isinstance(data, dict) and "status" in data:
                if data["status"] == "UP":
                    self.last_pong = datetime.now()
                    logger.debug("[WebSocket] UP status received (heartbeat)")
                    return
                else:
                    logger.debug(f"[WebSocket] Status message: {data['status']}")
                    return

            # 데이터 타입 확인
            if isinstance(data, dict):
                # myAsset 데이터 확인
                if data.get("type") == "myAsset" and "assets" in data:
                    # 자산 데이터
                    await self._process_myasset(data)
                # SIMPLE 형식: {"cd": "KRW-BTC", "tp": 123456, "tv": 0.1, "ab": "BID", "sid": 123, ...}
                elif "cd" in data and "tp" in data and "tv" in data:
                    # 체결 데이터
                    await self._process_trade_tick_simple(data)
                elif "error" in data:
                    logger.warning(f"[WebSocket] Error message: {data}")
                else:
                    logger.debug(f"[WebSocket] Dict message: {data}")
            elif isinstance(data, list):
                # 배열 형식 (DEFAULT 포맷)
                if len(data) >= 5:
                    await self._process_trade_tick(data)

        except json.JSONDecodeError as e:
            logger.debug(f"[WebSocket] JSON decode error: {str(e)}")
        except Exception as e:
            logger.error(f"[WebSocket] Message processing error: {str(e)}")

    async def _process_trade_tick_simple(self, data: dict) -> None:
        """SIMPLE 형식 체결 데이터 처리

        SIMPLE 형식: abbreviated keys
        - cd: code (ticker)
        - tp: trade price
        - tv: trade volume
        - ab: ask/bid (BID or ASK)
        - sid: sequential id
        """
        try:
            ticker = data.get("cd")  # 코드
            trade_price = float(data.get("tp", 0))  # 체결가
            trade_volume = float(data.get("tv", 0))  # 체결량
            ask_bid = data.get("ab", "BID")  # ASK/BID
            sequential_id = int(data.get("sid", 0))  # 연속 ID

            # TickData 생성
            tick = TickData(
                ticker=ticker,
                timestamp=datetime.now(),
                trade_price=trade_price,
                trade_volume=trade_volume,
                ask_bid=ask_bid,
                sequential_id=sequential_id
            )

            # 버퍼에 저장
            self.tick_buffer[ticker].append(tick)

            # 콜백 호출
            if self.on_tick:
                self.on_tick(tick)

            # 5초 윈도우 집계
            await self._aggregate_5sec(ticker)

        except Exception as e:
            logger.debug(f"[WebSocket] SIMPLE format tick processing error: {str(e)}")

    async def _process_trade_tick(self, data: list) -> None:
        """DEFAULT/배열 형식 체결 데이터 처리"""
        try:
            # 배열 형식 파싱
            ticker = data[0]  # 코드
            trade_price = float(data[1])  # 체결가
            trade_volume = float(data[2])  # 체결량
            ask_bid = data[3]  # ASK/BID
            sequential_id = int(data[4])  # 연속 ID

            # TickData 생성
            tick = TickData(
                ticker=ticker,
                timestamp=datetime.now(),
                trade_price=trade_price,
                trade_volume=trade_volume,
                ask_bid=ask_bid,
                sequential_id=sequential_id
            )

            # 버퍼에 저장
            self.tick_buffer[ticker].append(tick)

            # 콜백 호출
            if self.on_tick:
                self.on_tick(tick)

            # 5초 윈도우 집계
            await self._aggregate_5sec(ticker)

        except Exception as e:
            logger.debug(f"[WebSocket] Array format tick processing error: {str(e)}")

    async def _aggregate_5sec(self, ticker: str) -> None:
        """5초 윈도우 집계"""
        try:
            current_time = datetime.now()
            buffer = self.tick_buffer[ticker]

            if not buffer:
                return

            # 현재 시간의 5초 윈도우 계산
            window_key = (current_time.timestamp() // 5) * 5

            # 이전 윈도우와 다르면 새로운 집계 생성
            last_window = self.last_window_close.get(ticker)

            if last_window is None or (current_time.timestamp() - last_window.timestamp()) >= 5:
                # 모든 틱 데이터 집계
                if buffer:
                    open_price = buffer[0].trade_price
                    close_price = buffer[-1].trade_price
                    high_price = max(t.trade_price for t in buffer)
                    low_price = min(t.trade_price for t in buffer)

                    volume = sum(t.trade_volume for t in buffer)
                    buy_volume = sum(t.trade_volume for t in buffer if t.ask_bid == 'BID')
                    sell_volume = sum(t.trade_volume for t in buffer if t.ask_bid == 'ASK')

                    aggregated = AggregatedTick(
                        ticker=ticker,
                        timestamp=current_time,
                        open_price=open_price,
                        high_price=high_price,
                        low_price=low_price,
                        close_price=close_price,
                        volume=volume,
                        trade_count=len(buffer),
                        buy_volume=buy_volume,
                        sell_volume=sell_volume
                    )

                    # 저장
                    self.aggregated_ticks[ticker].append(aggregated)
                    self.last_window_close[ticker] = current_time

                    # 콜백 호출
                    if self.on_aggregated:
                        self.on_aggregated(aggregated)

                    logger.debug(
                        f"[TICK-5S] {ticker} | Vol: {volume:.2f} | "
                        f"O:{open_price:.0f} H:{high_price:.0f} L:{low_price:.0f} C:{close_price:.0f} | "
                        f"Fill: {aggregated.fill_ratio*100:.1f}%"
                    )

        except Exception as e:
            logger.debug(f"[WebSocket] Aggregation error: {str(e)}")

    async def _process_myasset(self, data: dict) -> None:
        """내 자산(myAsset) 데이터 처리"""
        try:
            if not self.on_myasset:
                return

            # myAsset 데이터 구조
            # {
            #   "type": "myAsset",
            #   "assets": [
            #     {
            #       "currency": "KRW",
            #       "balance": 1386929.37231066771348207123,
            #       "locked": 10329.670127489597585685
            #     }
            #   ],
            #   ...
            # }

            logger.info(f"[WebSocket] MyAsset update received")

            # 콜백 호출 (자산 데이터 전체 전달)
            self.on_myasset(data)

        except Exception as e:
            logger.error(f"[WebSocket] MyAsset processing error: {str(e)}")

    async def unsubscribe(self, codes: List[str]) -> None:
        """구독 해제"""
        if not self.ws:
            return

        try:
            unsubscribe_message = [
                {"ticket": "trading_bot"},
                {"type": "trade", "codes": codes},
                {"format": "SIMPLE"}
            ]

            await self.ws.send(json.dumps(unsubscribe_message))
            logger.info(f"[WebSocket] Unsubscribed from {codes}")

        except Exception as e:
            logger.error(f"[WebSocket] Unsubscribe error: {str(e)}")

    async def _heartbeat_loop(self) -> None:
        """주기적 heartbeat 전송 - Upbit 서버의 idle 연결 종료 방지"""
        while self.is_connected:
            try:
                await asyncio.sleep(60)  # 60초마다 heartbeat

                if not self.is_connected or not self.ws:
                    break

                # Ping 메시지 전송
                try:
                    await self.ws.send("PING")
                    logger.debug("[WebSocket] PING sent (heartbeat)")
                except Exception as e:
                    logger.warning(f"[WebSocket] Failed to send heartbeat: {str(e)}")
                    break

            except asyncio.CancelledError:
                logger.info("[WebSocket] Heartbeat loop cancelled")
                break
            except Exception as e:
                logger.error(f"[WebSocket] Heartbeat loop error: {str(e)}")
                await asyncio.sleep(5)

    async def _reconnect_loop(self, codes: List[str]) -> None:
        """자동 재연결 루프 (연결이 끊기면 자동으로 재연결)"""
        reconnect_delay = 5  # 초기 재연결 대기 시간
        max_delay = 60  # 최대 재연결 대기 시간

        while True:
            try:
                # 연결이 끊기면 대기
                while self.is_connected:
                    await asyncio.sleep(1)

                # 연결이 끊겼으면 재연결 시도
                if not self.is_connected:
                    logger.warning(f"[WebSocket] Connection lost, reconnecting in {reconnect_delay}s...")
                    await asyncio.sleep(reconnect_delay)

                    logger.info("[WebSocket] Attempting to reconnect...")
                    try:
                        uri = "wss://api.upbit.com/websocket/v1"
                        self.ws = await websockets.connect(uri)
                        self.is_connected = True
                        self.subscribed_tickers = codes

                        logger.info(f"[WebSocket] Reconnected to {uri}")

                        # 구독 메시지 전송
                        await self._subscribe(codes)

                        # 메시지 수신 루프 다시 시작
                        asyncio.create_task(self._receive_loop())

                        # 성공하면 초기 값으로 리셋
                        reconnect_delay = 5
                        logger.info("[WebSocket] Reconnected successfully")

                    except Exception as e:
                        # 재연결 실패시 대기 시간 증가 (지수 백오프)
                        reconnect_delay = min(reconnect_delay * 2, max_delay)
                        logger.warning(f"[WebSocket] Reconnect failed: {str(e)}, next try in {reconnect_delay}s")

            except asyncio.CancelledError:
                logger.info("[WebSocket] Reconnect loop cancelled")
                break
            except Exception as e:
                logger.error(f"[WebSocket] Reconnect loop error: {str(e)}")
                await asyncio.sleep(reconnect_delay)

    async def _connect_private(self, jwt_token: str) -> None:
        """
        Private WebSocket 연결 (myAsset용)

        Args:
            jwt_token: JWT token for authentication
        """
        if self.is_private_connected:
            logger.warning("[WebSocket-Private] Already connected")
            return

        reconnect_delay = self.reconnect_initial_delay

        while not self.is_private_connected:
            try:
                uri = "wss://api.upbit.com/websocket/v1/private"
                headers = {"Authorization": f"Bearer {jwt_token}"}

                self.ws_private = await websockets.connect(uri, extra_headers=headers)
                self.is_private_connected = True
                reconnect_delay = self.reconnect_initial_delay

                logger.info(f"[WebSocket-Private] Connected to {uri}")

                # Subscribe to myAsset
                await self._subscribe_private()

                # Initial delay handling (Upbit spec: data might be delayed 5s on first connection)
                logger.info("[WebSocket-Private] Waiting 5s for initial myAsset data...")
                await asyncio.sleep(5)
                logger.info("[WebSocket-Private] Initial delay complete, starting message loop")

                # Message receive loop
                self.private_receive_task = asyncio.create_task(self._receive_loop_private())
                self.private_reconnect_task = asyncio.create_task(self._reconnect_loop_private(jwt_token))
                self.private_heartbeat_task = asyncio.create_task(self._heartbeat_loop_private())

                return

            except Exception as e:
                logger.warning(f"[WebSocket-Private] Connection failed: {str(e)}")
                self.is_private_connected = False
                logger.info(f"[WebSocket-Private] Reconnecting in {reconnect_delay}s...")
                await asyncio.sleep(reconnect_delay)

                # Exponential backoff
                reconnect_delay = min(reconnect_delay * 1.5, self.reconnect_max_delay)

    async def _receive_loop_private(self) -> None:
        """Private WebSocket message receive loop"""
        ping_interval = 120
        last_ping = datetime.now()

        try:
            while self.is_private_connected:
                try:
                    message = await asyncio.wait_for(self.ws_private.recv(), timeout=ping_interval)
                    await self._process_message_private(message)

                except asyncio.TimeoutError:
                    try:
                        await self.ws_private.send("PING")
                        last_ping = datetime.now()
                        logger.debug("[WebSocket-Private] PING sent")
                    except Exception as e:
                        logger.error(f"[WebSocket-Private] PING error: {str(e)}")
                        self.is_private_connected = False
                        break

        except asyncio.CancelledError:
            logger.info("[WebSocket-Private] Receive loop cancelled")
            self.is_private_connected = False
        except websockets.exceptions.ConnectionClosed as e:
            if e.rcvd and e.rcvd.code == 1000:
                logger.info(f"[WebSocket-Private] Connection closed normally (code: {e.rcvd.code})")
            else:
                logger.warning(f"[WebSocket-Private] Connection closed abnormally: {e}")
            self.is_private_connected = False
        except Exception as e:
            logger.error(f"[WebSocket-Private] Receive loop error: {str(e)}")
            self.is_private_connected = False

    async def _process_message_private(self, message: str) -> None:
        """Process myAsset message from private WebSocket"""
        try:
            if message == "PONG":
                self.last_private_pong = datetime.now()
                logger.debug("[WebSocket-Private] PONG received")
                return

            data = json.loads(message)

            # Handle error messages
            if "error" in data:
                logger.warning(f"[WebSocket-Private] Error message: {data['error']}")
                return

            # Handle myAsset data
            if data.get("type") == "myAsset":
                await self._process_myasset(data)

        except json.JSONDecodeError as e:
            logger.error(f"[WebSocket-Private] JSON decode error: {str(e)}")
        except Exception as e:
            logger.error(f"[WebSocket-Private] Message processing error: {str(e)}")

    async def _process_myasset(self, data: dict) -> None:
        """
        Process myAsset data and trigger callback

        myAsset structure:
        {
            "type": "myAsset",
            "asset_uuid": "...",
            "assets": [
                {
                    "currency": "KRW",
                    "balance": 1000000.0,
                    "locked": 0.0
                },
                ...
            ],
            "asset_timestamp": 1710146517259,
            "timestamp": 1710146517267,
            "stream_type": "REALTIME"
        }
        """
        try:
            if not self.on_myasset:
                return

            logger.debug(f"[WebSocket-Private] MyAsset update: {len(data.get('assets', []))} assets")
            self.on_myasset(data)

        except Exception as e:
            logger.error(f"[WebSocket-Private] MyAsset processing error: {str(e)}")

    async def _heartbeat_loop_private(self) -> None:
        """Private WebSocket heartbeat loop"""
        try:
            while self.is_private_connected:
                try:
                    await asyncio.sleep(self.heartbeat_interval)
                    if self.ws_private:
                        await self.ws_private.send("PING")
                        logger.debug("[WebSocket-Private] Heartbeat PING sent")
                except Exception as e:
                    logger.error(f"[WebSocket-Private] Heartbeat error: {str(e)}")

        except asyncio.CancelledError:
            logger.info("[WebSocket-Private] Heartbeat loop cancelled")

    async def _reconnect_loop_private(self, jwt_token: str) -> None:
        """Private WebSocket reconnect loop"""
        while self.is_private_connected:
            try:
                await asyncio.sleep(1)  # Check every second

                # If connection lost, attempt reconnect
                if not self.is_private_connected:
                    logger.info("[WebSocket-Private] Connection lost, attempting reconnect...")
                    await self._connect_private(jwt_token)
                    return

            except asyncio.CancelledError:
                logger.info("[WebSocket-Private] Reconnect loop cancelled")
                break
            except Exception as e:
                logger.error(f"[WebSocket-Private] Reconnect loop error: {str(e)}")
                await asyncio.sleep(1)

    async def disconnect(self) -> None:
        """연결 종료 (public + private)"""
        self.is_connected = False
        self.is_private_connected = False

        try:
            # 모든 백그라운드 루프 취소 (public)
            if self.heartbeat_task:
                self.heartbeat_task.cancel()
            if self.reconnect_task:
                self.reconnect_task.cancel()
            if self.receive_task:
                self.receive_task.cancel()

            if self.ws:
                await self.ws.close()
                logger.info("[WebSocket] Public WebSocket disconnected")

            # 모든 백그라운드 루프 취소 (private)
            if self.private_heartbeat_task:
                self.private_heartbeat_task.cancel()
            if self.private_reconnect_task:
                self.private_reconnect_task.cancel()
            if self.private_receive_task:
                self.private_receive_task.cancel()

            if self.ws_private:
                await self.ws_private.close()
                logger.info("[WebSocket-Private] Private WebSocket disconnected")

        except Exception as e:
            logger.error(f"[WebSocket] Disconnect error: {str(e)}")

    async def close(self) -> None:
        """연결 종료 (disconnect의 별칭)"""
        await self.disconnect()

    def get_latest_ticks(self, ticker: str, count: int = 100) -> List[TickData]:
        """최근 틱 데이터 조회"""
        buffer = self.tick_buffer[ticker]
        return list(buffer)[-count:] if buffer else []

    def get_aggregated_ticks(self, ticker: str, count: int = 60) -> List[AggregatedTick]:
        """5초 집계 데이터 조회"""
        aggregated = self.aggregated_ticks[ticker]
        return list(aggregated)[-count:] if aggregated else []

    def get_fill_ratio(self, ticker: str) -> float:
        """현재 매수 비율 (최근 5초)"""
        aggregated = self.aggregated_ticks[ticker]
        if aggregated:
            return aggregated[-1].fill_ratio
        return 0.5

    def get_volume_surge(self, ticker: str, window_seconds: int = 5) -> float:
        """거래량 급증 배수 (현재 vs 평균)"""
        ticks = self.get_latest_ticks(ticker, count=100)

        if len(ticks) < 20:
            return 1.0

        # 최근 5초 거래량
        recent_volume = sum(t.trade_volume for t in ticks[-10:])

        # 이전 거래량 평균
        if len(ticks) > 10:
            prev_volume = sum(t.trade_volume for t in ticks[:-10]) / (len(ticks) - 10)
        else:
            prev_volume = recent_volume

        if prev_volume == 0:
            return 1.0

        return recent_volume / prev_volume


# 글로벌 WebSocket 인스턴스
_websocket_client: Optional[UpbitWebSocketClient] = None


def get_websocket_client() -> UpbitWebSocketClient:
    """WebSocket 클라이언트 싱글톤"""
    global _websocket_client
    if _websocket_client is None:
        _websocket_client = UpbitWebSocketClient()
    return _websocket_client
