import tempfile
import unittest
from pathlib import Path

from docx import Document
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base
from database.models import Resume, User
from modules.resume_parser import extract_education, extract_text
from routers.resumes import get_all_resumes, get_resume


class ResumeAnalysisTests(unittest.TestCase):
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
        self.session.add_all([self.candidate, self.other_candidate])
        self.session.flush()
        self.resume = Resume(
            user_id=self.candidate.user_id,
            file_name="resume.docx",
            file_path="private/resume.docx",
            status="parsed",
            extracted_text="private resume text",
            skills=["python", "fastapi"],
            experience_years=4,
            education=["BSc Computer Science, Example University, 2022"],
        )
        self.session.add(self.resume)
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()

    def test_extracts_education_section_until_the_next_section(self):
        text = (
            "Riya Example\n"
            "EDUCATION\n"
            "B.Tech in Computer Science, North University, 2022\n"
            "Certificate in Data Analytics\n"
            "EXPERIENCE\n"
            "Worked for 5 years as an engineer\n"
        )
        self.assertEqual(
            extract_education(text),
            [
                "B.Tech in Computer Science, North University, 2022",
                "Certificate in Data Analytics",
            ],
        )

    def test_extracts_education_from_inline_heading_and_without_a_heading(self):
        inline = extract_education(
            "Education: BSc Computer Science\nExample University, 2021\nSkills\nPython"
        )
        self.assertEqual(inline, ["BSc Computer Science", "Example University, 2021"])
        self.assertEqual(
            extract_education("Bachelor of Science\nExample College\nPython developer"),
            ["Bachelor of Science", "Example College"],
        )

    def test_docx_table_text_is_included_in_extracted_resume_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "resume.docx"
            document = Document()
            document.add_paragraph("EDUCATION")
            table = document.add_table(rows=1, cols=2)
            table.cell(0, 0).text = "BSc Computer Science"
            table.cell(0, 1).text = "Example University, 2022"
            document.add_paragraph("EXPERIENCE")
            document.save(path)

            extracted = extract_text(str(path))

        self.assertLess(extracted.index("EDUCATION"), extracted.index("BSc"))
        self.assertLess(extracted.index("BSc"), extracted.index("EXPERIENCE"))
        self.assertEqual(
            extract_education(extracted),
            ["BSc Computer Science", "Example University, 2022"],
        )

    def test_resume_endpoints_return_analysis_without_file_contents_or_path(self):
        response = get_all_resumes(self.session, self.candidate)
        listed_resume = response["resumes"][0]
        self.assertEqual(listed_resume["skills"], ["python", "fastapi"])
        self.assertEqual(listed_resume["experience_years"], 4)
        self.assertEqual(
            listed_resume["education"],
            ["BSc Computer Science, Example University, 2022"],
        )
        self.assertNotIn("file_path", listed_resume)
        self.assertNotIn("extracted_text", listed_resume)

        detail = get_resume(self.resume.id, self.session, self.candidate)
        self.assertEqual(detail["education"], listed_resume["education"])
        with self.assertRaises(HTTPException) as error:
            get_resume(self.resume.id, self.session, self.other_candidate)
        self.assertEqual(error.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
