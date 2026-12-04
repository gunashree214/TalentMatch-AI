import unittest

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base
from database.models import Job, User
from routers.jobs import update_job
from schemas.job import JobUpdate


class JobValidationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.session = sessionmaker(bind=self.engine)()
        self.recruiter = User(
            name="Recruiter",
            email="validation-recruiter@example.com",
            password_hash="unused",
            role="recruiter",
        )
        self.session.add(self.recruiter)
        self.session.flush()
        self.job = Job(
            recruiter_id=self.recruiter.user_id,
            title="Software Engineer",
            company_name="Example Company",
            location="Remote",
            description="Build and maintain application services.",
            status="draft",
            salary_min=60000,
            salary_max=100000,
        )
        self.session.add(self.job)
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def test_job_status_rejects_unknown_values(self):
        with self.assertRaises(ValidationError):
            JobUpdate(status="archived")

    def test_job_input_limits_reject_unbounded_skills_and_non_finite_salary(self):
        with self.assertRaises(ValidationError):
            JobUpdate(required_skills=["Python"] * 101)

        with self.assertRaises(ValidationError):
            JobUpdate(salary_min=float("inf"))

    def test_partial_salary_update_checks_against_existing_value(self):
        with self.assertRaises(HTTPException) as error:
            update_job(
                self.job.id,
                JobUpdate(salary_max=50000),
                self.session,
                self.recruiter,
            )

        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(self.job.salary_max, 100000)


if __name__ == "__main__":
    unittest.main()
