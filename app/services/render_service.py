from __future__ import annotations

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from PIL import Image

from app.db.models.design import Design
from app.db.models.design_asset import DesignAsset
from app.db.models.print_zone import PrintZone
from app.db.models.product_variant import ProductVariant
from app.db.models.variant_asset import VariantAsset
from app.rendering.compositor import composite_logo_on_template
from app.schemas.product import AnalyticsEventIn
from app.services.analytics_service import AnalyticsService
from app.storage.files import read_upload_file_bytes
from app.storage.paths import resolve_media_path, stored_path


class RenderService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.analytics = AnalyticsService(db)

    def _get_variant_zone(self, variant_id: int, zone_id: int) -> tuple[ProductVariant, PrintZone]:
        variant = self.db.query(ProductVariant).filter(ProductVariant.id == variant_id).first()
        if not variant:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Variant not found")
        zone = self.db.query(PrintZone).filter(PrintZone.id == zone_id, PrintZone.variant_id == variant_id).first()
        if not zone:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Zone not found")
        return variant, zone

    def render_preview(
        self,
        session_id: str,
        variant_id: int,
        zone_id: int,
        x: float,
        y: float,
        scale: float,
        rotation_deg: float,
        mirrored: bool,
        logo: UploadFile,
    ) -> bytes:
        variant, zone = self._get_variant_zone(variant_id, zone_id)

        variant_maps = self._load_variant_maps(variant_id)
        logo_bytes = read_upload_file_bytes(logo)
        png = composite_logo_on_template(
            template_path=str(resolve_media_path(variant.template_image_path)),
            logo_bytes=logo_bytes,
            logo_filename=logo.filename or "logo",
            zone=zone,
            x=x,
            y=y,
            scale=scale,
            rotation_deg=rotation_deg,
            mirrored=mirrored,
            output_size=(variant.width, variant.height),
            variant_maps=variant_maps,
        )
        self.analytics.log_event(
            session_id=session_id,
            payload=AnalyticsEventIn(
                event_type="render_preview",
                payload={"variant_id": variant_id, "zone_id": zone_id},
            ),
        )
        return png

    def _load_variant_maps(self, variant_id: int) -> dict[str, Image.Image]:
        """
        Photoshop-like mockup maps. Convention:
        - mask: white=print, black=transparent
        - displacement: 128=no move, darker/lighter => warp
        - shadow: darker => more shadow
        - highlight: lighter => more highlight
        """
        assets = (
            self.db.query(VariantAsset)
            .filter(VariantAsset.variant_id == variant_id)
            .order_by(VariantAsset.id.desc())
            .all()
        )
        latest: dict[str, VariantAsset] = {}
        for a in assets:
            if a.kind not in latest:
                latest[a.kind] = a
        out: dict[str, Image.Image] = {}
        for kind, asset in latest.items():
            try:
                p = resolve_media_path(asset.storage_path)
                img = Image.open(p)
                out[kind] = img
            except Exception:
                continue
        return out

    def render_design_preview(self, session_id: str, design_id: int) -> bytes:
        design = self.db.query(Design).filter(Design.id == design_id).first()
        if not design:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
        asset = self.db.query(DesignAsset).filter(DesignAsset.id == design.asset_id).first()
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        variant, zone = self._get_variant_zone(design.variant_id, design.zone_id)

        with open(resolve_media_path(asset.storage_path), "rb") as f:
            logo_bytes = f.read()

        png = composite_logo_on_template(
            template_path=str(resolve_media_path(variant.template_image_path)),
            logo_bytes=logo_bytes,
            logo_filename=asset.original_filename,
            zone=zone,
            x=design.x,
            y=design.y,
            scale=design.scale,
            rotation_deg=design.rotation_deg,
            mirrored=design.mirrored,
            output_size=(variant.width, variant.height),
        )

        filename = f"design_{design.id}.png"
        stored = stored_path("renders", filename)
        resolve_media_path(stored).write_bytes(png)
        design.preview_path = stored
        self.db.add(design)
        self.db.commit()

        self.analytics.log_event(
            session_id=session_id,
            payload=AnalyticsEventIn(event_type="render_design_preview", payload={"design_id": design_id}),
        )
        return png
