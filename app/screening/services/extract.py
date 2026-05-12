import io

from docx import Document
from pypdf import PdfReader

_DOCX_MAGIC = b"PK\x03\x04"


def sniff_kind(header: bytes) -> str | None:
    if header.startswith(b"%PDF"):
        return "pdf"
    if header.startswith(_DOCX_MAGIC):
        return "docx"
    return None


def extract_text_from_pdf(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
    except Exception as e:
        raise ValueError("Invalid or corrupted PDF.") from e
    parts: list[str] = []
    for page in reader.pages:
        t = page.extract_text()
        if t:
            parts.append(t)
    return "\n\n".join(parts).strip()


def extract_text_from_docx(data: bytes) -> str:
    doc = Document(io.BytesIO(data))
    return "\n\n".join(p.text for p in doc.paragraphs if p.text).strip()


def extract_resume_text(data: bytes, *, filename: str) -> tuple[str, str]:
    """
    Returns (kind, text). Raises ValueError on unsupported or empty extraction.
    """
    lower = filename.lower()
    header = data[:8]
    magic = sniff_kind(header)

    wants_pdf = lower.endswith(".pdf")
    wants_docx = lower.endswith(".docx")
    if not wants_pdf and not wants_docx:
        raise ValueError("Unsupported file type. Use .pdf or .docx.")

    if wants_pdf:
        if magic not in (None, "pdf"):
            raise ValueError("File content does not match PDF.")
        text = extract_text_from_pdf(data)
        if not text:
            raise ValueError("Could not extract text from PDF (empty or unreadable).")
        return "pdf", text

    if wants_docx:
        if magic not in (None, "docx"):
            raise ValueError("File content does not match DOCX.")
        text = extract_text_from_docx(data)
        if not text:
            raise ValueError("Could not extract text from DOCX (empty or unreadable).")
        return "docx", text
