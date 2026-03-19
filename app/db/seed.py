from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models.print_zone import PrintZone
from app.db.models.product import Product
from app.db.models.product_variant import ProductVariant
from app.rendering.preview_generator import generate_placeholder_template
from app.storage.paths import media_template_path, stored_path


def seed_demo_if_empty(db: Session) -> None:
    has_any = db.query(Product.id).first() is not None
    if has_any:
        return

    product = Product(name="Demo T-Shirt", category="textile", status="active")
    db.add(product)
    db.commit()
    db.refresh(product)

    sku = "TSHIRT-DEMO"
    filename = f"{sku}.png"
    template_file = media_template_path(filename)
    generate_placeholder_template(template_file, width=900, height=900, label=sku)

    variant = ProductVariant(
        product_id=product.id,
        sku=sku,
        color="white",
        material="cotton",
        template_image_path=stored_path("templates", filename),
        width=900,
        height=900,
        active=True,
    )
    db.add(variant)
    db.commit()
    db.refresh(variant)

    zone = PrintZone(
        variant_id=variant.id,
        name="front",
        x=variant.width * 0.25,
        y=variant.height * 0.25,
        width=variant.width * 0.5,
        height=variant.height * 0.5,
    )
    db.add(zone)
    db.commit()
