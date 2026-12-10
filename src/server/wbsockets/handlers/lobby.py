from fastapi import WebSocket

from server.exceptions.lobby import LobbyForbiddenError, LobbyNotFoundError, TeamFullError
from server.services.lobby_service import lobby_service
from server.wbsockets.handlers.base import BaseWsHandler
from server.wbsockets.manager import manager
from shared.enums.ws import WsErrorCode
from shared.schemas.lobby import (
    KickedFromLobbyMessage,
    KickPlayerMessage,
    LobbyStateMessage,
    SelectTeamMessage,
)
from shared.schemas.ws import ErrorMessage, WsUserInfo

def _error(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()

class LobbyWsHandler(BaseWsHandler):
    async def validate_connect(self, room_id: str | None) -> bool:
        if not room_id:
            return False
        try:
            await lobby_service.get_lobby(room_id)
            return True
        except LobbyNotFoundError:
            return False

    async def on_connect(self, websocket: WebSocket, user: WsUserInfo, room: str, room_id: str | None) -> None:
        if not room_id:
            return
        manager.join_room(room, websocket)
        state = await lobby_service.get_lobby(room_id)
        await manager.broadcast(room, LobbyStateMessage(lobby=state).model_dump())

    async def on_message(self, websocket: WebSocket, user: WsUserInfo, message: object, room: str, room_id: str | None) -> None:
        if not room_id:
            return

        try:
            if isinstance(message, SelectTeamMessage):
                state = await lobby_service.select_team(
                    lobby_id=room_id,
                    user_id=user.user_id,
                    nickname=user.nickname,
                    team=message.team,
                )
                await manager.broadcast(room, LobbyStateMessage(lobby=state).model_dump())

            elif isinstance(message, KickPlayerMessage):
                state = await lobby_service.kick_player(
                    lobby_id=room_id,
                    requester_id=user.user_id,
                    target_user_id=message.target_user_id,
                )
                await manager.kick_from_room(
                    room,
                    message.target_user_id,
                    KickedFromLobbyMessage(lobby_id=room_id).model_dump(),
                )
                if state is not None:
                    await manager.broadcast(room, LobbyStateMessage(lobby=state).model_dump())

            else:
                await manager.send(
                    websocket,
                    _error(WsErrorCode.WRONG_CHANNEL, "Сообщение разрешено только в канале lobby"),
                )

        except LobbyNotFoundError as exc:
            await manager.send(websocket, _error(WsErrorCode.LOBBY_NOT_FOUND, exc.message))
        except TeamFullError as exc:
            await manager.send(websocket, _error(WsErrorCode.TEAM_FULL, exc.message))
        except LobbyForbiddenError as exc:
            await manager.send(websocket, _error(WsErrorCode.FORBIDDEN, exc.message))

    async def on_disconnect(self, user: WsUserInfo, room: str, room_id: str | None) -> None:
        if not room_id:
            return
        updated_lobby = await lobby_service.remove_player(room_id, user.user_id)
        if updated_lobby is not None:
            await manager.broadcast(room, LobbyStateMessage(lobby=updated_lobby).model_dump())
