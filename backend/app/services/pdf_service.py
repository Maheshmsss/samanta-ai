"""
PDF / text extraction service.

Uses PyMuPDF (imported as `fitz`) to extract text from PDF files.
Deliberately simple and defensive: never crashes on bad input, always
returns a clear error the API layer can turn into a friendly message.
"""
from dataclasses import dataclass

import fitz  # PyMuPDF


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be read or contains no extractable text."""


@dataclass
class ExtractionResult:
    text: str
    page_count: int


def extract_text_from_pdf_bytes(file_bytes: bytes) -> ExtractionResult:
    """
    Extract plain text from PDF file bytes.

    Raises PDFExtractionError with a friendly message for:
      - corrupted/invalid PDFs
      - PDFs with no extractable text (e.g. scanned image-only PDFs)
    """
    if not file_bytes:
        raise PDFExtractionError("The uploaded file is empty.")

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises various errors for bad files
        raise PDFExtractionError(
            "We couldn't read this PDF. It may be corrupted or not a valid PDF file."
        ) from exc

    try:
        page_count = doc.page_count
        text_parts = []
        for page in doc:
            text_parts.append(page.get_text("text"))
        full_text = "\n".join(text_parts).strip()
    finally:
        doc.close()

    if not full_text:
        raise PDFExtractionError(
            "We couldn't find readable text in this PDF. It may be a scanned "
            "image with no text layer. Please upload a text-based PDF or paste the text instead."
        )

    return ExtractionResult(text=full_text, page_count=page_count)


def clean_text(raw_text: str) -> str:
    """
    Light, safe text cleaning that normalizes whitespace WITHOUT destroying
    paragraph/line structure. Document structure (line breaks, blank lines)
    is kept because it is used later for heading/structure heuristics.
    """
    lines = [" ".join(line.split()) for line in raw_text.splitlines()]
    # Remove fully empty lines but keep single blank lines as paragraph markers
    cleaned_lines = []
    previous_blank = False
    for line in lines:
        if line == "":
            if not previous_blank:
                cleaned_lines.append("")
            previous_blank = True
        else:
            cleaned_lines.append(line)
            previous_blank = False
    cleaned = "\n".join(cleaned_lines).strip()
    return cleaned if cleaned else raw_text.strip()
