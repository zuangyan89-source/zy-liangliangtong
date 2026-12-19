from io import BytesIO

import pytest
from pypdf import PdfWriter

from app.pdf_processing import (
    ExtractedPage,
    PdfProcessingError,
    extract_pdf_pages,
)


def make_pdf(*, page_count: int = 2, password: str | None = None) -> bytes:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=300, height=400)
    if password:
        writer.encrypt(password)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_extract_pdf_pages_preserves_one_based_page_numbers() -> None:
    pages = extract_pdf_pages(make_pdf(page_count=3))
    assert pages == [
        ExtractedPage(page_number=1, text=""),
        ExtractedPage(page_number=2, text=""),
        ExtractedPage(page_number=3, text=""),
    ]


def test_rejects_empty_or_non_pdf_content() -> None:
    with pytest.raises(PdfProcessingError, match="不能为空"):
        extract_pdf_pages(b"")
    with pytest.raises(PdfProcessingError, match="不是有效的 PDF"):
        extract_pdf_pages(b"not a pdf")


def test_rejects_file_over_configured_size_limit() -> None:
    pdf_bytes = make_pdf()
    with pytest.raises(PdfProcessingError, match="大小限制"):
        extract_pdf_pages(pdf_bytes, max_bytes=len(pdf_bytes) - 1)


def test_rejects_page_count_over_configured_limit() -> None:
    with pytest.raises(PdfProcessingError, match="页数"):
        extract_pdf_pages(make_pdf(page_count=2), max_pages=1)


def test_rejects_encrypted_pdf() -> None:
    with pytest.raises(PdfProcessingError, match="加密 PDF"):
        extract_pdf_pages(make_pdf(password="test-password"))
