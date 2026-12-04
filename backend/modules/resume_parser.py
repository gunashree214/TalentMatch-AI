from pathlib import Path
import re

import pymupdf
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from modules.matching_engine import extract_skills as extract_skills


EDUCATION_HEADING = re.compile(
    r"^(?:education|academic background|academic qualifications|qualifications)"
    r"(?:\s+(?:and|&)\s+(?:certifications|training))?\s*:?\s*(.*)$",
    re.IGNORECASE,
)
SECTION_HEADING = re.compile(
    r"^(?:professional\s+)?(?:work\s+)?"
    r"(?:experience|employment|skills|projects|certifications|awards|"
    r"references|languages|publications|summary|profile|objective|"
    r"activities|interests)\s*:?\s*$",
    re.IGNORECASE,
)
EDUCATION_KEYWORDS = re.compile(
    r"\b(?:bachelor(?:'s)?|master(?:'s)?|ph\.?d|doctorate|associate(?:'s)?|"
    r"diploma|b\.?\s*tech|m\.?\s*tech|b\.?\s*e\.?|b\.?\s*sc|m\.?\s*sc|"
    r"bca|mca|mba|university|college|institute)\b",
    re.IGNORECASE,
)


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
        text_parts = []
        for element in document.element.body.iterchildren():
            if isinstance(element, CT_P):
                text_parts.append(Paragraph(element, document).text)
            elif isinstance(element, CT_Tbl):
                table = Table(element, document)
                text_parts.extend(
                    cell.text
                    for row in table.rows
                    for cell in row.cells
                )
        return "\n".join(text for text in text_parts if text.strip()).strip()

    raise ValueError("Unsupported resume file type")


def extract_education(text: str) -> list[str]:
    lines = [
        re.sub(r"\s+", " ", line.strip().lstrip("•*- ").strip())
        for line in text.splitlines()
    ]
    education_lines = []
    in_education_section = False

    for line in lines:
        if not line:
            continue

        heading = EDUCATION_HEADING.match(line)
        if heading:
            in_education_section = True
            inline_details = heading.group(1).strip()
            if inline_details:
                education_lines.append(inline_details)
            continue

        if in_education_section:
            if SECTION_HEADING.match(line):
                break
            education_lines.append(line)

    if not in_education_section:
        education_lines = [
            line for line in lines if line and EDUCATION_KEYWORDS.search(line)
        ]

    return list(dict.fromkeys(education_lines))[:8]


def extract_experience_years(text: str) -> float | None:
    patterns = (
        r"(\d+(?:\.\d+)?)\s*(?:\+?\s*)years?\s+(?:of\s+)?(?:experience|work)",
        r"(?:experience|worked)\s*(?:for\s*)?(\d+(?:\.\d+)?)\s*years?",
    )
    values = []
    for pattern in patterns:
        values.extend(float(value) for value in re.findall(pattern, text.lower()))
    return max(values) if values else None