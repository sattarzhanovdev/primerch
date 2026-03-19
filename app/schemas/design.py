from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class DesignAssetOut(BaseModel):
    id: int
    original_filename: str
    mime_type: str
    storage_path: str

    class Config:
        from_attributes = True


class DesignOut(BaseModel):
    id: int
    session_id: str
    variant_id: int
    zone_id: int
    asset_id: int
    x: float
    y: float
    scale: float
    rotation_deg: float
    mirrored: bool
    preview_path: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

