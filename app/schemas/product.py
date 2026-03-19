from __future__ import annotations

from pydantic import BaseModel, Field


class PrintZoneOut(BaseModel):
    id: int
    variant_id: int
    name: str
    x: float
    y: float
    width: float
    height: float
    rotation_min_deg: float
    rotation_max_deg: float
    scale_min: float
    scale_max: float
    allowed_formats: str

    class Config:
        from_attributes = True


class ProductVariantOut(BaseModel):
    id: int
    product_id: int
    sku: str
    color: str
    material: str
    template_image_path: str
    width: int
    height: int
    active: bool
    zones: list[PrintZoneOut] = []

    class Config:
        from_attributes = True


class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    status: str
    preview_image_path: str | None = None
    variants: list[ProductVariantOut] = []

    class Config:
        from_attributes = True


class ProductCreateIn(BaseModel):
    name: str
    category: str = "generic"
    status: str = "active"


class ProductVariantCreateIn(BaseModel):
    product_id: int
    sku: str
    color: str = "default"
    material: str = "default"
    width: int = 800
    height: int = 800


class PrintZoneCreateIn(BaseModel):
    variant_id: int
    name: str = "front"
    x: float = 0
    y: float = 0
    width: float = 400
    height: float = 400
    rotation_min_deg: float = -180
    rotation_max_deg: float = 180
    scale_min: float = 0.1
    scale_max: float = 5.0
    allowed_formats: str = "png,jpg,jpeg,svg"


class AnalyticsEventIn(BaseModel):
    event_type: str = Field(..., examples=["product_view", "logo_upload", "render_preview", "design_save"])
    payload: dict = Field(default_factory=dict)


class AnalyticsEventOut(BaseModel):
    id: int
    session_id: str
    event_type: str
    payload: dict

    class Config:
        from_attributes = True

