from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.api.business import router as business_router
from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.feedback import router as feedback_router
from app.api.health import router as health_router

app = FastAPI(title="SupportDesk AI", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Content-Type"],
)

app.include_router(business_router)
app.include_router(documents_router)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(feedback_router)



@app.get("/demo")
def demo_page():
    return FileResponse(Path(__file__).parent / "static" / "demo.html")