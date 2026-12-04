from datetime import datetime

from sqlalchemy import DateTime, LargeBinary, func
from sqlalchemy.orm import Mapped, mapped_column

from server.models.base import Base


class CanvasSnapshot(Base):
    __tablename__ = "canvas_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    pixels: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
