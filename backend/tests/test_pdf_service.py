import fitz
import pytest

from app.services.pdf_service import PDFExtractionError, clean_text, extract_text_from_pdf_bytes


def make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_extract_text_from_valid_pdf():
    pdf_bytes = make_pdf_bytes("Hello Samanta AI accessibility test")
    result = extract_text_from_pdf_bytes(pdf_bytes)
    assert "Samanta" in result.text
    assert result.page_count == 1


def test_extract_text_from_empty_bytes_raises():
    with pytest.raises(PDFExtractionError):
        extract_text_from_pdf_bytes(b"")


def test_extract_text_from_invalid_pdf_raises():
    with pytest.raises(PDFExtractionError):
        extract_text_from_pdf_bytes(b"this is not a real pdf file")


def test_extract_text_from_blank_pdf_raises_no_text_error():
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    with pytest.raises(PDFExtractionError):
        extract_text_from_pdf_bytes(data)


def test_clean_text_normalizes_whitespace():
    raw = "  Hello    world  \n\n\n  Second line  "
    cleaned = clean_text(raw)
    assert "Hello world" in cleaned
    assert "Second line" in cleaned
    assert "   " not in cleaned
