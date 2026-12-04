import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base
from database.models import Job, SavedJob, User
from routers.jobs import get_saved_jobs, save_job, unsave_job


class SavedJobTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.candidate = User(
            name="Candidate",
            email="candidate@example.com",
            password_hash="unused",
            role="candidate",
        )
        self.other_candidate = User(
            name="Other Candidate",
            email="other@example.com",
            password_hash="unused",
            role="candidate",
        )
        self.recruiter = User(
            name="Recruiter",
            email="recruiter@example.com",
            password_hash="unused",
            role="recruiter",
        )
        self.session.add_all([
            self.candidate,
            self.other_candidate,
            self.recruiter,
        ])
        self.session.flush()

        self.job = Job(
            recruiter_id=self.recruiter.user_id,
            title="Backend Engineer",
            company_name="Example",
            location="Remote",
            description="Build Python services.",
            required_skills=["Python"],
            status="published",
        )
        self.draft_job = Job(
            recruiter_id=self.recruiter.user_id,
            title="Draft Engineer",
            company_name="Example",
            location="Remote",
            description="Build Python services.",
            required_skills=["Python"],
            status="draft",
        )
        self.session.add_all([self.job, self.draft_job])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def test_saving_is_idempotent_and_private_to_each_candidate(self):
        self.assertTrue(save_job(self.job.id, self.session, self.candidate)["saved"])
        self.assertTrue(save_job(self.job.id, self.session, self.candidate)["saved"])
        save_job(self.job.id, self.session, self.other_candidate)

        saved = get_saved_jobs(self.session, self.candidate)
        self.assertEqual(saved["total"], 1)
        self.assertEqual(saved["jobs"][0]["job_id"], self.job.id)
        self.assertEqual(
            self.session.query(SavedJob).filter_by(
                user_id=self.candidate.user_id,
                job_id=self.job.id,
            ).count(),
            1,
        )

    def test_candidates_cannot_save_unpublished_jobs_or_recruiter_jobs(self):
        with self.assertRaises(HTTPException) as role_error:
            save_job(self.job.id, self.session, self.recruiter)
        self.assertEqual(role_error.exception.status_code, 403)

        with self.assertRaises(HTTPException) as job_error:
            save_job(self.draft_job.id, self.session, self.candidate)
        self.assertEqual(job_error.exception.status_code, 404)

    def test_unsaving_is_idempotent(self):
        save_job(self.job.id, self.session, self.candidate)

        self.assertFalse(unsave_job(self.job.id, self.session, self.candidate)["saved"])
        self.assertFalse(unsave_job(self.job.id, self.session, self.candidate)["saved"])
        self.assertEqual(get_saved_jobs(self.session, self.candidate)["total"], 0)


if __name__ == "__main__":
    unittest.main()
