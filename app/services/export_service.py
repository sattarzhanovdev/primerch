from __future__ import annotations

from sqlalchemy.orm import Session

from app.rendering.pdf_generator import render_design_pdf_bytes


class ExportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def export_design_pdf(self, design_id: int) -> bytes:
        return render_design_pdf_bytes(self.db, design_id=design_id)

