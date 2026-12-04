from modules.matching_engine import JobProfile, build_job_profile


def parse_job_text(title: str, description: str, required_skills: list[str] | None = None) -> str:
    skills = ", ".join(required_skills or [])
    return "\n".join(part for part in (title, skills, description) if part).strip()


def parse_job_profile(
    title: str,
    description: str,
    required_skills: list[str] | None = None,
    experience_required: float | None = None,
) -> JobProfile:
    return build_job_profile(
        title,
        description,
        required_skills=required_skills,
        experience_required=experience_required,
    )