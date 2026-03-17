import re

from app.ingestion.parsers.base import ParseResult

_FRONTMATTER_RE = re.compile(r"^---\s*\n.*?\n---\s*\n", re.DOTALL)


class TextParser:
    def parse(self, data: bytes) -> ParseResult:
        text = data.decode("utf-8", errors="replace")
        # Strip YAML frontmatter if present
        text = _FRONTMATTER_RE.sub("", text).strip()
        sections = [{"title": "Document", "text": text}] if text else []
        return ParseResult(text=text, sections=sections)
