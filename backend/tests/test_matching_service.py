import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base
from database.models import Job, MatchResult, Resume, User
from services.matching_service import persist_match_result, score_resume_for_job


class MatchingServiceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session = sessionmaker(bind=self.engine)()

        recruiter = User(
            name="Recruiter",
            email="recruiter@example.com",
            password_hash="unused",
            role="recruiter",
        )
        candidate = User(
            name="Candidate",
            email="candidate@example.com",
            password_hash="unused",
            role="candidate",
        )
        self.session.add_all([recruiter, candidate])
        self.session.flush()

        self.job = Job(
            recruiter_id=recruiter.user_id,
            title="Backend Engineer",
            company_name="Example",
            location="Remote",
            description="Build Python and FastAPI services.",
            required_skills=["Python", "FastAPI"],
            experience_required=2,
            status="published",
        )
        self.resume = Resume(
            user_id=candidate.user_id,
            file_name="resume.pdf",
            file_path="resume.pdf",
            status="parsed",
            extracted_text="Python FastAPI backend engineer with three years experience.",
            skills=["python", "fastapi"],
            experience_years=3,
        )
        self.session.add_all([self.job, self.resume])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def test_match_upsert_persists_explanation_and_separate_rank_scopes(self):
        score = score_resume_for_job(self.resume, self.job)
        persist_match_result(self.session, self.resume, self.job, score, job_rank=2)
        persist_match_result(
            self.session,
            self.resume,
            self.job,
            score,
            candidate_rank=1,
        )
        self.session.commit()

        match = self.session.query(MatchResult).one()
        self.assertEqual(match.match_score, score["match_percentage"])
        self.assertEqual(match.rank, 2)
        self.assertEqual(match.candidate_rank, 1)
        self.assertEqual(match.explanation.matched_skills, ["fastapi", "python"])
        self.assertEqual(
            match.explanation.score_breakdown,
            score["score_breakdown"],
        )


if __name__ == "__main__":
    unittest.main()
