from pathlib import Path
from sqlmodel import SQLModel, create_engine, Session

db_path = Path(__file__).resolve().parent.parent / "tickets.db"
DATABASE_URL = f"sqlite:///{db_path}"

engine = create_engine(
    DATABASE_URL, echo=True, connect_args={"check_same_thread": False}
)


def create_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
