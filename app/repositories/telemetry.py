from sqlmodel import Session, select

from app.models.models import Telemetry


class TelemetryRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_session(self, session_id: int) -> list[Telemetry]:
        return list(
            self.db.exec(
                select(Telemetry)
                .where(Telemetry.session_id == session_id)
                .order_by(Telemetry.timestamp)
            ).all()
        )
