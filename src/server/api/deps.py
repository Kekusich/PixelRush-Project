import re

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from server.core import sessions
from server.core.postgres import get_session
from server.exceptions.auth import UnauthorizedError
from server.models.user import User
from server.repositories.user_repo import UserRepository

_BEARER = re.compile(r"^Bearer (\S+)$")


def get_bearer_token(request: Request) -> str:
    header = request.headers.get("Authorization")
    match = _BEARER.match(header) if header else None
    if match is None:
        raise UnauthorizedError
    return match.group(1)


async def get_current_session(token: str = Depends(get_bearer_token)) -> dict:
    payload = await sessions.get_session(token)
    if payload is None:
        raise UnauthorizedError
    return payload


async def get_current_user(
    session_payload: dict = Depends(get_current_session),
    db_session: AsyncSession = Depends(get_session),
) -> User:
    user = await UserRepository(db_session).get_by_id(session_payload["user_id"])
    if user is None:
        raise UnauthorizedError
    return user