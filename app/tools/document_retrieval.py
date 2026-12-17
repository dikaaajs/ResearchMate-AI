"""Small-corpus PDF retrieval using lexical overlap ranking."""

import re
from pathlib import Path

from pypdf import PdfReader

from app.config import DOCUMENTS_DIR

_WORD_RE = re.compile(r"[a-zA-Z0-9]{2,}")


def _tokens(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


def document_retrieval_tool(query: str, limit: int = 5) -> dict:
    """Find relevant PDF pages and return document/page references."""
    if not DOCUMENTS_DIR.exists():
        return {"success": True, "results": [], "error": None}

    query_terms = _tokens(query)
    matches: list[dict] = []
    try:
        for path in DOCUMENTS_DIR.glob("*.pdf"):
            reader = PdfReader(str(path))
            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if not text:
                    continue
                overlap = len(query_terms & _tokens(text))
                if overlap:
                    matches.append({
                        "title": path.name,
                        "url": f"file://{path.resolve()}#page={page_number}",
                        "content": text[:2500],
                        "page": page_number,
                        "score": overlap,
                        "source_type": "document",
                    })
        matches.sort(key=lambda item: item["score"], reverse=True)
        return {"success": True, "results": matches[:limit], "error": None}
    except Exception as exc:  # A corrupt or unreadable PDF must not crash the graph.
        return {"success": False, "results": [], "error": f"Document retrieval failed: {exc}"}
