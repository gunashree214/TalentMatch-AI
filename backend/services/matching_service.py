from sqlalchemy.orm import Session, joinedload

from database.models import Explanation, Job, MatchResult, Resume
from modules.matching_engine import build_job_profile, build_resume_profile, score_profiles


def score_resume_for_job(resume: Resume, job: Job) -> dict:
    resume_profile = build_resume_profile(
        resume.extracted_text or "",
        skills=resume.skills or [],
        experience_years=resume.experience_years,
    )
    job_profile = build_job_profile(
        job.title,
        job.description,
        required_skills=job.required_skills or [],
        experience_required=job.experience_required,
    )
    return score_profiles(resume_profile, job_profile)


def persist_match_result(
    db: Session,
    resume: Resume,
    job: Job,
    score: dict,
    *,
    job_rank: int | None = None,
    candidate_rank: int | None = None,
    existing_match: MatchResult | None = None,
    lookup_existing: bool = True,
) -> MatchResult:
    match = existing_match
    if lookup_existing:
        match = (
            db.query(MatchResult)
            .options(joinedload(MatchResult.explanation))
            .filter(
                MatchResult.resume_id == resume.id,
                MatchResult.job_id == job.id,
            )
            .first()
        )

    if match is None:
        match = MatchResult(
            resume_id=resume.id,
            job_id=job.id,
            match_score=score["match_percentage"],
            rank=job_rank,
            candidate_rank=candidate_rank,
        )
        db.add(match)
        db.flush()
    else:
        match.match_score = score["match_percentage"]
        if job_rank is not None:
            match.rank = job_rank
        if candidate_rank is not None:
            match.candidate_rank = candidate_rank

    explanation = match.explanation
    if explanation is None:
        explanation = Explanation(match_id=match.match_id)
        db.add(explanation)

    explanation.matched_skills = score["matched_skills"]
    explanation.missing_skills = score["missing_skills"]
    explanation.score_breakdown = score["score_breakdown"]
    explanation.reasoning = score["reasoning"]
    return match
