from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class VariantAsset(Base):
    __tablename__ = "variant_assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("product_variants.id"), index=True)
    kind: Mapped[str] = mapped_column(String(32), index=True)  # mask|displacement|shadow|highlight
    storage_path: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)

    variant: Mapped["ProductVariant"] = relationship(back_populates="assets")

