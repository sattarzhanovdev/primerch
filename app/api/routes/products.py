from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_product_service
from app.schemas.product import ProductOut
from app.services.product_service import ProductService

router = APIRouter(tags=["products"])


@router.get("/products", response_model=list[ProductOut])
def list_products(
    db: Session = Depends(get_db),
    svc: ProductService = Depends(get_product_service),
) -> list[ProductOut]:
    return svc.list_products()


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    svc: ProductService = Depends(get_product_service),
) -> ProductOut:
    return svc.get_product(product_id)

