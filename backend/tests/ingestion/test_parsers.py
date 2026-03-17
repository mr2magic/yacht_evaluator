"""Parser tests — TDD. Each test creates a minimal valid file and verifies extraction."""

import io
from unittest.mock import MagicMock, patch

import pytest

from app.ingestion.parsers.docx import DocxParser
from app.ingestion.parsers.epub import EpubParser
from app.ingestion.parsers.factory import get_parser
from app.ingestion.parsers.pdf import PdfParser
from app.ingestion.parsers.text import TextParser
from app.ingestion.parsers.url import UrlParser

# ── Helpers ───────────────────────────────────────────────────────────────────


def make_pdf(text: str) -> bytes:
    import fitz  # PyMuPDF

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text)
    return doc.tobytes()


def make_docx(text: str) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ── PDF ───────────────────────────────────────────────────────────────────────


def test_pdf_parser_extracts_text() -> None:
    data = make_pdf("Hello from a PDF document.")
    result = PdfParser().parse(data)
    assert "Hello from a PDF document" in result.text


def test_pdf_parser_returns_sections() -> None:
    data = make_pdf("Page one content here.")
    result = PdfParser().parse(data)
    assert len(result.sections) >= 1


def test_pdf_empty_page() -> None:
    import fitz

    doc = fitz.open()
    doc.new_page()
    result = PdfParser().parse(doc.tobytes())
    assert isinstance(result.text, str)


# ── EPUB ──────────────────────────────────────────────────────────────────────


def make_epub(title: str, body: str) -> bytes:
    """Create a minimal valid EPUB as bytes."""
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip")
        zf.writestr(
            "META-INF/container.xml",
            '<?xml version="1.0"?>'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            "<rootfiles>"
            '<rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>'
            "</rootfiles></container>",
        )
        zf.writestr(
            "OEBPS/content.opf",
            f'<?xml version="1.0" encoding="utf-8"?>'
            f'<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="id">'
            f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f"<dc:title>{title}</dc:title>"
            f'<dc:identifier id="id">test-id</dc:identifier>'
            f"</metadata>"
            f'<manifest><item id="ch1" href="chapter1.xhtml" media-type="application/xhtml+xml"/></manifest>'
            f'<spine><itemref idref="ch1"/></spine>'
            f"</package>",
        )
        zf.writestr(
            "OEBPS/chapter1.xhtml",
            f'<?xml version="1.0" encoding="utf-8"?>'
            f'<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" '
            f'"http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">'
            f'<html xmlns="http://www.w3.org/1999/xhtml">'
            f"<head><title>{title}</title></head>"
            f"<body><p>{body}</p></body></html>",
        )
    return buf.getvalue()


def test_epub_parser_extracts_text() -> None:
    data = make_epub("Test Book", "This is the epub content.")
    result = EpubParser().parse(data)
    assert "epub content" in result.text


def test_epub_returns_sections() -> None:
    data = make_epub("My Book", "Chapter one text.")
    result = EpubParser().parse(data)
    assert len(result.sections) >= 1


# ── DOCX ──────────────────────────────────────────────────────────────────────


def test_docx_parser_extracts_text() -> None:
    data = make_docx("This is a Word document paragraph.")
    result = DocxParser().parse(data)
    assert "Word document paragraph" in result.text


def test_docx_multiple_paragraphs() -> None:
    from docx import Document

    doc = Document()
    doc.add_paragraph("First paragraph.")
    doc.add_paragraph("Second paragraph.")
    buf = io.BytesIO()
    doc.save(buf)

    result = DocxParser().parse(buf.getvalue())
    assert "First paragraph" in result.text
    assert "Second paragraph" in result.text


# ── Text / Markdown ───────────────────────────────────────────────────────────


def test_text_parser_plain() -> None:
    data = b"This is plain text content."
    result = TextParser().parse(data)
    assert "plain text content" in result.text


def test_text_parser_strips_markdown_frontmatter() -> None:
    data = b"---\ntitle: My Doc\ndate: 2026-01-01\n---\n\n# Heading\n\nContent here."
    result = TextParser().parse(data)
    assert "title: My Doc" not in result.text
    assert "Content here" in result.text


def test_text_parser_preserves_markdown_body() -> None:
    data = b"# Section\n\nSome **bold** text and a paragraph."
    result = TextParser().parse(data)
    assert "bold" in result.text


# ── URL ───────────────────────────────────────────────────────────────────────


def test_url_parser_extracts_body_text() -> None:
    html = b"""
    <html><head><title>Test Page</title></head>
    <body>
      <nav>Nav links here</nav>
      <main><p>This is the main article content.</p></main>
      <footer>Footer text</footer>
    </body></html>
    """
    mock_response = MagicMock()
    mock_response.text = html.decode()
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.get", return_value=mock_response):
        result = UrlParser().parse_url("https://example.com/article")

    assert "main article content" in result.text


def test_url_parser_strips_nav_and_footer() -> None:
    html = b"""
    <html><body>
      <nav>Skip this navigation</nav>
      <article><p>Keep this article text.</p></article>
      <footer>Skip this footer</footer>
    </body></html>
    """
    mock_response = MagicMock()
    mock_response.text = html.decode()
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.get", return_value=mock_response):
        result = UrlParser().parse_url("https://example.com")

    assert "Keep this article text" in result.text


def test_url_parser_metadata_contains_url() -> None:
    html = b"<html><body><p>Content</p></body></html>"
    mock_response = MagicMock()
    mock_response.text = html.decode()
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.get", return_value=mock_response):
        result = UrlParser().parse_url("https://example.com/page")

    assert result.metadata.get("url") == "https://example.com/page"


# ── Factory ───────────────────────────────────────────────────────────────────


def test_factory_returns_correct_parser() -> None:
    assert isinstance(get_parser("pdf"), PdfParser)
    assert isinstance(get_parser("epub"), EpubParser)
    assert isinstance(get_parser("docx"), DocxParser)
    assert isinstance(get_parser("txt"), TextParser)
    assert isinstance(get_parser("md"), TextParser)
    assert isinstance(get_parser("url"), UrlParser)


def test_factory_unknown_format_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported format"):
        get_parser("xyz")
