from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from server.core import sessions
from server.wbsockets.manager import manager
from shared.enums.ws import WsChannel, WsCloseCode, WsErrorCode
from shared.schemas.ws import (
    ConnectedMessage,
    ErrorMessage,
    PixelPlacedMessage,
    PingMessage,
    PlacePixelMessage,
    PongMessage,
    UserJoinedMessage,
    UserLeftMessage,
    WsUserInfo,
    client_message_adapter,
)

router = APIRouter()

REQUIRES_AUTH: set[WsChannel] = set(WsChannel)
PRESENCE: set[WsChannel] = {WsChannel.LOBBY, WsChannel.MATCH} # Каналы в которые рассылаются user_joined/user_left
CANVAS_ONLY_TYPES = (PlacePixelMessage,) # Типы для холста


def _error(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()


@router.websocket("/ws/{channel}")
async def ws_channel(websocket: WebSocket, channel: str, token: str = Query(default="")) -> None:
    try:
        channel = WsChannel(channel)
    except ValueError:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.UNKNOWN_CHANNEL)
        return
    session = await sessions.get_session(token)
    if channel in REQUIRES_AUTH and session is None:
        await websocket.accept()
        await websocket.close(code=WsCloseCode.UNAUTHORIZED)
        return

    user = WsUserInfo(
        user_id=session["user_id"] if session else 0,
        nickname=session["nickname"] if session else "guest",
    )

    await manager.connect(channel, websocket, user_id=user.user_id, nickname=user.nickname)
    await manager.send(websocket, ConnectedMessage(channel=channel, user=user).model_dump())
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

            if isinstance(message, CANVAS_ONLY_TYPES):
                if channel != WsChannel.CANVAS:
                    await manager.send(websocket, _error(WsErrorCode.WRONG_CHANNEL, "Сообщение разрешено только в канале canvas"))
                    continue
                await manager.broadcast(
                    channel,
                    PixelPlacedMessage(x=message.x, y=message.y, color=message.color, user=user).model_dump(),
                )
            elif isinstance(message, PingMessage):
                await manager.send(websocket, PongMessage().model_dump())
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
        if channel in PRESENCE:
            await manager.broadcast(channel, UserLeftMessage(user=user).model_dump())
