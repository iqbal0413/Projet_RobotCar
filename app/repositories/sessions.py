from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.models import RobotSession


class SessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, mode: str) -> RobotSession:
        session = RobotSession(
            mode=mode,
            started_at=datetime.now(timezone.utc).isoformat(),
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get(self, session_id: int) -> RobotSession | None:
        return self.db.get(RobotSession, session_id)

    def list_recent(self) -> list[RobotSession]:
        return list(
            self.db.exec(select(RobotSession).order_by(RobotSession.id.desc())).all()
        )

    def close(self, session_id: int) -> RobotSession | None:
        session = self.get(session_id)
        if session is None:
            return None
        session.stopped_at = datetime.now(timezone.utc).isoformat()
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session
