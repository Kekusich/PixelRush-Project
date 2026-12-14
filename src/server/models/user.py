from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from server.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    avatar_url: Mapped[str | None] = mapped_column(String(512))
    level: Mapped[int] = mapped_column(default=1)
    pixels_placed: Mapped[int] = mapped_column(default=0)
    clan_id: Mapped[int | None] = mapped_column(ForeignKey("clans.id", use_alter=True, name="fk_users_clan_id_clans"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())