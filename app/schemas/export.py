from __future__ import annotations

from pydantic import BaseModel


class ExportOut(BaseModel):
    design_id: int
    status: str

