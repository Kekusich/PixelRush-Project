from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from server.core import sessions
from server.services.canvas_service import canvas_service
from server.wbsockets.manager import manager
from shared.enums.ws import WsChannel, WsCloseCode, WsErrorCode
from shared.schemas.ws import (
    ConnectedMessage,
    ErrorMessage,
    PingMessage,
    PongMessage,
    UserJoinedMessage,
    UserLeftMessage,
    WsUserInfo,
    client_message_adapter,
)
from shared.schemas.canvas import PlacePixelMessage


router = APIRouter()

REQUIRES_AUTH: set[WsChannel] = set(WsChannel)
PRESENCE: set[WsChannel] = {WsChannel.LOBBY, WsChannel.MATCH}


async def _place_pixel(message: PlacePixelMessage, user: WsUserInfo, websocket: WebSocket) -> None:
    await canvas_service.place(websocket, user, x=message.x, y=message.y, color=message.color)


CANVAS_HANDLERS = {PlacePixelMessage: _place_pixel}


def _error(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()


@router.websocket("/ws/{channel}")
async def ws_channel(websocket: WebSocket, channel: str, token: str = Query(default="")) -> None:
    try:
        channel = WsChannel(channel)
    except ValueError:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.NOT_FOUND)
        return
    session = await sessions.get_session(token)
    if channel in REQUIRES_AUTH and session is None:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.FORBIDDEN)
        return

    user = WsUserInfo(
        user_id=session["user_id"] if session else 0,
        nickname=session["nickname"] if session else "guest",
    )

    await manager.connect(channel, websocket, user_id=user.user_id, nickname=user.nickname, join_room=False)
    await manager.send(websocket, ConnectedMessage(channel=channel, user=user).model_dump())

    if channel == WsChannel.CANVAS:
        if canvas_service.started:
            init_bytes = canvas_service.board_init_bytes()
            manager.join_room(channel, websocket)
            await manager.send_bytes(websocket, init_bytes)
        else:
            manager.join_room(channel, websocket)
            await manager.send(
                websocket,
                _error(WsErrorCode.SERVICE_UNAVAILABLE, "Сервис холста временно недоступен"),
            )
    else:
        manager.join_room(channel, websocket)
    if channel in PRESENCE:
        await manager.broadcast(channel, UserJoinedMessage(user=user).model_dump(), exclude=websocket)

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
                await manager.send(websocket, _error(WsErrorCode.INVALID_MESSAGE, "Неизвестный тип или неверный формат сообщения"))
                continue

            handler = CANVAS_HANDLERS.get(type(message))
            if handler is not None:
                if channel != WsChannel.CANVAS:
                    await manager.send(websocket, _error(WsErrorCode.WRONG_CHANNEL, "Сообщение разрешено только в канале canvas"))
                    continue
                await handler(message, user, websocket)
            elif isinstance(message, PingMessage):
                await manager.send(websocket, PongMessage().model_dump())
    except WebSocketDisconnect:
        pass
    finally:
        await manager.disconnect(websocket)
        if channel in PRESENCE:
            await manager.broadcast(channel, UserLeftMessage(user=user).model_dump())
