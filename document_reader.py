"""Read text from uploaded PDF documents and UTF-8 transcripts."""
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 100_000


def read_document(filename: str, content: bytes, use_ocr: bool = False) -> str:
    if not content:
        raise ValueError("The uploaded file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("Files must be 20 MB or smaller.")
    extension = Path(filename).suffix.lower()
    if extension == ".pdf":
        try:
            reader = PdfReader(BytesIO(content))
            if reader.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported. Upload an unlocked copy.")
            pages = [page.extract_text() or "" for page in reader.pages]
        except (PdfReadError, OSError, KeyError, TypeError) as exc:
            raise ValueError("Could not read this PDF. Check that it is a valid document.") from exc
        if use_ocr:
            missing = [index for index, page in enumerate(pages) if not page.strip()]
            if missing:
                from ocr_reader import read_scanned_pages
                for index, scanned_text in read_scanned_pages(content, missing).items():
                    pages[index] = scanned_text
        text = "\n\n".join(pages)
        if not text.strip():
            raise ValueError("No selectable text was found. Enable OCR for scanned pages.")
    elif extension == ".txt":
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("Save the transcript as a UTF-8 text file and try again.") from exc
    else:
        raise ValueError("Choose a PDF or UTF-8 text file.")
    text = text.strip()
    if not text:
        raise ValueError("The file contains no text.")
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError("This document is too long. Split it into smaller files before extracting.")
    return text
