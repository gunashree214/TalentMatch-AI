from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ApplicationCreate(BaseModel):
    job_id: int = Field(gt=0)
    resume_id: int = Field(gt=0)
    cover_letter: Optional[str] = Field(default=None, max_length=5000)


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(pattern="^(submitted|reviewing|shortlisted|interview|rejected|hired)$")
    recruiter_notes: Optional[str] = Field(default=None, max_length=5000)


class ApplicationResponse(BaseModel):
    application_id: int
    candidate_id: int
    resume_id: int
    job_id: int
    status: str
    cover_letter: Optional[str] = None
    match_score: Optional[float] = None
    recruiter_notes: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
