from typing import Annotated
from fastapi import FastAPI, Depends, status, HTTPException
from sqlmodel import Session, select, text
from app.database import get_session
from app.models import TestModel

app = FastAPI(title="Student API")

sessionDep = Annotated[Session, Depends(get_session)]

@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
def health_check(session: sessionDep):
    try:
        session.exec(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connection failed: {str(e)}"
        )

@app.get("/records", response_model=list[TestModel])
def get_records(session: sessionDep):
    records = session.exec(select(TestModel)).all()
    return records

