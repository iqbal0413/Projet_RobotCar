from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = "sqlite:///database.db"

engine = create_engine(DATABASE_URL, echo=True)


def init_db():
    from app.models import models

    _ = (models.Command, models.RobotSession, models.Telemetry)

    SQLModel.metadata.create_all(engine)


def get_db():
    with Session(engine) as db:
        yield db
