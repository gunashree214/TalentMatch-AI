from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints


SkillName = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=80),
]


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company_name: str = Field(min_length=2, max_length=200)
    location: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=10, max_length=50000)
    required_skills: list[SkillName] = Field(default_factory=list, max_length=100)
    experience_required: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    employment_type: Optional[str] = Field(default=None, max_length=50)
    work_mode: Optional[str] = Field(default=None, max_length=30)
    salary_min: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    salary_max: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)


class JobUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    company_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=50000)
    required_skills: Optional[list[SkillName]] = Field(default=None, max_length=100)
    experience_required: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    status: Optional[Literal["draft", "published", "closed"]] = None
    employment_type: Optional[str] = Field(default=None, max_length=50)
    work_mode: Optional[str] = Field(default=None, max_length=30)
    salary_min: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    salary_max: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)


class JobResponse(BaseModel):
    id: int
    recruiter_id: int
    title: str
    company_name: str
    location: str
    description: str
    required_skills: list[str] | None = None
    experience_required: float | None = None
    status: str
    employment_type: str | None = None
    work_mode: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    view_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}
