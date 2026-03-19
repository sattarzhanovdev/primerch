from __future__ import annotations

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PrintZone(Base):
    __tablename__ = "print_zones"

    id: Mapped[int] = mapped_column(primary_key=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), index=True)
    name: Mapped[str] = mapped_column(String(100), default="front")

    x: Mapped[float] = mapped_column(default=0.0)
    y: Mapped[float] = mapped_column(default=0.0)
    width: Mapped[float] = mapped_column(default=400.0)
    height: Mapped[float] = mapped_column(default=400.0)

    rotation_min_deg: Mapped[float] = mapped_column(default=-180.0)
    rotation_max_deg: Mapped[float] = mapped_column(default=180.0)
    scale_min: Mapped[float] = mapped_column(default=0.1)
    scale_max: Mapped[float] = mapped_column(default=5.0)
    allowed_formats: Mapped[str] = mapped_column(String(200), default="png,jpg,jpeg,svg")

    variant: Mapped["ProductVariant"] = relationship(back_populates="zones")

