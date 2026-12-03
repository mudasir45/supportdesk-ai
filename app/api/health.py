from typing import Annotated


from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, text

from app.db.database import get_session

router = APIRouter(tags=["Health"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get("/health", status_code=status.HTTP_200_OK)
def health_check(db: SessionDep):
    try:
        db.exec(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database connection failed: {str(e)}"
        )