from __future__ import annotations

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.db.models.print_zone import PrintZone
from app.db.models.product import Product
from app.db.models.product_variant import ProductVariant
from app.rendering.preview_generator import generate_placeholder_template
from app.schemas.product import (
    PrintZoneCreateIn,
    PrintZoneOut,
    ProductCreateIn,
    ProductOut,
    ProductVariantCreateIn,
    ProductVariantOut,
)
from app.storage.files import save_upload_file
from app.storage.paths import media_template_path, resolve_media_path, stored_path


class ProductService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_products(self) -> list[ProductOut]:
        products = (
            self.db.query(Product)
            .options(selectinload(Product.variants).selectinload(ProductVariant.zones))
            .order_by(Product.id.desc())
            .all()
        )
        return [ProductOut.model_validate(p) for p in products]

    def get_product(self, product_id: int) -> ProductOut:
        product = (
            self.db.query(Product)
            .options(selectinload(Product.variants).selectinload(ProductVariant.zones))
            .filter(Product.id == product_id)
            .first()
        )
        if not product:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return ProductOut.model_validate(product)

    def create_product(self, payload: ProductCreateIn) -> ProductOut:
        product = Product(name=payload.name, category=payload.category, status=payload.status)
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return ProductOut.model_validate(product)

    def create_variant(self, payload: ProductVariantCreateIn, template: UploadFile | None) -> ProductVariantOut:
        exists = self.db.query(ProductVariant.id).filter(ProductVariant.sku == payload.sku).first() is not None
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists")

        if template is None:
            filename = f"{payload.sku}.png"
            out_path = media_template_path(filename)
            generate_placeholder_template(out_path, width=payload.width, height=payload.height, label=payload.sku)
            template_path = stored_path("templates", filename)
        else:
            template_path = save_upload_file(template, subdir="templates", filename_hint=f"{payload.sku}_template")
        variant = ProductVariant(
            product_id=payload.product_id,
            sku=payload.sku,
            color=payload.color,
            material=payload.material,
            template_image_path=template_path,
            width=payload.width,
            height=payload.height,
        )
        self.db.add(variant)
        try:
            self.db.commit()
        except IntegrityError as e:
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists") from e
        self.db.refresh(variant)

        zone = PrintZone(
            variant_id=variant.id,
            name="front",
            x=variant.width * 0.25,
            y=variant.height * 0.25,
            width=variant.width * 0.5,
            height=variant.height * 0.5,
        )
        self.db.add(zone)
        self.db.commit()
        return ProductVariantOut.model_validate(variant)

    def create_variant_from_template(self, payload: ProductVariantCreateIn, template_filename: str) -> ProductVariantOut:
        exists = self.db.query(ProductVariant.id).filter(ProductVariant.sku == payload.sku).first() is not None
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists")

        if "/" in template_filename or "\\" in template_filename or template_filename.strip() != template_filename:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid template filename")
        stored = stored_path("templates", template_filename)
        full_path = resolve_media_path(stored)
        if not full_path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template file not found")

        variant = ProductVariant(
            product_id=payload.product_id,
            sku=payload.sku,
            color=payload.color,
            material=payload.material,
            template_image_path=stored,
            width=payload.width,
            height=payload.height,
            active=True,
        )
        self.db.add(variant)
        try:
            self.db.commit()
        except IntegrityError as e:
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="SKU already exists") from e
        self.db.refresh(variant)

        zone = PrintZone(
            variant_id=variant.id,
            name="front",
            x=variant.width * 0.25,
            y=variant.height * 0.25,
            width=variant.width * 0.5,
            height=variant.height * 0.5,
        )
        self.db.add(zone)
        self.db.commit()
        return ProductVariantOut.model_validate(variant)

    def create_zone(self, payload: PrintZoneCreateIn) -> PrintZoneOut:
        zone = PrintZone(
            variant_id=payload.variant_id,
            name=payload.name,
            x=payload.x,
            y=payload.y,
            width=payload.width,
            height=payload.height,
            rotation_min_deg=payload.rotation_min_deg,
            rotation_max_deg=payload.rotation_max_deg,
            scale_min=payload.scale_min,
            scale_max=payload.scale_max,
            allowed_formats=payload.allowed_formats,
        )
        self.db.add(zone)
        self.db.commit()
        self.db.refresh(zone)
        return PrintZoneOut.model_validate(zone)
