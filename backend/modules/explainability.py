from __future__ import annotations

from typing import Iterable, Optional

from modules.matching_engine import score_job_match


def explain_match(
    resume_text: str,
    job_title: str,
    job_description: str,
    required_skills: Optional[Iterable[str]] = None,
    resume_skills: Optional[Iterable[str]] = None,
    experience_years: Optional[float] = None,
    experience_required: Optional[float] = None,
) -> dict:
    result = score_job_match(
        resume_text=resume_text,
        job_title=job_title,
        job_description=job_description,
        required_skills=required_skills,
        resume_skills=resume_skills,
        experience_years=experience_years,
        experience_required=experience_required,
    )
    return {
        **result,
        "reasoning": (
            f"{result['reasoning']}. "
            f"Overall score combines skill coverage, role-text relevance"
            f"{' and experience fit' if experience_required is not None else ''}."
        ),
    }
