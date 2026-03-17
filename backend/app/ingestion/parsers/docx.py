import io

from docx import Document

from app.ingestion.parsers.base import ParseResult


class DocxParser:
    def parse(self, data: bytes) -> ParseResult:
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        text = "\n\n".join(paragraphs)
        sections = [{"title": "Document", "text": text}] if text else []
        return ParseResult(text=text, sections=sections)
