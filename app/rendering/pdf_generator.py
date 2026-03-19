from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.design import Design


def render_design_pdf_bytes(db: Session, design_id: int) -> bytes:
    design = db.query(Design).filter(Design.id == design_id).first()
    if not design:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Design not found")

    try:
        from weasyprint import HTML  # type: ignore
    except Exception as e:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="PDF export requires optional dependency: weasyprint",
        ) from e

    html = f"""
    <html>
      <body style="font-family: sans-serif;">
        <h1>Design #{design.id}</h1>
        <p>Variant: {design.variant_id} / Zone: {design.zone_id}</p>
        <p>Transform: x={design.x}, y={design.y}, scale={design.scale}, rot={design.rotation_deg}, mirror={design.mirrored}</p>
        <p>Preview path: {design.preview_path or "(not rendered yet)"}</p>
      </body>
    </html>
    """
    return HTML(string=html).write_pdf()

