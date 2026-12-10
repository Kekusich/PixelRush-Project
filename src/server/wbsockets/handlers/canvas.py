from fastapi import WebSocket

from server.services.canvas_service import canvas_service
from server.wbsockets.handlers.base import BaseWsHandler
from server.wbsockets.manager import manager
from shared.enums.ws import WsErrorCode
from shared.schemas.canvas import PlacePixelMessage
from shared.schemas.ws import ErrorMessage, WsUserInfo

class CanvasWsHandler(BaseWsHandler):
    async def on_connect(self, websocket: WebSocket, user: WsUserInfo, room: str, room_id: str | None) -> None:
        manager.join_room(room, websocket)
        if canvas_service.started:
            await manager.send_bytes(websocket, canvas_service.board_init_bytes())
        else:
            payload = ErrorMessage(
                code=WsErrorCode.SERVICE_UNAVAILABLE,
                message="Сервис холста временно недоступен",
            ).model_dump()
            await manager.send(websocket, payload)

    async def on_message(self, websocket: WebSocket, user: WsUserInfo, message: object, room: str, room_id: str | None) -> None:
        if not isinstance(message, PlacePixelMessage):
            payload = ErrorMessage(
                code=WsErrorCode.WRONG_CHANNEL,
                message="Сообщение разрешено только в канале canvas",
            ).model_dump()
            await manager.send(websocket, payload)
            return

        await canvas_service.place(websocket, user, x=message.x, y=message.y, color=message.color)
