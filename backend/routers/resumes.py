
import os
import uuid

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    status
)

from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import Resume
from routers.auth import get_current_user
from modules.resume_parser import extract_experience_years, extract_skills, extract_text


router = APIRouter(
    prefix="/resumes",
    tags=["Resume Management"]
)


# -----------------------------------------
# RESUME STORAGE CONFIGURATION
# -----------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "uploads" / "resumes"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)

ALLOWED_EXTENSIONS = {".pdf", ".docx"}

MAX_FILE_SIZE = 5 * 1024 * 1024


# -----------------------------------------
# 1. UPLOAD RESUME
# -----------------------------------------

@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    if current_user.role != "candidate":
        raise HTTPException(
            status_code=403,
            detail="Only candidates can upload resumes."
        )

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed."
        )

    if file.content_type not in [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/octet-stream"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid file type."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must not exceed 5 MB."
        )

    unique_filename = f"{uuid.uuid4().hex}{extension}"

    file_path = UPLOAD_DIR / unique_filename

    try:
        with open(file_path, "wb") as buffer:
            buffer.write(content)

        new_resume = Resume(
            user_id=current_user.user_id,
            file_name=file.filename,
            file_path=str(file_path),
            status="uploaded"
        )

        db.add(new_resume)
        db.commit()
        db.refresh(new_resume)

        try:
            extracted_text = extract_text(str(file_path))
            new_resume.extracted_text = extracted_text
            new_resume.skills = extract_skills(extracted_text)
            new_resume.experience_years = extract_experience_years(extracted_text)
            new_resume.status = "parsed"
            db.commit()
            db.refresh(new_resume)
        except Exception as error:
            db.rollback()
            new_resume.status = "uploaded"
            new_resume.parse_error = str(error)
            db.commit()

        return {
            "message": "Resume uploaded successfully.",
            "resume_id": new_resume.id,
            "file_name": new_resume.file_name,
            "status": new_resume.status
        }

    except Exception:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail="Resume upload failed."
        )

    finally:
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
                "status": resume.status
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
        "status": resume.status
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
