from app.screening.services.email_extract import extract_emails_from_text, pick_primary_email


def test_extract_emails_dedupes_and_orders() -> None:
    text = "Contact: first@company.com and First@company.com, alt@other.org"
    out = extract_emails_from_text(text)
    assert out == ["first@company.com", "alt@other.org"]


def test_pick_primary_prefers_header_region() -> None:
    text = "x" * 100 + "\nfooter@old.com\n" + "y" * 7000 + "\nmain@candidate.com"
    emails = extract_emails_from_text(text)
    assert "footer@old.com" in emails and "main@candidate.com" in emails
    primary = pick_primary_email(emails, text)
    assert primary == "footer@old.com"


def test_pick_primary_contact_line() -> None:
    text = "Intro\nEmail: hire@startup.io\nBody " + "x" * 8000 + " other@x.com"
    emails = extract_emails_from_text(text)
    primary = pick_primary_email(emails, text)
    assert primary == "hire@startup.io"
