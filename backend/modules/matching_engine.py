from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Optional


SKILL_ALIASES = {
    "python": ("python",),
    "javascript": ("javascript", "js", "ecmascript"),
    "typescript": ("typescript", "ts"),
    "java": ("java",),
    "c++": ("c++", "cpp"),
    "c#": ("c#", "c sharp"),
    "go": ("golang", "go"),
    "rust": ("rust",),
    "php": ("php",),
    "ruby": ("ruby",),
    "kotlin": ("kotlin",),
    "swift": ("swift",),
    "r": ("r programming",),
    "html": ("html", "html5"),
    "css": ("css", "css3"),
    "react": ("react", "react.js", "reactjs"),
    "next.js": ("next.js", "nextjs", "next"),
    "vue.js": ("vue", "vue.js", "vuejs"),
    "angular": ("angular", "angular.js", "angularjs"),
    "node.js": ("node.js", "nodejs", "node"),
    "express.js": ("express", "express.js", "expressjs"),
    "fastapi": ("fastapi", "fast api"),
    "sqlalchemy": ("sqlalchemy", "sql alchemy"),
    "pydantic": ("pydantic",),
    "pytest": ("pytest",),
    "microservices": ("microservices", "microservice architecture"),
    "system design": ("system design",),
    "django": ("django",),
    "flask": ("flask",),
    "spring boot": ("spring boot", "springboot"),
    "rest api": ("rest api", "restful api", "rest"),
    "graphql": ("graphql", "graph ql"),
    "sql": ("sql",),
    "mysql": ("mysql",),
    "postgresql": ("postgresql", "postgres", "psql"),
    "mongodb": ("mongodb", "mongo db"),
    "redis": ("redis",),
    "elasticsearch": ("elasticsearch", "elastic search", "opensearch"),
    "aws": ("aws", "amazon web services"),
    "azure": ("azure", "microsoft azure"),
    "gcp": ("gcp", "google cloud", "google cloud platform"),
    "docker": ("docker",),
    "kubernetes": ("kubernetes", "k8s"),
    "terraform": ("terraform",),
    "ci/cd": ("ci/cd", "continuous integration", "continuous deployment"),
    "linux": ("linux",),
    "git": ("git", "github", "gitlab"),
    "machine learning": ("machine learning", "ml"),
    "deep learning": ("deep learning",),
    "nlp": ("nlp", "natural language processing"),
    "tensorflow": ("tensorflow",),
    "pytorch": ("pytorch", "torch"),
    "scikit-learn": ("scikit-learn", "scikit learn", "sklearn"),
    "pandas": ("pandas",),
    "numpy": ("numpy",),
    "spark": ("apache spark", "spark"),
    "airflow": ("apache airflow", "airflow"),
    "snowflake": ("snowflake",),
    "dbt": ("dbt", "data build tool"),
    "power bi": ("power bi", "powerbi"),
    "tableau": ("tableau",),
    "jira": ("jira",),
    "agile": ("agile",),
    "scrum": ("scrum",),
    "figma": ("figma",),
    "product management": ("product management",),
    "communication": ("communication", "stakeholder communication"),
    "project management": ("project management",),
    ".net": (".net", "dotnet", "dot net"),
    "data analysis": ("data analysis", "data analytics"),
    "data visualization": ("data visualization", "data viz"),
    "excel": ("excel", "microsoft excel"),
    "leadership": ("leadership",),
    "testing": ("software testing", "testing"),
}

ALIAS_TO_SKILL = {
    alias: canonical
    for canonical, aliases in SKILL_ALIASES.items()
    for alias in aliases
}

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "for",
    "from", "has", "have", "in", "into", "is", "it", "its", "of", "on",
    "or", "our", "that", "the", "their", "this", "to", "was", "we", "will",
    "with", "you", "your", "we", "they", "them", "role", "job", "work",
    "team", "company", "candidate", "experience", "years", "year", "skills",
    "skill", "required", "requirements", "responsibilities", "responsibility",
    "ability", "strong", "excellent", "including", "such", "using", "use",
    "looking", "seeking", "join", "opportunity", "preferred", "plus", "etc",
}

TOKEN_PATTERN = re.compile(r"[a-z0-9][a-z0-9+#./-]*")
AMBIGUOUS_ALIASES = {"go", "next", "node", "rest"}


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").casefold()).strip()


def normalize_skill(skill: str) -> str:
    normalized = normalize_text(skill)
    normalized = normalized.strip(" \t\r\n,;:")
    return ALIAS_TO_SKILL.get(normalized, normalized)


def extract_skills(text: str) -> list[str]:
    normalized_text = f" {normalize_text(text)} "
    found = set()

    # Match longer phrases first; boundaries avoid matches such as "go" in "good".
    aliases = sorted(ALIAS_TO_SKILL, key=lambda value: (-len(value), value))
    for alias in aliases:
        if alias in AMBIGUOUS_ALIASES:
            continue
        pattern = re.escape(alias).replace(r"\ ", r"\s+")
        if re.search(rf"(?<![a-z0-9]){pattern}(?![a-z0-9])", normalized_text):
            found.add(ALIAS_TO_SKILL[alias])
    if re.search(r"(?<![a-z0-9])go(?:lang)?\s+(?:language|developer|engineer|programming)", normalized_text):
        found.add("go")
    return sorted(found)


def extract_keywords(text: str) -> set[str]:
    return {
        token.strip("./-")
        for token in TOKEN_PATTERN.findall(normalize_text(text))
        if len(token.strip("./-")) > 1
        and token.strip("./-") not in STOP_WORDS
    }


@dataclass(frozen=True)
class ResumeProfile:
    skills: frozenset[str]
    keywords: frozenset[str]
    experience_years: Optional[float]


@dataclass(frozen=True)
class JobProfile:
    title: str
    skills: frozenset[str]
    title_keywords: frozenset[str]
    description_keywords: frozenset[str]
    experience_required: Optional[float]


def build_resume_profile(
    text: str,
    skills: Optional[Iterable[str]] = None,
    experience_years: Optional[float] = None,
) -> ResumeProfile:
    detected_skills = set(extract_skills(text))
    if skills:
        detected_skills.update(
            normalize_skill(skill) for skill in skills if skill and skill.strip()
        )
    return ResumeProfile(
        skills=frozenset(detected_skills),
        keywords=frozenset(extract_keywords(text)),
        experience_years=experience_years,
    )


def build_job_profile(
    title: str,
    description: str,
    required_skills: Optional[Iterable[str]] = None,
    experience_required: Optional[float] = None,
) -> JobProfile:
    explicit_skills = {
        normalize_skill(skill)
        for skill in (required_skills or [])
        if skill and skill.strip()
    }
    job_text = f"{title}\n{description}"
    target_skills = explicit_skills or set(extract_skills(job_text))
    return JobProfile(
        title=title,
        skills=frozenset(target_skills),
        title_keywords=frozenset(extract_keywords(title)),
        description_keywords=frozenset(extract_keywords(description)),
        experience_required=experience_required,
    )


def _coverage_score(required: frozenset[str], available: frozenset[str]) -> float:
    if not required:
        return 0.0
    return round(100 * len(required.intersection(available)) / len(required), 2)


def score_profiles(resume: ResumeProfile, job: JobProfile) -> dict:
    matched_skills = sorted(resume.skills.intersection(job.skills))
    missing_skills = sorted(job.skills.difference(resume.skills))
    skill_score = _coverage_score(job.skills, resume.skills)

    title_score = _coverage_score(job.title_keywords, resume.keywords)
    description_score = _coverage_score(job.description_keywords, resume.keywords)
    if job.title_keywords and job.description_keywords:
        content_score = round(title_score * 0.4 + description_score * 0.6, 2)
    else:
        content_score = title_score or description_score

    experience_score = None
    if job.experience_required is not None:
        if resume.experience_years is None:
            experience_score = 50.0
        elif job.experience_required <= 0 or resume.experience_years >= job.experience_required:
            experience_score = 100.0
        else:
            experience_score = round(
                100 * resume.experience_years / job.experience_required,
                2,
            )

    components = {"skills": skill_score, "content_relevance": content_score}
    if experience_score is not None:
        components["experience_fit"] = experience_score

    if job.skills:
        if experience_score is not None:
            weights = {
                "skills": 0.65,
                "content_relevance": 0.25,
                "experience_fit": 0.10,
            }
        else:
            weights = {"skills": 0.65, "content_relevance": 0.35}
    else:
        if experience_score is not None:
            weights = {"content_relevance": 0.80, "experience_fit": 0.20}
        else:
            weights = {"content_relevance": 1.0}

    weighted_score = sum(components[name] * weight for name, weight in weights.items())
    score = round(max(0.0, min(100.0, weighted_score)), 2)
    skill_summary = (
        f"{len(matched_skills)} of {len(job.skills)} target skills match"
        if job.skills
        else "No structured skills were listed; score uses resume and role text"
    )

    return {
        "match_percentage": score,
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "score_breakdown": components,
        "reasoning": skill_summary,
    }


def score_job_match(
    resume_text: str,
    job_title: str,
    job_description: str,
    required_skills: Optional[Iterable[str]] = None,
    resume_skills: Optional[Iterable[str]] = None,
    experience_years: Optional[float] = None,
    experience_required: Optional[float] = None,
) -> dict:
    resume_profile = build_resume_profile(
        resume_text,
        skills=resume_skills,
        experience_years=experience_years,
    )
    job_profile = build_job_profile(
        job_title,
        job_description,
        required_skills=required_skills,
        experience_required=experience_required,
    )
    return score_profiles(resume_profile, job_profile)


def calculate_match_score(resume_text: str, job_text: str) -> float:
    """Compatibility helper for callers that only have two plain-text documents."""
    return score_job_match(resume_text, "", job_text)["match_percentage"]
