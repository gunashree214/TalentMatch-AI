
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
    Query
)

from sqlalchemy.orm import Session
from sqlalchemy import or_

from database.connection import get_db
from database.models import Job

from schemas.job import (
    JobCreate,
    JobUpdate,
    JobResponse
)

from routers.auth import get_current_user


router = APIRouter(
    prefix="/jobs",
    tags=["Job Management"]
)


@router.get("/public")
def discover_published_jobs(
    keyword: Optional[str] = Query(default=None, max_length=100),
    location: Optional[str] = Query(default=None, max_length=100),
    work_mode: Optional[str] = Query(default=None, max_length=30),
    employment_type: Optional[str] = Query(default=None, max_length=50),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Job).filter(Job.status == "published")

    if keyword:
        term = f"%{keyword.strip()}%"
        query = query.filter(or_(
            Job.title.ilike(term),
            Job.company_name.ilike(term),
            Job.description.ilike(term),
        ))
    if location:
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))
    if work_mode:
        query = query.filter(Job.work_mode == work_mode)
    if employment_type:
        query = query.filter(Job.employment_type == employment_type)

    jobs = (
        query.order_by(Job.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "total": len(jobs),
        "skip": skip,
        "limit": limit,
        "jobs": [
            {
                "job_id": job.id,
                "title": job.title,
                "company_name": job.company_name,
                "location": job.location,
                "work_mode": job.work_mode,
                "employment_type": job.employment_type,
                "salary_min": job.salary_min,
                "salary_max": job.salary_max,
                "description": job.description,
                "required_skills": job.required_skills or [],
                "experience_required": job.experience_required,
                "created_at": job.created_at,
            }
            for job in jobs
        ],
    }


# -----------------------------------------
# HELPER: GET RECRUITER'S JOB
# -----------------------------------------

def get_recruiter_job(
    job_id: int,
    recruiter_id: int,
    db: Session
):

    job = db.query(Job).filter(
        Job.id == job_id,
        Job.recruiter_id == recruiter_id
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found or access denied."
        )

    return job


# -----------------------------------------
# 1. CREATE JOB
# -----------------------------------------

@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED
)
def create_job(
    job_data: JobCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.role != "recruiter":
        raise HTTPException(status_code=403, detail="Only recruiters can create jobs")
    if job_data.salary_min is not None and job_data.salary_max is not None:
        if job_data.salary_min > job_data.salary_max:
            raise HTTPException(
                status_code=400,
                detail="Minimum salary cannot exceed maximum salary."
            )

    new_job = Job(
        **job_data.model_dump(),
        recruiter_id=current_user.user_id,
        status="draft"
    )

    try:
        db.add(new_job)
        db.commit()
        db.refresh(new_job)

        return new_job

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create job. Please try again."
        )


# -----------------------------------------
# 2. GET ALL RECRUITER JOBS
# -----------------------------------------

@router.get(
    "/",
    response_model=list[JobResponse]
)
def get_all_jobs(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
    status_filter: Optional[str] = Query(
        default=None,
        alias="status"
    ),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100)
):

    query = db.query(Job).filter(
        Job.recruiter_id == current_user.user_id
    )

    if status_filter:
        if status_filter not in ["draft", "published", "closed"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid job status."
            )

        query = query.filter(
            Job.status == status_filter
        )

    return (
        query.order_by(Job.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


# -----------------------------------------
# 3. SEARCH RECRUITER'S JOBS
# -----------------------------------------

@router.get(
    "/search",
    response_model=list[JobResponse]
)
def search_jobs(
    keyword: str = Query(..., min_length=2),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    search_term = f"%{keyword.strip()}%"
    return (
        db.query(Job)
        .filter(
            Job.recruiter_id == current_user.user_id,
            or_(
                Job.title.ilike(search_term),
                Job.company_name.ilike(search_term),
                Job.description.ilike(search_term),
                Job.location.ilike(search_term)
            )
        )
        .order_by(Job.created_at.desc())
        .all()
    )


# -----------------------------------------
# 4. GET SINGLE JOB
# -----------------------------------------

@router.get(
    "/{job_id}",
    response_model=JobResponse
)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    return get_recruiter_job(
        job_id,
        current_user.user_id,
        db
    )


# -----------------------------------------
# 4. UPDATE JOB
# -----------------------------------------

@router.put(
    "/{job_id}",
    response_model=JobResponse
)
def update_job(
    job_id: int,
    job_data: JobUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if job_data.salary_min is not None and job_data.salary_max is not None:
        if job_data.salary_min > job_data.salary_max:
            raise HTTPException(
                status_code=400,
                detail="Minimum salary cannot exceed maximum salary."
            )

    job = get_recruiter_job(
        job_id,
        current_user.user_id,
        db
    )

    if job.status == "closed":
        raise HTTPException(
            status_code=400,
            detail="Closed jobs cannot be updated."
        )

    update_data = job_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(job, key, value)

    try:
        db.commit()
        db.refresh(job)
        return job

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update job."
        )


# -----------------------------------------
# 5. DELETE JOB
# -----------------------------------------

@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    job = get_recruiter_job(
        job_id,
        current_user.user_id,
        db
    )

    try:
        db.delete(job)
        db.commit()

        return {
            "success": True,
            "message": "Job deleted successfully.",
            "job_id": job_id
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to delete job."
        )


# -----------------------------------------
# 6. PUBLISH JOB
# -----------------------------------------

@router.patch(
    "/{job_id}/publish",
    response_model=JobResponse
)
def publish_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    job = get_recruiter_job(
        job_id,
        current_user.user_id,
        db
    )

    if job.status == "closed":
        raise HTTPException(
            status_code=400,
            detail="Closed jobs cannot be published."
        )

    job.status = "published"

    try:
        db.commit()
        db.refresh(job)
        return job

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to publish job."
        )


# -----------------------------------------
# 7. CLOSE JOB
# -----------------------------------------

@router.patch(
    "/{job_id}/close",
    response_model=JobResponse
)
def close_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    job = get_recruiter_job(
        job_id,
        current_user.user_id,
        db
    )

    job.status = "closed"

    try:
        db.commit()
        db.refresh(job)
        return job

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to close job."
        )


# -----------------------------------------
