from __future__ import annotations

from collections.abc import Generator
from uuid import uuid4

from fastapi import Depends, Header, Response
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics_service import AnalyticsService
from app.services.design_service import DesignService
from app.services.product_service import ProductService
from app.services.render_service import RenderService


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_create_session_id(
    response: Response,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
) -> str:
    if x_session_id:
        return x_session_id
    new_id = str(uuid4())
    response.headers["X-Session-Id"] = new_id
    return new_id


def get_product_service(db: Session = Depends(get_db)) -> ProductService:
    return ProductService(db)


def get_design_service(db: Session = Depends(get_db)) -> DesignService:
    return DesignService(db)


def get_render_service(db: Session = Depends(get_db)) -> RenderService:
    return RenderService(db)


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(db)
