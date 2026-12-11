from fastapi import APIRouter, Depends

from server.api.deps import get_current_session
from server.exceptions.canvas import CanvasNotStartedError
from server.services.canvas_service import canvas_service

router = APIRouter()


@router.get("/ping")
async def ping() -> dict:
    return {"ping": "pong"}


@router.get("/state")
async def canvas_state(_: dict = Depends(get_current_session)) -> dict:
    if not canvas_service.started:
        raise CanvasNotStartedError
    payload = canvas_service.board_init_payload()
    payload.pop("type", None)
    return payload
