import io

import pytest
from docx import Document

from app.screening.services.extract import extract_resume_text


def _minimal_docx_bytes() -> bytes:
    buf = io.BytesIO()
    d = Document()
    d.add_paragraph("Senior Python engineer with FastAPI experience.")
    d.save(buf)
    return buf.getvalue()


def test_extract_docx_ok() -> None:
    data = _minimal_docx_bytes()
    kind, text = extract_resume_text(data, filename="cv.docx")
    assert kind == "docx"
    assert "Python" in text


def test_extract_wrong_extension() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        extract_resume_text(b"hello", filename="x.txt")
