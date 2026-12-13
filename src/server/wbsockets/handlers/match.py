from fastapi import WebSocket

from server.exceptions.match import (
    InvalidMoveError,
    MatchForbiddenError,
    MatchNotFoundError,
    NotYourTurnError,
)
from server.services.match_service import match_service
from server.wbsockets.handlers.base import BaseWsHandler
from server.wbsockets.manager import manager
from shared.enums.ws import WsErrorCode
from shared.schemas.match import (
    MatchStateMessage,
    MovePawnMessage,
    PlaceWallMessage,
    SurrenderMatchMessage,
)
from shared.schemas.ws import ErrorMessage, WsUserInfo


def _error(code: WsErrorCode, message: str) -> dict:
    return ErrorMessage(code=code, message=message).model_dump()


class MatchWsHandler(BaseWsHandler):
    async def validate_connect(self, room_id: str | None) -> bool:
        if not room_id:
            return False
        try:
            await match_service.get_match(room_id)
            return True
        except MatchNotFoundError:
            return False

    async def on_connect(self, websocket: WebSocket, user: WsUserInfo, room: str, room_id: str | None) -> None:
        if not room_id:
            return
        state = await match_service.get_match(room_id)
        if all(p.user_id != user.user_id for p in state.players):
            await manager.send(websocket, _error(WsErrorCode.FORBIDDEN, "Вы не участник этого матча"))
            await websocket.close()
            return
        manager.join_room(room, websocket)
        await manager.send(websocket, MatchStateMessage(match=state).model_dump())

    async def on_message(
        self, websocket: WebSocket, user: WsUserInfo, message: object, room: str, room_id: str | None
    ) -> None:
        if not room_id:
            return

        try:
            if isinstance(message, MovePawnMessage):
                state = await match_service.move_pawn(room_id, user.user_id, message.x, message.y)
                await manager.broadcast(room, MatchStateMessage(match=state).model_dump())

            elif isinstance(message, PlaceWallMessage):
                state = await match_service.place_wall(
                    room_id, user.user_id, message.x, message.y, message.orientation
                )
                await manager.broadcast(room, MatchStateMessage(match=state).model_dump())

            elif isinstance(message, SurrenderMatchMessage):
                updated = await match_service.remove_player(room_id, user.user_id)
                if updated is not None:
                    await manager.broadcast(room, MatchStateMessage(match=updated).model_dump())

            else:
                await manager.send(
                    websocket,
                    _error(WsErrorCode.WRONG_CHANNEL, "Сообщение разрешено только в канале match"),
                )

        except MatchNotFoundError as exc:
            await manager.send(websocket, _error(WsErrorCode.MATCH_NOT_FOUND, exc.message))
        except MatchForbiddenError as exc:
            await manager.send(websocket, _error(WsErrorCode.FORBIDDEN, exc.message))
        except NotYourTurnError as exc:
            await manager.send(websocket, _error(WsErrorCode.NOT_YOUR_TURN, exc.message))
        except InvalidMoveError as exc:
            await manager.send(websocket, _error(WsErrorCode.INVALID_MOVE, exc.message))

    async def on_disconnect(self, user: WsUserInfo, room: str, room_id: str | None) -> None:
        if not room_id:
            return
        updated = await match_service.remove_player(room_id, user.user_id)
        if updated is not None:
            await manager.broadcast(room, MatchStateMessage(match=updated).model_dump())
