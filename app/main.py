from fastapi import FastAPI

from app.api.documents import router as documents_router
from app.api.health import router as health_router
from app.api.chat import router as chat_router
from app.api.feedback import router as feedback_router

app = FastAPI(title="SupportDesk AI", version="0.1.0")

app.include_router(documents_router)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(feedback_router)