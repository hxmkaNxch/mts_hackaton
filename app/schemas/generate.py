from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    session_id: Optional[int] = None


class GenerateResponse(BaseModel):
    session_id: int
    needs_clarification: bool = False
    clarification_text: Optional[str] = None
    code: Optional[str] = None
    validation_ok: Optional[bool] = None
    validation_output: Optional[str] = None
    refine_iterations: int = 0


class HistoryItem(BaseModel):
    role: str
    message_type: str
    text: Optional[str] = None
    code: Optional[str] = None
    validation_ok: Optional[bool] = None
    validation_output: Optional[str] = None
    refine_iterations: int = 0
    created_at: datetime
