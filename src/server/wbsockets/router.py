from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from server.core import sessions
from server.wbsockets.handlers.base import BaseWsHandler
from server.wbsockets.handlers.canvas import CanvasWsHandler
from server.wbsockets.handlers.lobby import LobbyWsHandler
from server.wbsockets.handlers.match import MatchWsHandler
from server.wbsockets.manager import room_key, manager
from shared.enums.ws import WsChannel, WsCloseCode, WsErrorCode
from shared.schemas.ws import (
    ConnectedMessage,
    ErrorMessage,
    PingMessage,
    PongMessage,
    WsUserInfo,
    client_message_adapter,
)

router = APIRouter()

REQUIRES_AUTH: set[WsChannel] = set(WsChannel)

CHANNEL_HANDLERS: dict[WsChannel, BaseWsHandler] = {
    WsChannel.CANVAS: CanvasWsHandler(),
    WsChannel.LOBBY: LobbyWsHandler(),
    WsChannel.MATCH: MatchWsHandler(),
}

def _error(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()

@router.websocket("/ws/{channel}")
async def ws_channel(
    websocket: WebSocket,
    channel: str,
    token: str = Query(default=""),
    lobby_id: str | None = Query(default=None),
    match_id: str | None = Query(default=None)
) -> None:
    try:
        ws_channel_enum = WsChannel(channel)
    except ValueError:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.NOT_FOUND)
        return

    session = await sessions.get_session(token)
    if ws_channel_enum in REQUIRES_AUTH and session is None:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.FORBIDDEN)
        return

    handler = CHANNEL_HANDLERS[ws_channel_enum]
    if ws_channel_enum == WsChannel.LOBBY:
        room_id = lobby_id
    elif ws_channel_enum == WsChannel.MATCH:
        room_id = match_id
    else:
        room_id = None

    if not await handler.validate_connect(room_id):
        await websocket.accept()
        await websocket.close(code=WsCloseCode.NOT_FOUND)
        return

    user = WsUserInfo(
        user_id=session["user_id"] if session else 0,
        nickname=session["nickname"] if session else "guest",
    )
    room = room_key(ws_channel_enum, room_id)

    await manager.connect(
        ws_channel_enum,
        websocket,
        user_id=user.user_id,
        nickname=user.nickname,
        channel_id=room_id,
        join_room=False,
    )
    await manager.send(websocket, ConnectedMessage(channel=ws_channel_enum, user=user).model_dump())
    await handler.on_connect(websocket, user, room, room_id)

    try:
        while True:
            try:
                data = await websocket.receive_json()
            except ValueError:
                await manager.send(websocket, _error(WsErrorCode.INVALID_JSON, "Сообщение не является корректным JSON"))
                continue
            try:
                message = client_message_adapter.validate_python(data)
            except ValidationError:
                await manager.send(
                    websocket,
                    _error(WsErrorCode.INVALID_MESSAGE, "Неизвестный тип или неверный формат сообщения"),
                )
                continue

            if isinstance(message, PingMessage):
                await manager.send(websocket, PongMessage().model_dump())
            else:
                await handler.on_message(websocket, user, message, room, room_id)
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
        await handler.on_disconnect(user, room, room_id)