import os
from sqlmodel import SQLModel, create_engine, Session

def get_database_url() -> str:
    db_user = os.getenv("DB_USER", "user1")
    db_password = os.getenv("DB_PASSWORD", "password1")
    db_host = os.getenv("DB_LOCAL", "db")
    db_port = os.getenv("DB_PORT", 5432)
    db_name = os.getenv("DB_NAME", "database1")
    return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

DATABASE_URL = get_database_url()

engine = create_engine(DATABASE_URL, echo=True)

def get_session():
    with Session(engine) as session:
        yield session