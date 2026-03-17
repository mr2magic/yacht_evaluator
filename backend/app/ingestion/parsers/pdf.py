import fitz  # PyMuPDF

from app.ingestion.parsers.base import ParseResult


class PdfParser:
    def parse(self, data: bytes) -> ParseResult:
        doc = fitz.open(stream=data, filetype="pdf")
        sections: list[dict[str, str]] = []
        full_text_parts: list[str] = []

        for page_num, page in enumerate(doc, start=1):
            text = page.get_text()
            if text.strip():
                sections.append({"title": f"Page {page_num}", "text": text})
                full_text_parts.append(text)

        return ParseResult(
            text="\n\n".join(full_text_parts),
            sections=sections,
            metadata={"page_count": len(doc)},
        )
