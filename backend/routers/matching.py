
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from database.connection import get_db
from database.models import Application, Job, MatchResult, Resume
from routers.auth import get_current_user
from modules.ranking_engine import rank_matches
from services.matching_service import persist_match_result, score_resume_for_job


router = APIRouter(
    prefix="/matching",
    tags=["AI Resume Matching"]
)


# -----------------------------------------
# 1. GET MATCHING JOBS
# -----------------------------------------

@router.get("/jobs")
def get_matching_jobs(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.role not in {"candidate", "recruiter"}:
        raise HTTPException(status_code=403, detail="Insufficient role permissions")

    jobs = db.query(Job).filter(
        Job.status == "published"
    ).all()

    return {
        "message": "Available jobs retrieved successfully",
        "total_jobs": len(jobs),
        "jobs": [
            {
                "job_id": job.id,
                "title": job.title,
                "company_name": job.company_name,
                "location": job.location,
                "description": job.description
            }
            for job in jobs
        ]
    }


# -----------------------------------------
# 2. MATCH RESUME WITH JOB
# -----------------------------------------

@router.get("/resume/{resume_id}/jobs")
def match_resume_with_jobs(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == current_user.user_id
    ).first()

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found"
        )

    jobs = db.query(Job).filter(
        Job.status == "published"
    ).order_by(Job.created_at.desc()).all()

    results = []
    for job in jobs:
        explanation = score_resume_for_job(resume, job)

        results.append({
            "job_id": job.id,
            "job_title": job.title,
            "company_name": job.company_name,
            "location": job.location,
            "match_percentage": explanation["match_percentage"],
            "matched_skills": explanation["matched_skills"],
            "missing_skills": explanation["missing_skills"],
            "score_breakdown": explanation["score_breakdown"],
            "message": explanation["reasoning"],
            "created_at": job.created_at.isoformat() if job.created_at else None,
        })

    results = rank_matches(results)

    jobs_by_id = {job.id: job for job in jobs}
    existing_matches = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.explanation))
        .filter(
            MatchResult.resume_id == resume.id,
            MatchResult.job_id.in_([job.id for job in jobs]),
        )
        .all()
        if jobs
        else []
    )
    existing_by_job_id = {match.job_id: match for match in existing_matches}

    for item in results:
        job = jobs_by_id[item["job_id"]]
        persist_match_result(
            db,
            resume,
            job,
            {
                "match_percentage": item["match_percentage"],
                "matched_skills": item["matched_skills"],
                "missing_skills": item["missing_skills"],
                "score_breakdown": item["score_breakdown"],
                "reasoning": item["message"],
            },
            job_rank=item["rank"],
            existing_match=existing_by_job_id.get(job.id),
            lookup_existing=False,
        )

    db.commit()

    return {
        "message": "Resume and job matching results",
        "resume_id": resume_id,
        "total_matches": len(results),
        "matches": [
            {
                "job_id": item["job_id"],
                "job_title": item["job_title"],
                "company_name": item["company_name"],
                "location": item["location"],
                "match_percentage": item["match_percentage"],
                "matched_skills": item["matched_skills"],
                "missing_skills": item["missing_skills"],
                "score_breakdown": item["score_breakdown"],
                "message": item["message"],
                "rank": item["rank"],
                "created_at": item["created_at"],
            }
            for item in results
        ],
    }


@router.get("/job/{job_id}/applicants")
def rank_applicants_for_job(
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
        .options(
            joinedload(Application.resume),
            joinedload(Application.candidate),
        )
        .filter(Application.job_id == job.id)
        .all()
    )
    results = []
    applications_by_id = {}

    for application in applications:
        score = score_resume_for_job(application.resume, job)
        applications_by_id[application.application_id] = application
        results.append({
            "application_id": application.application_id,
            "candidate_id": application.candidate_id,
            "candidate_name": application.candidate.name,
            "candidate_email": application.candidate.email,
            "resume_id": application.resume_id,
            "resume_skills": application.resume.skills or [],
            "experience_years": application.resume.experience_years,
            "status": application.status,
            "match_score": score["match_percentage"],
            "match_percentage": score["match_percentage"],
            "matched_skills": score["matched_skills"],
            "missing_skills": score["missing_skills"],
            "score_breakdown": score["score_breakdown"],
            "message": score["reasoning"],
            "applied_at": (
                application.created_at.isoformat()
                if application.created_at
                else None
            ),
        })

    ranked_results = rank_matches(results)
    resume_ids = [application.resume_id for application in applications]
    existing_matches = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.explanation))
        .filter(
            MatchResult.job_id == job.id,
            MatchResult.resume_id.in_(resume_ids),
        )
        .all()
        if resume_ids
        else []
    )
    existing_by_resume_id = {
        match.resume_id: match for match in existing_matches
    }

    for item in ranked_results:
        application = applications_by_id[item["application_id"]]
        application.match_score = item["match_percentage"]
        persist_match_result(
            db,
            application.resume,
            job,
            {
                "match_percentage": item["match_percentage"],
                "matched_skills": item["matched_skills"],
                "missing_skills": item["missing_skills"],
                "score_breakdown": item["score_breakdown"],
                "reasoning": item["message"],
            },
            candidate_rank=item["rank"],
            existing_match=existing_by_resume_id.get(application.resume_id),
            lookup_existing=False,
        )

    db.commit()
    return ranked_results


# -----------------------------------------
# 3. GET JOB DETAILS FOR MATCHING
# -----------------------------------------

@router.get("/job/{job_id}")
def get_job_for_matching(
    job_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    job = db.query(Job).filter(
        Job.id == job_id,
        Job.status == "published"
    ).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Published job not found"
        )

    return {
        "job_id": job.id,
        "title": job.title,
        "company_name": job.company_name,
        "location": job.location,
        "description": job.description
    }
