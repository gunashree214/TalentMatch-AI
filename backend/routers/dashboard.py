from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Application, Job, Resume, MatchResult
from routers.auth import get_current_user


router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/candidate")
def candidate_dashboard(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "candidate":
        raise HTTPException(status_code=403, detail="Candidate access required")

    resume_count = db.query(func.count(Resume.id)).filter(
        Resume.user_id == current_user.user_id
    ).scalar()
    application_count = db.query(func.count(Application.application_id)).filter(
        Application.candidate_id == current_user.user_id
    ).scalar()
    shortlisted_count = db.query(func.count(Application.application_id)).filter(
        Application.candidate_id == current_user.user_id,
        Application.status.in_(["shortlisted", "interview", "hired"]),
    ).scalar()
    recent_applications = (
        db.query(Application)
        .filter(Application.candidate_id == current_user.user_id)
        .order_by(Application.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "profile": {
            "name": current_user.name,
            "email": current_user.email,
        },
        "metrics": {
            "resumes": resume_count,
            "applications": application_count,
            "shortlisted": shortlisted_count,
        },
        "recent_applications": [
            {
                "application_id": item.application_id,
                "job_title": item.job.title,
                "company_name": item.job.company_name,
                "status": item.status,
                "match_score": item.match_score,
                "applied_at": item.created_at,
            }
            for item in recent_applications
        ],
    }


@router.get("/recruiter")
def recruiter_dashboard(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter access required")

    recruiter_jobs = select(Job.id).where(
        Job.recruiter_id == current_user.user_id
    )

    job_count = db.query(func.count(Job.id)).filter(
        Job.recruiter_id == current_user.user_id
    ).scalar()
    published_count = db.query(func.count(Job.id)).filter(
        Job.recruiter_id == current_user.user_id,
        Job.status == "published",
    ).scalar()
    application_count = db.query(func.count(Application.application_id)).filter(
        Application.job_id.in_(recruiter_jobs)
    ).scalar()
    shortlisted_count = db.query(func.count(Application.application_id)).filter(
        Application.job_id.in_(recruiter_jobs),
        Application.status.in_(["shortlisted", "interview", "hired"]),
    ).scalar()

    recent_applications = (
        db.query(Application)
        .join(Job, Application.job_id == Job.id)
        .filter(Job.recruiter_id == current_user.user_id)
        .order_by(Application.created_at.desc())
        .limit(5)
        .all()
    )

    return {
        "profile": {
            "name": current_user.name,
            "email": current_user.email,
        },
        "metrics": {
            "jobs": job_count,
            "published_jobs": published_count,
            "applications": application_count,
            "shortlisted": shortlisted_count,
        },
        "recent_applications": [
            {
                "application_id": item.application_id,
                "candidate_name": item.candidate.name,
                "job_title": item.job.title,
                "status": item.status,
                "match_score": item.match_score,
                "applied_at": item.created_at,
            }
            for item in recent_applications
        ],
    }
