import io
from html.parser import HTMLParser

import ebooklib
from ebooklib import epub

from app.ingestion.parsers.base import ParseResult


class _HtmlStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    def get_text(self) -> str:
        return " ".join(self._parts)


def _strip_html(html: str) -> str:
    stripper = _HtmlStripper()
    stripper.feed(html)
    return stripper.get_text()


class EpubParser:
    def parse(self, data: bytes) -> ParseResult:
        book = epub.read_epub(io.BytesIO(data))
        sections: list[dict[str, str]] = []
        full_text_parts: list[str] = []

        for item in book.get_items_of_type(ebooklib.ITEM_DOCUMENT):
            content = item.get_content().decode("utf-8", errors="replace")
            text = _strip_html(content).strip()
            if text:
                title = item.get_name()
                sections.append({"title": title, "text": text})
                full_text_parts.append(text)

        return ParseResult(
            text="\n\n".join(full_text_parts),
            sections=sections,
            metadata={"item_count": len(sections)},
        )
