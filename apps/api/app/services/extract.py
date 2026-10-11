from html.parser import HTMLParser
from io import BytesIO


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in {"script", "style"}:
            self._skip = True
        if tag in {"p", "h1", "h2", "h3", "h4", "br", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"}:
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def _html_text(content: bytes) -> str:
    parser = _HTMLText()
    parser.feed(content.decode("utf-8", errors="replace"))
    text = "".join(parser.parts)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def _pdf_text(content: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(content))
    pages = [
        f"[page {index}]\n{(page.extract_text() or '').strip()}"
        for index, page in enumerate(reader.pages, start=1)
    ]
    return "\n\n".join(pages)


def media_type(mime_type: str | None) -> str:
    return (mime_type or "").split(";", 1)[0].strip().lower()


def extract_text(content: bytes, mime_type: str | None, filename: str) -> tuple[str, str | None]:
    """Return (text, error). error is None on success."""
    name = filename.lower()
    mime = media_type(mime_type)
    try:
        if mime == "application/pdf" or name.endswith(".pdf"):
            return _pdf_text(content), None
        if mime in {"text/html", "application/xhtml+xml"} or name.endswith((".html", ".htm")):
            return _html_text(content), None
        if mime in {"text/plain", ""} or name.endswith(".txt"):
            return content.decode("utf-8", errors="replace"), None
        return content.decode("utf-8", errors="replace"), None
    except Exception as exc:  # noqa: BLE001 — extraction must not crash ingest
        return "", f"{type(exc).__name__}: {exc}"


def _chunk_body(paragraph: str) -> tuple[int | None, str]:
    if not (paragraph.startswith("[page ") and "]" in paragraph):
        return None, paragraph
    header, _, rest = paragraph.partition("\n")
    try:
        page = int(header[6 : header.index("]")])
    except ValueError:
        page = None
    return page, rest.strip() or paragraph


def chunk_text(text: str) -> list[dict]:
    paragraphs = [part.strip() for part in text.split("\n") if part.strip()]
    chunks = []
    for position, paragraph in enumerate(paragraphs):
        page, body = _chunk_body(paragraph)
        chunks.append(
            {
                "page": page,
                "paragraph": position + 1,
                "position": position,
                "text": body,
            }
        )
    return chunks
