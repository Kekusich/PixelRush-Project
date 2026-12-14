from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from server.core import sessions
from server.core.security import hash_password, verify_password
from server.exceptions.auth import EmailTakenError, InvalidCredentialsError
from server.models.user import User
from server.repositories.user_repo import UserRepository
from shared.schemas.auth import RegisterRequest


@dataclass
class AuthResult:
    user: User
    session_token: str


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._users = UserRepository(session)

    async def register(self, payload: RegisterRequest) -> AuthResult:
        email = payload.email.lower()
        if await self._users.get_by_email(email) is not None:
            raise EmailTakenError
        user = await self._users.create(email, hash_password(payload.password))
        token = await sessions.create_session(user.id, user.nickname, user.clan_id)
        return AuthResult(user=user, session_token=token)

    async def login(self, email: str, password: str) -> AuthResult:
        user = await self._users.get_by_email(email.lower())
        if user is None or not verify_password(password, user.password):
            raise InvalidCredentialsError
        token = await sessions.create_session(user.id, user.nickname, user.clan_id)
        return AuthResult(user=user, session_token=token)


async def logout(token: str) -> None:
    await sessions.delete_session(token)