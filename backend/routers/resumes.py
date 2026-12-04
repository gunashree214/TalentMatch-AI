
import logging
import os
import uuid
import zipfile

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    status
)

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Resume
from routers.auth import get_current_user
from modules.resume_parser import (
    extract_education,
    extract_experience_years,
    extract_skills,
    extract_text,
)


router = APIRouter(
    prefix="/resumes",
    tags=["Resume Management"]
)

logger = logging.getLogger(__name__)


# -----------------------------------------
# RESUME STORAGE CONFIGURATION
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = Path(
    os.getenv("RESUME_UPLOAD_DIR", str(BASE_DIR / "uploads" / "resumes"))
).resolve()

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_DOCX_UNCOMPRESSED_SIZE = 25 * 1024 * 1024
MAX_DOCX_ENTRIES = 2000
UPLOAD_CHUNK_SIZE = 64 * 1024


def validate_resume_file(file_path: Path, extension: str) -> None:
    if extension == ".pdf":
        with file_path.open("rb") as uploaded_file:
            if b"%PDF-" not in uploaded_file.read(1024):
                raise HTTPException(status_code=400, detail="Uploaded PDF file is invalid.")
        return

    try:
        with zipfile.ZipFile(file_path) as archive:
            entries = archive.infolist()
            if (
                len(entries) > MAX_DOCX_ENTRIES
                or sum(entry.file_size for entry in entries) > MAX_DOCX_UNCOMPRESSED_SIZE
            ):
                raise HTTPException(status_code=400, detail="Uploaded DOCX file is too large.")
            required_entries = {"[Content_Types].xml", "word/document.xml"}
            if not required_entries.issubset({entry.filename for entry in entries}):
                raise HTTPException(status_code=400, detail="Uploaded DOCX file is invalid.")
    except zipfile.BadZipFile as error:
        raise HTTPException(status_code=400, detail="Uploaded DOCX file is invalid.") from error


# -----------------------------------------
# 1. UPLOAD RESUME
# -----------------------------------------

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    temporary_path: Path | None = None
    file_path: Path | None = None
    resume_persisted = False

    try:
        if current_user.role != "candidate":
            raise HTTPException(
                status_code=403,
                detail="Only candidates can upload resumes."
            )

        file_name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        if (
            not file_name
            or len(file_name) > 255
            or any(ord(character) < 32 for character in file_name)
        ):
            raise HTTPException(status_code=400, detail="Invalid resume file name.")

        extension = Path(file_name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and DOCX files are allowed."
            )

        unique_filename = uuid.uuid4().hex
        temporary_path = UPLOAD_DIR / f".{unique_filename}.upload{extension}"
        file_path = UPLOAD_DIR / f"{unique_filename}{extension}"

        uploaded_size = 0
        with temporary_path.open("xb") as buffer:
            while chunk := await file.read(UPLOAD_CHUNK_SIZE):
                uploaded_size += len(chunk)
                if uploaded_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size must not exceed 5 MB.",
                    )
                buffer.write(chunk)

        if uploaded_size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        validate_resume_file(temporary_path, extension)
        try:
            extracted_text = extract_text(str(temporary_path))
        except Exception as error:
            logger.exception("Unable to parse uploaded resume")
            raise HTTPException(
                status_code=400,
                detail="The uploaded resume could not be read.",
            ) from error

        file_path = temporary_path.replace(file_path)
        new_resume = Resume(
            user_id=current_user.user_id,
            file_name=file_name,
            file_path=str(file_path),
            status="parsed",
            extracted_text=extracted_text,
            skills=extract_skills(extracted_text),
            experience_years=extract_experience_years(extracted_text),
            education=extract_education(extracted_text),
        )
        db.add(new_resume)
        db.commit()
        resume_persisted = True
        db.refresh(new_resume)

        return {
            "message": "Resume uploaded successfully.",
            "resume_id": new_resume.id,
            "file_name": new_resume.file_name,
            "status": new_resume.status
        }

    except HTTPException:
        raise
    except SQLAlchemyError as error:
        db.rollback()
        logger.exception("Unable to save uploaded resume")
        raise HTTPException(status_code=500, detail="Resume upload failed.") from error
    except OSError as error:
        logger.exception("Unable to store uploaded resume")
        raise HTTPException(status_code=500, detail="Resume upload failed.") from error

    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
        if not resume_persisted and file_path is not None and file_path.exists():
            file_path.unlink()
        await file.close()


# -----------------------------------------
# 2. GET ALL USER RESUMES
# -----------------------------------------

@router.get("/")
def get_all_resumes(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    resumes = db.query(Resume).filter(
        Resume.user_id == current_user.user_id
    ).order_by(
        Resume.id.desc()
    ).all()

    return {
        "total_resumes": len(resumes),
        "resumes": [
            {
                "resume_id": resume.id,
                "file_name": resume.file_name,
                "status": resume.status,
                "skills": resume.skills or [],
                "experience_years": resume.experience_years,
                "education": resume.education or [],
            }
            for resume in resumes
        ]
    }


# -----------------------------------------
# 3. GET SINGLE RESUME
# -----------------------------------------

@router.get("/{resume_id}")
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == current_user.user_id
    ).first()

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    return {
        "resume_id": resume.id,
        "file_name": resume.file_name,
        "status": resume.status,
        "skills": resume.skills or [],
        "experience_years": resume.experience_years,
        "education": resume.education or [],
    }


# -----------------------------------------
# 4. DELETE RESUME
# -----------------------------------------

@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):

    resume = db.query(Resume).filter(
        Resume.id == resume_id,
        Resume.user_id == current_user.user_id
    ).first()

    if not resume:
        raise HTTPException(
            status_code=404,
            detail="Resume not found."
        )

    try:
        file_path = Path(resume.file_path)

        db.delete(resume)
        db.commit()

        if file_path.is_file():
            file_path.unlink()

        return {
            "message": "Resume deleted successfully.",
            "resume_id": resume_id
        }

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to delete resume."
        )
