from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Design(Base):
    __tablename__ = "designs"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(String(64), index=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), index=True)
    zone_id: Mapped[int] = mapped_column(ForeignKey("print_zones.id"), index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("design_assets.id"), index=True)

    x: Mapped[float] = mapped_column(default=0.0)
    y: Mapped[float] = mapped_column(default=0.0)
    scale: Mapped[float] = mapped_column(default=1.0)
    rotation_deg: Mapped[float] = mapped_column(default=0.0)
    mirrored: Mapped[bool] = mapped_column(default=False)

    preview_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow, onupdate=datetime.utcnow)

    variant: Mapped["ProductVariant"] = relationship()
    zone: Mapped["PrintZone"] = relationship()
    asset: Mapped["DesignAsset"] = relationship()

