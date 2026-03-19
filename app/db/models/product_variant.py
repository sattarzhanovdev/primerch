from __future__ import annotations

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)

    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    color: Mapped[str] = mapped_column(String(64), default="default")
    material: Mapped[str] = mapped_column(String(64), default="default")

    template_image_path: Mapped[str] = mapped_column(String(500))
    texture_map_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    width: Mapped[int] = mapped_column(default=800)
    height: Mapped[int] = mapped_column(default=800)
    active: Mapped[bool] = mapped_column(default=True)

    product: Mapped["Product"] = relationship(back_populates="variants")
    zones: Mapped[list["PrintZone"]] = relationship(back_populates="variant", cascade="all, delete-orphan")
    assets: Mapped[list["VariantAsset"]] = relationship(back_populates="variant", cascade="all, delete-orphan")
