"""Read image-only PDF pages using optional local OCR dependencies."""
from functools import lru_cache
from io import BytesIO


@lru_cache(maxsize=1)
def get_ocr():
    try:
        from rapidocr import RapidOCR
        import pypdfium2  # noqa: F401
    except ImportError as exc:
        raise ValueError("Install scanned-PDF support with pip install -r requirements-ocr.txt.") from exc
    try:
        return RapidOCR()
    except ImportError as exc:
        raise ValueError("Install scanned-PDF support with pip install -r requirements-ocr.txt.") from exc


def read_scanned_pages(content: bytes, page_numbers: list[int]) -> dict[int, str]:
    if len(page_numbers) > 20:
        raise ValueError("Split scans into files with at most 20 image-only pages.")
    engine = get_ocr()
    import pypdfium2 as pdfium

    try:
        result = {}
        with pdfium.PdfDocument(BytesIO(content)) as document:
            for index in page_numbers:
                page = document[index]
                try:
                    bitmap = page.render(scale=2.5)
                    try:
                        image = bitmap.to_pil().convert("RGB")
                        output = engine(image)
                        result[index] = "\n".join(output.txts or [])
                    finally:
                        bitmap.close()
                finally:
                    page.close()
        return result
    except Exception as exc:
        raise ValueError("OCR could not read the scanned pages. Check the PDF and try again.") from exc
