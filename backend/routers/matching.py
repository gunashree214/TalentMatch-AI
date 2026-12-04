
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Job, Resume, MatchResult, Explanation
from routers.auth import get_current_user
from modules.matching_engine import build_job_profile, build_resume_profile, score_profiles
from modules.ranking_engine import rank_matches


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
    resume_profile = build_resume_profile(
        resume.extracted_text or "",
        skills=resume.skills or [],
        experience_years=resume.experience_years,
    )

    for job in jobs:
        job_profile = build_job_profile(
            job.title,
            job.description,
            required_skills=job.required_skills or [],
            experience_required=job.experience_required,
        )
        explanation = score_profiles(resume_profile, job_profile)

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

    existing_matches = db.query(MatchResult).filter(
        MatchResult.resume_id == resume.id,
        MatchResult.job_id.in_([job.id for job in jobs]),
    ).all() if jobs else []
    existing_by_job_id = {match.job_id: match for match in existing_matches}
    jobs_by_id = {job.id: job for job in jobs}

    for item in results:
        job = jobs_by_id[item["job_id"]]
        existing = existing_by_job_id.get(job.id)

        if existing:
            existing.match_score = item["match_percentage"]
            existing.rank = item["rank"]
            if existing.explanation is None:
                existing.explanation = Explanation(
                    matched_skills=item["matched_skills"],
                    missing_skills=item["missing_skills"],
                    reasoning=item["message"]
                )
            else:
                existing.explanation.matched_skills = item["matched_skills"]
                existing.explanation.missing_skills = item["missing_skills"]
                existing.explanation.reasoning = item["message"]
        else:
            match = MatchResult(
                resume_id=resume.id,
                job_id=job.id,
                match_score=item["match_percentage"],
                rank=item["rank"],
                explanation=Explanation(
                    matched_skills=item["matched_skills"],
                    missing_skills=item["missing_skills"],
                    reasoning=item["message"]
                )
            )
            db.add(match)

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
