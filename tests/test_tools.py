from app.tools.document_retrieval import document_retrieval_tool
from app.tools.web_search import web_search_tool


def test_web_search_handles_missing_api_key(monkeypatch):
    monkeypatch.setattr("app.tools.web_search.TAVILY_API_KEY", "")
    result = web_search_tool("LangGraph")
    assert result["success"] is False
    assert result["results"] == []
    assert "not configured" in result["error"]


def test_document_retrieval_handles_missing_directory(tmp_path, monkeypatch):
    monkeypatch.setattr("app.tools.document_retrieval.DOCUMENTS_DIR", tmp_path / "missing")
    result = document_retrieval_tool("research topic")
    assert result == {"success": True, "results": [], "error": None}
