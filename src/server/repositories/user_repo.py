from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from server.models.user import User

PENDING_NICKNAME_PREFIX = "__pending_"


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str, *, lock: bool = False) -> User | None:
        query = select(User).where(User.email == email)
        if lock:
            query = query.with_for_update()
        result = await self._session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_nickname(self, nickname: str) -> User | None:
        result = await self._session.execute(select(User).where(User.nickname == nickname))
        return result.scalar_one_or_none()

    async def create(self, email: str, password_hash: str) -> User:
        user = User(
            email=email,
            password=password_hash,
            nickname=f"{PENDING_NICKNAME_PREFIX}{uuid4().hex}",
        )
        self._session.add(user)
        await self._session.flush()
        number = user.id
        while await self.get_by_nickname(f"Player{number}") is not None:
            number += 1
        user.nickname = f"Player{number}"
        await self._session.flush()
        await self._session.refresh(user)
        return user