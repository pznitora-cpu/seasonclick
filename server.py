import os, asyncio, json, secrets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import Response
from pythonosc.udp_client import SimpleUDPClient
import qrcode, io

app = FastAPI(title="Four Seasons Public Relay")
TD_TOKEN = os.getenv("TD_TOKEN", "")
TD_HOST = os.getenv("TD_HOST", "127.0.0.1")
TD_PORT = int(os.getenv("TD_PORT", "9000"))
VALID = {"Spring": 0, "Summer": 1, "Autumn": 2, "Winter": 3}
players: set[WebSocket] = set()
td_clients: set[WebSocket] = set()
state = {"type": "state", "season": "Spring"}
lock = asyncio.Lock()

async def send_json_safe(ws: WebSocket, data: dict):
    try:
        await ws.send_text(json.dumps(data))
        return True
    except Exception:
        return False

async def broadcast(data: dict):
    dead=[]
    for ws in list(players):
        if not await send_json_safe(ws,data): dead.append(ws)
    for ws in dead: players.discard(ws)

async def push_to_td(data: dict):
    dead=[]
    for ws in list(td_clients):
        if not await send_json_safe(ws,data): dead.append(ws)
    for ws in dead: td_clients.discard(ws)

@app.get("/health")
async def health():
    return {"ok": True, "players": len(players), "touchdesigner_connected": len(td_clients)>0, "season": state["season"]}

@app.get("/qr.png")
async def qr_png():
    # Set PUBLIC_URL to the final HTTPS deployment address.
    url=os.getenv("PUBLIC_URL", "").rstrip("/")
    if not url:
        return Response("Set PUBLIC_URL to your deployed HTTPS URL",status_code=503)
    img=qrcode.make(url)
    buf=io.BytesIO(); img.save(buf,format="PNG")
    return Response(buf.getvalue(),media_type="image/png")

@app.websocket("/ws/player")
async def player_socket(ws: WebSocket):
    await ws.accept()
    players.add(ws)
    await send_json_safe(ws,state)
    await broadcast({"type":"players","count":len(players)})
    try:
        while True:
            msg=json.loads(await ws.receive_text())
            if msg.get("type")!="select": continue
            season=msg.get("season")
            if season not in VALID and season!="ALL": continue
            # Last action wins: all phones control one shared central visual output.
            state.update({"type":"state","season":season})
            command={"type":"select","season":season,"index":VALID.get(season,-1)}
            await push_to_td(command)
            await broadcast(state)
    except (WebSocketDisconnect, ValueError):
        pass
    finally:
        players.discard(ws)
        await broadcast({"type":"players","count":len(players)})

@app.websocket("/ws/td")
async def touchdesigner_socket(ws: WebSocket):
    token=ws.query_params.get("token","")
    if not TD_TOKEN or not secrets.compare_digest(token,TD_TOKEN):
        await ws.close(code=1008)
        return
    await ws.accept()
    td_clients.add(ws)
    await send_json_safe(ws,{"type":"state","season":state["season"],"index":VALID.get(state["season"],-1)})
    try:
        while True:
            # Keepalive/status messages from the local bridge.
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        td_clients.discard(ws)

app.mount("/",StaticFiles(directory="static",html=True),name="static")
