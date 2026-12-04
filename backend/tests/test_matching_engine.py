import unittest

from modules.matching_engine import (
    build_job_profile,
    build_resume_profile,
    normalize_skill,
    score_job_match,
    score_profiles,
)
from modules.ranking_engine import rank_matches
from modules.resume_parser import extract_skills


class MatchingEngineTests(unittest.TestCase):
    def test_skill_aliases_are_normalized(self):
        self.assertEqual(normalize_skill("JS"), "javascript")
        self.assertEqual(normalize_skill("NodeJS"), "node.js")
        self.assertEqual(normalize_skill("Postgres"), "postgresql")
        self.assertEqual(normalize_skill("C++"), "c++")
        self.assertEqual(normalize_skill(".NET"), ".net")

    def test_resume_skill_extraction_respects_word_boundaries(self):
        skills = extract_skills(
            "Good communication; Go developer using Python and FastAPI."
        )
        self.assertEqual(skills, ["communication", "fastapi", "go", "python"])

    def test_common_words_do_not_become_skills(self):
        skills = extract_skills("We go to the next stage and rest after work.")
        self.assertEqual(skills, [])

    def test_required_skills_drive_score_and_explanation(self):
        result = score_job_match(
            resume_text="Python FastAPI SQLAlchemy backend developer with four years of experience.",
            job_title="Backend Engineer",
            job_description="Build and maintain reliable API services.",
            required_skills=["Python", "Fast API", "SQL Alchemy", "Postgres"],
            resume_skills=["python", "fastapi", "sqlalchemy"],
            experience_years=4,
            experience_required=3,
        )
        self.assertEqual(result["matched_skills"], ["fastapi", "python", "sqlalchemy"])
        self.assertEqual(result["missing_skills"], ["postgresql"])
        self.assertEqual(result["score_breakdown"]["skills"], 75.0)
        self.assertEqual(result["score_breakdown"]["experience_fit"], 100.0)
        self.assertGreater(result["match_percentage"], 50)

    def test_experience_requirement_does_not_lower_score_when_unstated(self):
        resume = build_resume_profile(
            "Python FastAPI backend engineer build services"
        )
        job = build_job_profile(
            "Backend Engineer",
            "Build Python FastAPI services.",
            required_skills=["Python", "FastAPI"],
        )
        result = score_profiles(resume, job)
        self.assertNotIn("experience_fit", result["score_breakdown"])
        self.assertEqual(result["match_percentage"], 100.0)

    def test_ranking_uses_skill_coverage_to_break_score_ties(self):
        matches = [
            {"job_id": 4, "match_percentage": 80, "matched_skills": ["python"]},
            {"job_id": 2, "match_percentage": 80, "matched_skills": ["python", "sql"]},
        ]
        ranked = rank_matches(matches)
        self.assertEqual([item["job_id"] for item in ranked], [2, 4])
        self.assertEqual([item["rank"] for item in ranked], [1, 2])

    def test_candidate_ranking_has_deterministic_tie_breaks(self):
        matches = [
            {"candidate_id": 9, "match_percentage": 80, "matched_skills": ["python"]},
            {"candidate_id": 3, "match_percentage": 80, "matched_skills": ["python"]},
        ]
        ranked = rank_matches(matches)
        self.assertEqual([item["candidate_id"] for item in ranked], [3, 9])
        self.assertEqual([item["rank"] for item in ranked], [1, 2])

    def test_empty_resume_and_job_have_zero_score(self):
        result = score_job_match("", "", "")
        self.assertEqual(result["match_percentage"], 0.0)


if __name__ == "__main__":
    unittest.main()
