import asyncio
import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from docx import Document
from fastapi import HTTPException, UploadFile
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.connection import Base
from database.models import Resume, User
from routers.resumes import (
    MAX_DOCX_UNCOMPRESSED_SIZE,
    MAX_FILE_SIZE,
    upload_resume,
)


class ResumeUploadTests(unittest.TestCase):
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
            email="upload-candidate@example.com",
            password_hash="unused",
            role="candidate",
        )
        self.session.add(self.candidate)
        self.session.commit()
        self.upload_directory = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(bind=self.engine)
        self.engine.dispose()
        self.upload_directory.cleanup()

    def upload(self, file_name: str, content: bytes):
        uploaded_file = UploadFile(filename=file_name, file=io.BytesIO(content))
        with patch("routers.resumes.UPLOAD_DIR", Path(self.upload_directory.name)):
            return asyncio.run(upload_resume(uploaded_file, self.session, self.candidate))

    def test_rejects_pdf_extension_with_non_pdf_content(self):
        with self.assertRaises(HTTPException) as error:
            self.upload("resume.pdf", b"not a PDF")

        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(self.session.query(Resume).count(), 0)
        self.assertEqual(list(Path(self.upload_directory.name).iterdir()), [])

    def test_rejects_oversized_upload_without_leaving_partial_file(self):
        with self.assertRaises(HTTPException) as error:
            self.upload("resume.pdf", b"%PDF-" + b"x" * MAX_FILE_SIZE)

        self.assertEqual(error.exception.status_code, 413)
        self.assertEqual(self.session.query(Resume).count(), 0)
        self.assertEqual(list(Path(self.upload_directory.name).iterdir()), [])

    def test_rejects_docx_with_excessive_uncompressed_size(self):
        document_stream = io.BytesIO()
        with zipfile.ZipFile(document_stream, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", "<Types/>")
            archive.writestr(
                "word/document.xml",
                b"A" * (MAX_DOCX_UNCOMPRESSED_SIZE + 1),
            )

        with self.assertRaises(HTTPException) as error:
            self.upload("resume.docx", document_stream.getvalue())

        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(self.session.query(Resume).count(), 0)
        self.assertEqual(list(Path(self.upload_directory.name).iterdir()), [])

    def test_accepts_docx_and_stores_only_a_generated_file_path(self):
        document_stream = io.BytesIO()
        document = Document()
        document.add_paragraph("EDUCATION")
        document.add_paragraph("BSc Computer Science")
        document.save(document_stream)

        response = self.upload(
            r"C:\fakepath\resume.docx",
            document_stream.getvalue(),
        )

        resume = self.session.query(Resume).one()
        self.assertEqual(response["status"], "parsed")
        self.assertEqual(resume.file_name, "resume.docx")
        self.assertEqual(resume.education, ["BSc Computer Science"])
        self.assertTrue(Path(resume.file_path).is_file())
        self.assertEqual(Path(resume.file_path).parent, Path(self.upload_directory.name))


if __name__ == "__main__":
    unittest.main()
