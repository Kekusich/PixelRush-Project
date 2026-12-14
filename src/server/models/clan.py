from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from server.models.base import Base

MAX_CLAN_MEMBERS = 25


class Clan(Base):
    __tablename__ = "clans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(512))
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", use_alter=True, name="fk_clans_owner_id_users"), index=True
    )
    max_members: Mapped[int] = mapped_column(default=MAX_CLAN_MEMBERS)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
