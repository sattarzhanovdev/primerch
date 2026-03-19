from __future__ import annotations

from pydantic import BaseModel


class RenderPreviewIn(BaseModel):
    variant_id: int
    zone_id: int
    x: float
    y: float
    scale: float = 1.0
    rotation_deg: float = 0.0
    mirrored: bool = False

