"""
Local TouchDesigner bridge.
Run this script on the same computer as TouchDesigner.
It maintains an outbound secure WebSocket connection to the public relay,
then forwards player selections to TouchDesigner over localhost OSC.
"""
import os, asyncio, json
import websockets
from pythonosc.udp_client import SimpleUDPClient

PUBLIC_URL = os.environ["PUBLIC_URL"].rstrip("/")
TD_TOKEN = os.environ["TD_TOKEN"]
TD_HOST = os.getenv("TD_OSC_HOST", "127.0.0.1")
TD_PORT = int(os.getenv("TD_OSC_PORT", "9000"))
OSC = SimpleUDPClient(TD_HOST, TD_PORT)
WS_URL = PUBLIC_URL.replace("https://", "wss://").replace("http://", "ws://") + "/ws/td?token=" + TD_TOKEN

def forward(message):
    season = message.get("season")
    if season in ("Spring", "Summer", "Autumn", "Winter"):
        index = ["Spring", "Summer", "Autumn", "Winter"].index(season)
        OSC.send_message("/season", season)
        OSC.send_message("/season/index", index)
    elif season == "ALL":
        OSC.send_message("/all", 1)

async def run():
    while True:
        try:
            print("Connecting to relay:", PUBLIC_URL)
            async with websockets.connect(WS_URL, ping_interval=20, ping_timeout=20) as ws:
                print("Connected. Waiting for player commands...")
                async for raw in ws:
                    data=json.loads(raw)
                    if data.get("type") in ("select","state"):
                        forward(data)
        except Exception as exc:
            print("Relay disconnected:", exc)
            await asyncio.sleep(3)

if __name__ == "__main__":
    asyncio.run(run())
