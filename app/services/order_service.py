from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app.schemas.order import OrderCreateIn, OrderOut


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_order(self, payload: OrderCreateIn) -> OrderOut:
        return OrderOut(id=str(uuid4()), design_id=payload.design_id, quantity=payload.quantity, created_at=datetime.utcnow())

