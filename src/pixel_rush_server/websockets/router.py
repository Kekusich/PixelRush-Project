from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pixel_rush_server.websockets.manager import manager

router = APIRouter()
VALID_CHANNELS = {"canvas", "lobby", "match"}

@router.websocket("/ws/{channel}")
async def ws_channel(websocket: WebSocket, channel: str) -> None:
    if channel not in VALID_CHANNELS:
        await websocket.close(code=4404)
        return
    await manager.connect(channel, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            await manager.broadcast(channel, data)
    except WebSocketDisconnect:
        manager.disconnect(channel, websocket)