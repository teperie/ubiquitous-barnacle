"""WebSocket client for real-time Upbit data"""
import json
import asyncio
from typing import Callable, List, Dict, Any, Optional
import websockets
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class UpbitWebSocketClient:
    """WebSocket client for Upbit real-time data streaming"""

    UPBIT_WS_URL = "wss://api.upbit.com/websocket/v1"

    def __init__(self):
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.is_running = False
        self.callbacks: Dict[str, List[Callable]] = {
            "ticker": [],
            "trade": [],
            "orderbook": []
        }

    def register_callback(self, event_type: str, callback: Callable):
        """
        Register a callback for specific event type

        Args:
            event_type: Type of event (ticker, trade, orderbook)
            callback: Async function to call when event occurs
        """
        if event_type in self.callbacks:
            self.callbacks[event_type].append(callback)
            logger.info(f"Registered callback for {event_type}")
        else:
            logger.warning(f"Unknown event type: {event_type}")

    def unregister_callback(self, event_type: str, callback: Callable):
        """Unregister a callback"""
        if event_type in self.callbacks and callback in self.callbacks[event_type]:
            self.callbacks[event_type].remove(callback)
            logger.info(f"Unregistered callback for {event_type}")

    async def connect(self, tickers: List[str], types: List[str] = None):
        """
        Connect to Upbit WebSocket

        Args:
            tickers: List of market tickers to subscribe (e.g., ["KRW-BTC", "KRW-ETH"])
            types: List of data types to receive (ticker, trade, orderbook)
        """
        if types is None:
            types = ["ticker"]

        try:
            self.websocket = await websockets.connect(self.UPBIT_WS_URL)
            self.is_running = True

            # Build subscription message
            subscribe_data = [
                {"ticket": "upbit-trading-bot"}
            ]

            for data_type in types:
                subscribe_data.append({
                    "type": data_type,
                    "codes": tickers,
                    "isOnlyRealtime": True
                })

            subscribe_data.append({"format": "DEFAULT"})

            # Send subscription
            await self.websocket.send(json.dumps(subscribe_data))
            logger.info(f"Connected to Upbit WebSocket for {tickers} with types {types}")

            # Start receiving messages
            await self._receive_messages()

        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            self.is_running = False

    async def _receive_messages(self):
        """Receive and process WebSocket messages"""
        try:
            while self.is_running and self.websocket:
                try:
                    message = await self.websocket.recv()

                    # Parse message
                    if isinstance(message, bytes):
                        data = json.loads(message.decode('utf-8'))
                    else:
                        data = json.loads(message)

                    # Determine message type and call callbacks
                    msg_type = data.get('type')

                    if msg_type == "ticker":
                        await self._handle_ticker(data)
                    elif msg_type == "trade":
                        await self._handle_trade(data)
                    elif msg_type == "orderbook":
                        await self._handle_orderbook(data)

                except websockets.exceptions.ConnectionClosed:
                    logger.warning("WebSocket connection closed")
                    break
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse WebSocket message: {e}")
                except Exception as e:
                    logger.error(f"Error processing WebSocket message: {e}")

        except Exception as e:
            logger.error(f"Error in receive_messages: {e}")
        finally:
            await self.disconnect()

    async def _handle_ticker(self, data: Dict[str, Any]):
        """Handle ticker data"""
        for callback in self.callbacks["ticker"]:
            try:
                await callback(data)
            except Exception as e:
                logger.error(f"Error in ticker callback: {e}")

    async def _handle_trade(self, data: Dict[str, Any]):
        """Handle trade data"""
        for callback in self.callbacks["trade"]:
            try:
                await callback(data)
            except Exception as e:
                logger.error(f"Error in trade callback: {e}")

    async def _handle_orderbook(self, data: Dict[str, Any]):
        """Handle orderbook data"""
        for callback in self.callbacks["orderbook"]:
            try:
                await callback(data)
            except Exception as e:
                logger.error(f"Error in orderbook callback: {e}")

    async def disconnect(self):
        """Disconnect from WebSocket"""
        self.is_running = False
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
            logger.info("Disconnected from Upbit WebSocket")

    def is_connected(self) -> bool:
        """Check if WebSocket is connected"""
        return self.is_running and self.websocket is not None


# Example usage for testing
async def example_ticker_callback(data: Dict[str, Any]):
    """Example callback for ticker data"""
    code = data.get('code')
    trade_price = data.get('trade_price')
    logger.info(f"Ticker Update: {code} = {trade_price:,} KRW")


async def main():
    """Example usage"""
    client = UpbitWebSocketClient()
    client.register_callback("ticker", example_ticker_callback)

    try:
        await client.connect(["KRW-BTC", "KRW-ETH"], types=["ticker"])
    except KeyboardInterrupt:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
