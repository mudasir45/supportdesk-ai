import os
import socket
from pathlib import Path

from dotenv import load_dotenv
from sqlmodel import SQLModel, create_engine, Session

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

_COMPOSE_DB_HOSTS = {"db", "postgres"}
_HOST_PUBLISHED_PORT = "5433"


def _resolve_db_host_port(host: str, port: str) -> tuple[str, str]:
    """Compose uses hostname db:5432. From the host, that is localhost:5433."""
    if host not in _COMPOSE_DB_HOSTS:
        return host, port
    try:
        socket.getaddrinfo(host, None)
    except socket.gaierror:
        if port == "5432":
            port = _HOST_PUBLISHED_PORT
        return "127.0.0.1", port
    return host, port


def get_database_url() -> str:
    db_user = os.getenv("DB_USER", "user1")
    db_password = os.getenv("DB_PASSWORD", "password1")
    db_host = os.getenv("DB_LOCAL", "db")
    db_port = str(os.getenv("DB_PORT", 5432))
    db_name = os.getenv("DB_NAME", "database1")
    db_host, db_port = _resolve_db_host_port(db_host, db_port)
    return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

DATABASE_URL = get_database_url()

engine = create_engine(DATABASE_URL)

def get_session():
    with Session(engine) as session:
        yield session