from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import Response as RawResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_or_create_session_id, get_render_service
from app.services.render_service import RenderService

router = APIRouter(tags=["render"])


@router.post("/render/preview")
def render_preview(
    response: Response,
    variant_id: int = Form(...),
    zone_id: int = Form(...),
    x: float = Form(...),
    y: float = Form(...),
    scale: float = Form(1.0),
    rotation_deg: float = Form(0.0),
    mirrored: bool = Form(False),
    logo: UploadFile = File(...),
    db: Session = Depends(get_db),
    svc: RenderService = Depends(get_render_service),
    session_id: str = Depends(get_or_create_session_id),
) -> RawResponse:
    png = svc.render_preview(
        session_id=session_id,
        variant_id=variant_id,
        zone_id=zone_id,
        x=x,
        y=y,
        scale=scale,
        rotation_deg=rotation_deg,
        mirrored=mirrored,
        logo=logo,
    )
    return RawResponse(content=png, media_type="image/png")


@router.post("/render/designs/{design_id}/preview")
def render_design_preview(
    design_id: int,
    response: Response,
    db: Session = Depends(get_db),
    svc: RenderService = Depends(get_render_service),
    session_id: str = Depends(get_or_create_session_id),
) -> RawResponse:
    png = svc.render_design_preview(session_id=session_id, design_id=design_id)
    return RawResponse(content=png, media_type="image/png")
