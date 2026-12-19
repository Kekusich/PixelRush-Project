from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from server.core import sessions
from server.core.security import hash_password, verify_password
from server.exceptions.auth import EmailTakenError, InvalidCodeError, InvalidCredentialsError
from server.models.user import User
from server.repositories.user_repo import UserRepository
from server.services import email_codes
from shared.schemas.auth import ConfirmEmailRequest


@dataclass
class AuthResult:
    user: User
    session_token: str


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self._users = UserRepository(session)

    async def request_registration(self, email: str) -> None:
        email = email.lower()
        if await self._users.get_by_email(email) is not None:
            raise EmailTakenError
        await email_codes.reserve(email, "register")
        await email_codes.deliver(email, "register")

    async def request_reset(self, email: str) -> bool:
        email = email.lower()
        await email_codes.reserve(email, "reset")
        return await self._users.get_by_email(email) is not None

    async def reset_password(self, payload: ConfirmEmailRequest) -> None:
        email = payload.email.lower()
        await email_codes.consume(email, "reset", payload.code)
        user = await self._users.get_by_email(email, lock=True)
        if user is None:
            raise InvalidCodeError
        user.password = hash_password(payload.password)
        await sessions.revoke_all(user.id)

    async def register(self, payload: ConfirmEmailRequest) -> AuthResult:
        email = payload.email.lower()
        if await self._users.get_by_email(email) is not None:
            raise EmailTakenError
        await email_codes.consume(email, "register", payload.code)
        user = await self._users.create(email, hash_password(payload.password))
        token = await sessions.create_session(user.id, user.nickname, user.clan_id)
        return AuthResult(user=user, session_token=token)

    async def login(self, email: str, password: str) -> AuthResult:
        user = await self._users.get_by_email(email.lower(), lock=True)
        if user is None or not verify_password(password, user.password):
            raise InvalidCredentialsError
        token = await sessions.create_session(user.id, user.nickname, user.clan_id)
        return AuthResult(user=user, session_token=token)


async def logout(token: str) -> None:
    await sessions.delete_session(token)