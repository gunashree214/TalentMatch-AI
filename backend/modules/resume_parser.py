from pathlib import Path
import re

import pymupdf
from docx import Document
from modules.matching_engine import extract_skills


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        text = []
        with pymupdf.open(path) as document:
            for page in document:
                text.append(page.get_text())
        return "\n".join(text).strip()

    if extension == ".docx":
        document = Document(path)
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        return "\n".join(paragraphs).strip()

    raise ValueError("Unsupported resume file type")


def extract_experience_years(text: str) -> float | None:
    patterns = (
        r"(\d+(?:\.\d+)?)\s*(?:\+?\s*)years?\s+(?:of\s+)?(?:experience|work)",
        r"(?:experience|worked)\s*(?:for\s*)?(\d+(?:\.\d+)?)\s*years?",
    )
    values = []
    for pattern in patterns:
        values.extend(float(value) for value in re.findall(pattern, text.lower()))
    return max(values) if values else None