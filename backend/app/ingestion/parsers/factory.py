from typing import Any

from app.ingestion.parsers.docx import DocxParser
from app.ingestion.parsers.epub import EpubParser
from app.ingestion.parsers.pdf import PdfParser
from app.ingestion.parsers.text import TextParser
from app.ingestion.parsers.url import UrlParser

ByteParser = PdfParser | EpubParser | DocxParser | TextParser

_REGISTRY: dict[str, Any] = {
    "pdf": PdfParser,
    "epub": EpubParser,
    "docx": DocxParser,
    "txt": TextParser,
    "md": TextParser,
    "markdown": TextParser,
    "html": TextParser,
    "url": UrlParser,
}


def get_parser(fmt: str) -> ByteParser | UrlParser:
    cls = _REGISTRY.get(fmt.lower())
    if cls is None:
        raise ValueError(f"Unsupported format: {fmt!r}")
    return cls()  # type: ignore[no-any-return]
