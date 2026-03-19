from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class OrderCreateIn(BaseModel):
    design_id: int
    sku: str | None = None
    quantity: int = 1


class OrderOut(BaseModel):
    id: str
    design_id: int
    quantity: int
    created_at: datetime

