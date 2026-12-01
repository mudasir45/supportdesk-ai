from sqlmodel import SQLModel, Field
from typing import Optional

   
class TestModel(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    first_name: str
    last_name: str


