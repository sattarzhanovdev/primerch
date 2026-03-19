from __future__ import annotations

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.models.design import Design
from app.db.models.design_asset import DesignAsset
from app.schemas.design import DesignOut
from app.storage.files import save_upload_file, sha256_upload_file


class DesignService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_design(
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
    ) -> DesignOut:
        asset_path = save_upload_file(logo, subdir="logos", filename_hint="logo")
        asset_sha = sha256_upload_file(logo)
        asset = DesignAsset(
            original_filename=logo.filename or "logo",
            mime_type=logo.content_type or "application/octet-stream",
            storage_path=asset_path,
            sha256=asset_sha,
        )
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)

        design = Design(
            session_id=session_id,
            variant_id=variant_id,
            zone_id=zone_id,
            asset_id=asset.id,
            x=x,
            y=y,
            scale=scale,
            rotation_deg=rotation_deg,
            mirrored=mirrored,
        )
        self.db.add(design)
        self.db.commit()
        self.db.refresh(design)
        return DesignOut.model_validate(design)

    def get_design(self, design_id: int) -> DesignOut:
        design = self.db.query(Design).filter(Design.id == design_id).first()
        if not design:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")
        return DesignOut.model_validate(design)

    def list_designs(self, session_id: str) -> list[DesignOut]:
        designs = self.db.query(Design).filter(Design.session_id == session_id).order_by(Design.id.desc()).all()
        return [DesignOut.model_validate(d) for d in designs]
