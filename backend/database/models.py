
from sqlalchemy import (
    JSON, Boolean, Column, DateTime, Float, ForeignKey,
    Index, Integer, String, Text, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from database.connection import Base


# =====================================================
# 1. USER MODEL
# =====================================================

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, default="candidate", index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    jobs = relationship("Job", back_populates="recruiter")
    resumes = relationship("Resume", back_populates="user")
    applications = relationship("Application", back_populates="candidate")
    saved_jobs = relationship(
        "SavedJob",
        back_populates="user",
        cascade="all, delete-orphan",
    )


# =====================================================
# 2. JOB MODEL
# =====================================================

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    recruiter_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    title = Column(String(200), nullable=False)
    company_name = Column(String(200), nullable=False)
    location = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    required_skills = Column(JSON, nullable=True)
    experience_required = Column(Float, nullable=True)
    status = Column(String(30), nullable=False, default="draft")
    employment_type = Column(String(50), nullable=True)
    work_mode = Column(String(30), nullable=True)
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    view_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    recruiter = relationship("User", back_populates="jobs")
    matches = relationship("MatchResult", back_populates="job")
    applications = relationship("Application", back_populates="job")
    saved_by = relationship(
        "SavedJob",
        back_populates="job",
        cascade="all, delete-orphan",
    )


class SavedJob(Base):
    __tablename__ = "saved_jobs"

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        primary_key=True,
    )
    job_id = Column(
        Integer,
        ForeignKey("jobs.id"),
        primary_key=True,
    )
    created_at = Column(DateTime, server_default=func.now())

    user = relationship("User", back_populates="saved_jobs")
    job = relationship("Job", back_populates="saved_by")


# =====================================================
# 3. CANDIDATE MODEL
# =====================================================

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    status = Column(String(30), nullable=False, default="uploaded")
    extracted_text = Column(Text, nullable=True)
    skills = Column(JSON, nullable=True)
    experience_years = Column(Float, nullable=True)
    education = Column(JSON, nullable=True)
    parse_error = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    user = relationship("User", back_populates="resumes")
    matches = relationship("MatchResult", back_populates="resume")
    applications = relationship("Application", back_populates="resume")


# =====================================================
# 4. MATCH RESULT MODEL
# =====================================================

class MatchResult(Base):
    __tablename__ = "match_results"
    __table_args__ = (
        UniqueConstraint("resume_id", "job_id", name="uq_resume_job_match"),
    )

    match_id = Column(Integer, primary_key=True, index=True)

    resume_id = Column(
        Integer,
        ForeignKey("resumes.id"),
        nullable=True
    )

    job_id = Column(
        Integer,
        ForeignKey("jobs.id"),
        nullable=False
    )

    match_score = Column(Float, nullable=False)
    rank = Column(Integer, nullable=True)
    candidate_rank = Column(Integer, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

    resume = relationship("Resume", back_populates="matches")
    job = relationship("Job", back_populates="matches")

    explanation = relationship(
        "Explanation",
        back_populates="match_result",
        uselist=False
    )


# =====================================================
# 5. EXPLANATION MODEL
# =====================================================

class Explanation(Base):
    __tablename__ = "explanations"

    explanation_id = Column(Integer, primary_key=True, index=True)

    match_id = Column(
        Integer,
        ForeignKey("match_results.match_id"),
        unique=True,
        nullable=False
    )

    matched_skills = Column(JSON, nullable=True)
    missing_skills = Column(JSON, nullable=True)
    score_breakdown = Column(JSON, nullable=True)
    reasoning = Column(Text, nullable=True)

    match_result = relationship(
        "MatchResult",
        back_populates="explanation"
    )


# =====================================================
# 6. JOB APPLICATION
# =====================================================

class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint(
            "candidate_id",
            "job_id",
            name="uq_candidate_job_application"
        ),
        Index("ix_application_job_id", "job_id"),
        Index("ix_application_status", "status"),
    )

    application_id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )
    resume_id = Column(
        Integer,
        ForeignKey("resumes.id"),
        nullable=False
    )
    job_id = Column(
        Integer,
        ForeignKey("jobs.id"),
        nullable=False
    )
    status = Column(String(30), nullable=False, default="submitted")
    cover_letter = Column(Text, nullable=True)
    match_score = Column(Float, nullable=True)
    recruiter_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    candidate = relationship("User", back_populates="applications")
    resume = relationship("Resume", back_populates="applications")
    job = relationship("Job", back_populates="applications")
