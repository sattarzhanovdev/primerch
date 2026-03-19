from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_analytics_service, get_db, get_or_create_session_id
from app.schemas.product import AnalyticsEventIn, AnalyticsEventOut
from app.services.analytics_service import AnalyticsService

router = APIRouter(tags=["analytics"])


@router.post("/analytics/events", response_model=AnalyticsEventOut)
def log_event(
    payload: AnalyticsEventIn,
    response: Response,
    db: Session = Depends(get_db),
    svc: AnalyticsService = Depends(get_analytics_service),
    session_id: str = Depends(get_or_create_session_id),
) -> AnalyticsEventOut:
    return svc.log_event(session_id=session_id, payload=payload)

