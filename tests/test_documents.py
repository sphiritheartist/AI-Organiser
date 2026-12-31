import unittest
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfWriter

from document_reader import MAX_FILE_BYTES, read_document


def text_pdf():
    stream = b"BT /F1 12 Tf 72 720 Td (Maya will send the report.) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    data = b"%PDF-1.4\n"
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(data)
    data += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
    for offset in offsets[1:]:
        data += f"{offset:010d} 00000 n \n".encode()
    return data + f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()


class DocumentTests(unittest.TestCase):
    def test_pdf_and_transcript(self):
        self.assertIn("Maya will send the report.", read_document("meeting.PDF", text_pdf()))
        self.assertEqual(read_document("transcript.txt", b"\xef\xbb\xbf  Hello, team.  "), "Hello, team.")

    def test_empty_scan_and_encrypted_pdf(self):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        blank = BytesIO()
        writer.write(blank)
        with self.assertRaisesRegex(ValueError, "OCR"):
            read_document("scan.pdf", blank.getvalue())
        writer.encrypt("example")
        encrypted = BytesIO()
        writer.write(encrypted)
        with self.assertRaisesRegex(ValueError, "Password-protected"):
            read_document("locked.pdf", encrypted.getvalue())

    def test_invalid_files(self):
        for name, content in [("bad.pdf", b"not a PDF"), ("empty.txt", b""),
                              ("bad.txt", b"\xff"), ("audio.wav", b"audio"),
                              ("large.txt", b"x" * (MAX_FILE_BYTES + 1))]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                read_document(name, content)

    @patch("ocr_reader.read_scanned_pages", return_value={0: "Scanned meeting notes"})
    def test_ocr_is_opt_in_for_image_only_pages(self, ocr):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        content = BytesIO()
        writer.write(content)
        with self.assertRaisesRegex(ValueError, "OCR"):
            read_document("scan.pdf", content.getvalue())
        ocr.assert_not_called()
        self.assertEqual(read_document("scan.pdf", content.getvalue(), use_ocr=True), "Scanned meeting notes")
        ocr.assert_called_once_with(content.getvalue(), [0])
