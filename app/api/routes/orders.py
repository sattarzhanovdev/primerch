from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.order import OrderCreateIn, OrderOut
from app.services.order_service import OrderService

router = APIRouter(tags=["orders"])


@router.post("/orders", response_model=OrderOut)
def create_order(payload: OrderCreateIn, db: Session = Depends(get_db)) -> OrderOut:
    return OrderService(db).create_order(payload)

