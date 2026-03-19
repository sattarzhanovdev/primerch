from __future__ import annotations

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import require_api_key
from app.db.models.variant_asset import VariantAsset
from app.db.models.product_variant import ProductVariant
from app.schemas.product import (
    PrintZoneCreateIn,
    PrintZoneOut,
    ProductCreateIn,
    ProductOut,
    ProductVariantCreateIn,
    ProductVariantOut,
)
from app.services.product_service import ProductService
from app.storage.files import save_upload_file
from app.storage.files import save_pil_image
from app.storage.paths import resolve_media_path
from app.rendering.map_generator import generate_photoshop_like_maps

router = APIRouter(tags=["admin"], dependencies=[Depends(require_api_key)])


@router.post("/admin/products", response_model=ProductOut)
def create_product(payload: ProductCreateIn, db: Session = Depends(get_db)) -> ProductOut:
    return ProductService(db).create_product(payload)


@router.post("/admin/variants", response_model=ProductVariantOut)
def create_variant(
    product_id: int = Form(...),
    sku: str = Form(...),
    color: str = Form("default"),
    material: str = Form("default"),
    width: int = Form(800),
    height: int = Form(800),
    template: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
) -> ProductVariantOut:
    payload = ProductVariantCreateIn(
        product_id=product_id,
        sku=sku,
        color=color,
        material=material,
        width=width,
        height=height,
    )
    return ProductService(db).create_variant(payload, template=template)


@router.post("/admin/variants/from-template", response_model=ProductVariantOut)
def create_variant_from_template(
    product_id: int = Form(...),
    sku: str = Form(...),
    template_filename: str = Form(...),
    color: str = Form("default"),
    material: str = Form("default"),
    width: int = Form(800),
    height: int = Form(800),
    db: Session = Depends(get_db),
) -> ProductVariantOut:
    payload = ProductVariantCreateIn(
        product_id=product_id,
        sku=sku,
        color=color,
        material=material,
        width=width,
        height=height,
    )
    return ProductService(db).create_variant_from_template(payload, template_filename=template_filename)


@router.get("/admin/templates", response_model=list[str])
def list_templates() -> list[str]:
    root = settings.media_root / "templates"
    if not root.exists():
        return []
    files: list[str] = []
    for p in sorted(root.iterdir()):
        if p.is_file():
            files.append(p.name)
    return files


@router.post("/admin/variants/{variant_id}/assets")
def upload_variant_asset(
    variant_id: int,
    kind: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    kind = kind.strip().lower()
    if kind not in {"mask", "displacement", "shadow", "highlight"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid kind")

    stored = save_upload_file(file, subdir="variant_assets", filename_hint=f"{kind}_{variant_id}")
    asset = VariantAsset(variant_id=variant_id, kind=kind, storage_path=stored)
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {"id": asset.id, "variant_id": asset.variant_id, "kind": asset.kind, "storage_path": asset.storage_path}


@router.get("/admin/variants/{variant_id}/assets")
def list_variant_assets(variant_id: int, db: Session = Depends(get_db)) -> list[dict]:
    assets = db.query(VariantAsset).filter(VariantAsset.variant_id == variant_id).order_by(VariantAsset.id.desc()).all()
    return [{"id": a.id, "kind": a.kind, "storage_path": a.storage_path} for a in assets]


@router.post("/admin/variants/{variant_id}/generate-maps")
def generate_variant_maps(variant_id: int, db: Session = Depends(get_db)) -> dict:
    variant = db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()
    if not variant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Variant not found")

    template_path = resolve_media_path(variant.template_image_path)
    maps = generate_photoshop_like_maps(str(template_path), size=(variant.width, variant.height))
    created: list[dict] = []
    for kind, img in maps.items():
        stored = save_pil_image(img, subdir="variant_assets", filename=f"{kind}_{variant_id}.png")
        asset = VariantAsset(variant_id=variant_id, kind=kind, storage_path=stored)
        db.add(asset)
        db.commit()
        db.refresh(asset)
        created.append({"id": asset.id, "kind": asset.kind, "storage_path": asset.storage_path})
    return {"variant_id": variant_id, "assets": created}


@router.post("/admin/zones", response_model=PrintZoneOut)
def create_zone(payload: PrintZoneCreateIn, db: Session = Depends(get_db)) -> PrintZoneOut:
    return ProductService(db).create_zone(payload)
