from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_user
from server.core.postgres import get_session
from server.models.user import User
from server.services.clan_service import ClanService
from shared.schemas.clan import (
    ClanListItem,
    ClanResponse,
    CreateClanRequest,
    TransferOwnershipRequest,
    UpdateClanRequest,
)

router = APIRouter()


@router.get("", response_model=list[ClanListItem])
async def list_clans(db_session: AsyncSession = Depends(get_session)) -> list[ClanListItem]:
    return await ClanService(db_session).list_clans()


@router.post("", response_model=ClanResponse, status_code=status.HTTP_201_CREATED)
async def create_clan(
    payload: CreateClanRequest,
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> ClanResponse:
    return await ClanService(db_session).create_clan(user, payload, token)


@router.get("/{clan_id}", response_model=ClanResponse)
async def get_clan(
    clan_id: int,
    _: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
) -> ClanResponse:
    return await ClanService(db_session).get_clan(clan_id)


@router.post("/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_my_clan(
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> None:
    await ClanService(db_session).leave_clan(user, token)


@router.post("/{clan_id}/join", response_model=ClanResponse)
async def join_clan(
    clan_id: int,
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> ClanResponse:
    return await ClanService(db_session).join_clan(user, clan_id, token)


@router.post("/{clan_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
async def leave_clan(
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> None:
    await ClanService(db_session).leave_clan(user, token)


@router.patch("/{clan_id}", response_model=ClanResponse)
async def update_clan(
    clan_id: int,
    payload: UpdateClanRequest,
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
) -> ClanResponse:
    return await ClanService(db_session).update_clan(user, clan_id, payload)


@router.post("/{clan_id}/transfer", response_model=ClanResponse)
async def transfer_ownership(
    clan_id: int,
    payload: TransferOwnershipRequest,
    user: User = Depends(get_current_user),
    db_session: AsyncSession = Depends(get_session),
) -> ClanResponse:
    return await ClanService(db_session).transfer_ownership(user, clan_id, payload.nickname)


@router.delete("/{clan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disband_clan(
    clan_id: int,
    user: User = Depends(get_current_user),
    token: str = Depends(get_bearer_token),
    db_session: AsyncSession = Depends(get_session),
) -> None:
    await ClanService(db_session).disband_clan(user, clan_id, token)
