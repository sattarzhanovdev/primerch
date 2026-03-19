from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models.analytics_event import AnalyticsEvent
from app.schemas.product import AnalyticsEventIn, AnalyticsEventOut


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def log_event(self, session_id: str, payload: AnalyticsEventIn) -> AnalyticsEventOut:
        event = AnalyticsEvent(session_id=session_id, event_type=payload.event_type, payload=payload.payload)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return AnalyticsEventOut.model_validate(event)

