from datetime import datetime, timezone

from sqlmodel import Session

from app.models.models import Command


class CommandRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, session_id: int, mode: str, action: str) -> Command:
        command = Command(
            session_id=session_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            mode=mode,
            action=action,
        )
        self.db.add(command)
        self.db.commit()
        self.db.refresh(command)
        return command
