"""Bounded PDF text extraction with page-level provenance.

This module does not upload, persist, publish, or OCR documents. Callers must
store the original file in private object storage and persist each returned
page's text against the immutable material version.
"""
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError


MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_PDF_PAGES = 500


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


class PdfProcessingError(ValueError):
    """Raised when a PDF cannot be safely processed."""


def extract_pdf_pages(
    file_bytes: bytes,
    *,
    max_bytes: int = MAX_PDF_BYTES,
    max_pages: int = MAX_PDF_PAGES,
) -> list[ExtractedPage]:
    """Extract text page by page while preserving 1-based source page numbers."""
    if not file_bytes:
        raise PdfProcessingError("PDF 文件不能为空")
    if len(file_bytes) > max_bytes:
        raise PdfProcessingError("PDF 文件超过允许的大小限制")
    if not file_bytes.startswith(b"%PDF-"):
        raise PdfProcessingError("文件内容不是有效的 PDF")

    try:
        reader = PdfReader(BytesIO(file_bytes), strict=True)
        if reader.is_encrypted:
            raise PdfProcessingError("暂不支持加密 PDF，请先解除文档密码")
        if len(reader.pages) == 0:
            raise PdfProcessingError("PDF 至少需要包含一页")
        if len(reader.pages) > max_pages:
            raise PdfProcessingError("PDF 页数超过允许的处理上限")

        extracted: list[ExtractedPage] = []
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            extracted.append(ExtractedPage(page_number=index, text=text.strip()))
        return extracted
    except PdfProcessingError:
        raise
    except (PdfReadError, OSError, ValueError, TypeError) as exc:
        raise PdfProcessingError("PDF 文件损坏或无法解析") from exc
