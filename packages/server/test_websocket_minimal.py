#!/usr/bin/env python3
"""
Minimal WebSocket test - subscribe to Upbit and check if we receive ANY data
"""
import asyncio
import json
import websockets
import sys
from datetime import datetime

async def test_websocket():
    """Test Upbit WebSocket with minimal subscription"""

    uri = "wss://api.upbit.com/websocket/v1"

    # Test with just 1 coin to minimize load
    test_coins = ["KRW-BTC"]

    print(f"[{datetime.now()}] Connecting to {uri}")
    print(f"[{datetime.now()}] Test coins: {test_coins}")

    try:
        async with websockets.connect(uri) as ws:
            print(f"[{datetime.now()}] Connected!")

            # Send subscription
            subscription = [
                {"ticket": "test_bot"},
                {"type": "trade", "codes": test_coins},
                {"format": "SIMPLE"}
            ]

            print(f"[{datetime.now()}] Sending subscription: {json.dumps(subscription)}")
            await ws.send(json.dumps(subscription))

            print(f"[{datetime.now()}] Subscription sent!")
            print(f"[{datetime.now()}] Waiting for messages (timeout: 10 seconds)...")

            message_count = 0
            start_time = asyncio.get_event_loop().time()
            timeout_duration = 10

            try:
                while asyncio.get_event_loop().time() - start_time < timeout_duration:
                    try:
                        message = await asyncio.wait_for(ws.recv(), timeout=1)
                        message_count += 1

                        print(f"[{datetime.now()}] Message #{message_count}: {message[:100]}")

                        if message_count >= 10:
                            print(f"[{datetime.now()}] Received {message_count} messages. Test successful!")
                            break
                    except asyncio.TimeoutError:
                        continue

                if message_count == 0:
                    print(f"[{datetime.now()}] ERROR: NO MESSAGES RECEIVED!")
                    print(f"[{datetime.now()}] Upbit is not sending data for this subscription.")

            except Exception as e:
                print(f"[{datetime.now()}] Error during message receive: {str(e)}")

    except Exception as e:
        print(f"[{datetime.now()}] Connection error: {type(e).__name__}: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    print("=" * 80)
    print("UPBIT WEBSOCKET MINIMAL TEST")
    print("=" * 80)
    print()

    try:
        asyncio.run(test_websocket())
    except KeyboardInterrupt:
        print("\n[Interrupted by user]")
    except Exception as e:
        print(f"\n[Fatal error]: {str(e)}")
        sys.exit(1)
