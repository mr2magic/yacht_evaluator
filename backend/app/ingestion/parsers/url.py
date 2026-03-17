import certifi
import httpx
from bs4 import BeautifulSoup

from app.ingestion.parsers.base import ParseResult

_STRIP_TAGS = {"nav", "footer", "header", "script", "style", "aside", "form"}


class UrlParser:
    def parse_url(self, url: str, timeout: int = 30) -> ParseResult:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }
        response = httpx.get(
            url, timeout=timeout, follow_redirects=True, verify=certifi.where(), headers=headers
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove boilerplate tags
        for tag in soup.find_all(_STRIP_TAGS):
            tag.decompose()

        # Prefer <main> or <article> if available
        body = soup.find("main") or soup.find("article") or soup.find("body") or soup
        text = body.get_text(separator="\n", strip=True)

        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else url

        return ParseResult(
            text=text,
            sections=[{"title": title, "text": text}],
            metadata={"url": url, "title": title},
        )
