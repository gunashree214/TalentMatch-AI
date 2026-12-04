from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Application, Job, Resume
from routers.auth import get_current_user
from schemas.application import ApplicationCreate, ApplicationStatusUpdate
from modules.matching_engine import score_job_match


router = APIRouter(prefix="/applications", tags=["Applications"])


@router.post("/", status_code=status.HTTP_201_CREATED)
def apply_for_job(
    data: ApplicationCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "candidate":
        raise HTTPException(status_code=403, detail="Only candidates can apply for jobs")

    job = db.query(Job).filter(Job.id == data.job_id).first()
    if not job or job.status != "published":
        raise HTTPException(status_code=404, detail="Published job not found")

    resume = db.query(Resume).filter(
        Resume.id == data.resume_id,
        Resume.user_id == current_user.user_id,
    ).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    existing = db.query(Application).filter(
        Application.candidate_id == current_user.user_id,
        Application.job_id == job.id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="You have already applied for this job")

    application = Application(
        candidate_id=current_user.user_id,
        resume_id=resume.id,
        job_id=job.id,
        cover_letter=data.cover_letter,
        status="submitted",
        match_score=score_job_match(
            resume_text=resume.extracted_text or "",
            job_title=job.title,
            job_description=job.description,
            required_skills=job.required_skills or [],
            resume_skills=resume.skills or [],
            experience_years=resume.experience_years,
            experience_required=job.experience_required,
        )["match_percentage"],
    )
    db.add(application)
    db.commit()
    db.refresh(application)
    return application


@router.get("/mine")
def get_my_applications(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "candidate":
        raise HTTPException(status_code=403, detail="Candidate access required")

    applications = (
        db.query(Application)
        .filter(Application.candidate_id == current_user.user_id)
        .order_by(Application.created_at.desc())
        .all()
    )
    return [
        {
            "application_id": item.application_id,
            "job_id": item.job_id,
            "job_title": item.job.title,
            "company_name": item.job.company_name,
            "status": item.status,
            "match_score": item.match_score,
            "applied_at": item.created_at,
        }
        for item in applications
    ]


@router.get("/job/{job_id}")
def get_job_applications(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter access required")

    job = db.query(Job).filter(
        Job.id == job_id,
        Job.recruiter_id == current_user.user_id,
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    applications = (
        db.query(Application)
        .filter(Application.job_id == job_id)
        .order_by(Application.match_score.desc().nullslast(), Application.created_at.desc())
        .all()
    )
    return [
        {
            "application_id": item.application_id,
            "candidate_id": item.candidate_id,
            "candidate_name": item.candidate.name,
            "candidate_email": item.candidate.email,
            "resume_id": item.resume_id,
            "resume_skills": item.resume.skills or [],
            "experience_years": item.resume.experience_years,
            "status": item.status,
            "match_score": item.match_score,
            "applied_at": item.created_at,
        }
        for item in applications
    ]


@router.patch("/{application_id}/status")
def update_application_status(
    application_id: int,
    data: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    if current_user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Recruiter access required")

    application = db.query(Application).filter(
        Application.application_id == application_id
    ).first()
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    if application.job.recruiter_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    application.status = data.status
    application.recruiter_notes = data.recruiter_notes
    db.commit()
    db.refresh(application)
    return application
