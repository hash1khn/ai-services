from __future__ import annotations

import re

# Practical email pattern; validated lightly to reduce garbage from PDF artifacts.
_EMAIL_RE = re.compile(
    r"\b([a-zA-Z0-9][a-zA-Z0-9._%+-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,})\b"
)

# Lines that often wrap contact blocks in resumes.
_CONTACT_HINTS = re.compile(
    r"(contact|e-?mail|email|phone|linkedin|github|address)",
    re.IGNORECASE,
)

_MAX_HEADER_CHARS = 6000


def _is_plausible_email(addr: str) -> bool:
    if len(addr) > 254:
        return False
    local, _, domain = addr.partition("@")
    if not local or not domain or "." not in domain:
        return False
    if addr.startswith(".") or addr.endswith("."):
        return False
    return True


def extract_emails_from_text(text: str) -> list[str]:
    """
    Return unique emails (lowercase) in order of first appearance in the document.
    """
    if not text or not text.strip():
        return []
    seen: set[str] = set()
    ordered: list[str] = []
    for m in _EMAIL_RE.finditer(text):
        raw = m.group(1).strip().lower().rstrip(".,);:]\"'")
        if not _is_plausible_email(raw):
            continue
        if raw not in seen:
            seen.add(raw)
            ordered.append(raw)
    return ordered


def pick_primary_email(emails: list[str], text: str) -> str | None:
    """
    Prefer an email that appears in the first ~header/contact region of the resume.
    """
    if not emails:
        return None
    head = text[:_MAX_HEADER_CHARS] if text else ""
    lower_head = head.lower()
    for e in emails:
        if e in lower_head:
            return e
    # Prefer a line that looks like a contact block.
    for line in head.splitlines():
        if _CONTACT_HINTS.search(line):
            lower_line = line.lower()
            for e in emails:
                if e in lower_line:
                    return e
    return emails[0]
