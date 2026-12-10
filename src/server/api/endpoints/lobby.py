from fastapi import APIRouter, Depends, Query, status

from server.api.deps import get_current_session
from server.services.lobby_service import lobby_service
from shared.enums.lobby import LobbyFormat, LobbyMode
from shared.schemas.lobby import CreateLobbyRequest, LobbyListItem, LobbyStateResponse

router = APIRouter()


@router.get("", response_model=list[LobbyListItem])
async def list_lobbies(
    mode: LobbyMode | None = Query(default=None),
    format: LobbyFormat | None = Query(default=None),
    _: dict = Depends(get_current_session),
) -> list[LobbyListItem]:
    return await lobby_service.list_lobbies(mode=mode, fmt=format)


@router.post("", response_model=LobbyStateResponse, status_code=status.HTTP_201_CREATED)
async def create_lobby(payload: CreateLobbyRequest, session: dict = Depends(get_current_session)) -> LobbyStateResponse:
    return await lobby_service.create_lobby(
        payload=payload,
        user_id=session["user_id"],
        nickname=session["nickname"],
    )


@router.get("/{lobby_id}", response_model=LobbyStateResponse)
async def get_lobby(lobby_id: str, _: dict = Depends(get_current_session)) -> LobbyStateResponse:
    return await lobby_service.get_lobby(lobby_id)


@router.post("/{lobby_id}/join", response_model=LobbyStateResponse)
async def join_lobby(lobby_id: str, session: dict = Depends(get_current_session)) -> LobbyStateResponse:
    return await lobby_service.join_lobby(
        lobby_id=lobby_id,
        user_id=session["user_id"],
        nickname=session["nickname"],
    )


@router.post("/{lobby_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_lobby(lobby_id: str, session: dict = Depends(get_current_session)) -> None:
    await lobby_service.remove_player(lobby_id=lobby_id, target_user_id=session["user_id"])