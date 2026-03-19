from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response as RawResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.services.export_service import ExportService

router = APIRouter(tags=["export"])


@router.get("/export/designs/{design_id}.pdf")
def export_design_pdf(
    design_id: int,
    db: Session = Depends(get_db),
) -> RawResponse:
    pdf = ExportService(db).export_design_pdf(design_id=design_id)
    return RawResponse(content=pdf, media_type="application/pdf")

