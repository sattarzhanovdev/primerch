from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_design_service, get_or_create_session_id
from app.schemas.design import DesignOut
from app.services.design_service import DesignService

router = APIRouter(tags=["designs"])


@router.post("/designs", response_model=DesignOut)
def create_design(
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
    svc: DesignService = Depends(get_design_service),
    session_id: str = Depends(get_or_create_session_id),
) -> DesignOut:
    return svc.create_design(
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


@router.get("/designs/{design_id}", response_model=DesignOut)
def get_design(
    design_id: int,
    db: Session = Depends(get_db),
    svc: DesignService = Depends(get_design_service),
) -> DesignOut:
    return svc.get_design(design_id)


@router.get("/designs", response_model=list[DesignOut])
def list_designs(
    response: Response,
    db: Session = Depends(get_db),
    svc: DesignService = Depends(get_design_service),
    session_id: str = Depends(get_or_create_session_id),
) -> list[DesignOut]:
    return svc.list_designs(session_id=session_id)

