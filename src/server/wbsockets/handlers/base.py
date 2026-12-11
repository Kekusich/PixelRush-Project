from fastapi import WebSocket

from shared.schemas.ws import WsUserInfo

class BaseWsHandler:
    async def validate_connect(self, room_id: str | None) -> bool:
        return True

    async def on_connect(self, websocket: WebSocket, user: WsUserInfo, room: str, room_id: str | None) -> None:
        pass

    async def on_message(self, websocket: WebSocket, user: WsUserInfo, message: object, room: str, room_id: str | None) -> None:
        pass

    async def on_disconnect(self, user: WsUserInfo, room: str, room_id: str | None) -> None:
        pass