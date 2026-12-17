"""Tavily web search tool. Returns normalized results or a graceful error."""

import requests

from app.config import TAVILY_API_KEY


def web_search_tool(query: str, max_results: int = 5) -> dict:
    """Search the public web using Tavily's REST API."""
    if not TAVILY_API_KEY:
        return {"success": False, "results": [], "error": "TAVILY_API_KEY is not configured."}

    try:
        response = requests.post(
            "https://api.tavily.com/search",
            json={"api_key": TAVILY_API_KEY, "query": query, "max_results": max_results, "search_depth": "basic"},
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
        results = [
            {"title": item.get("title", "Untitled"), "url": item.get("url", ""),
             "content": item.get("content", ""), "source_type": "web"}
            for item in payload.get("results", [])
        ]
        return {"success": True, "results": results, "error": None}
    except (requests.RequestException, ValueError) as exc:
        return {"success": False, "results": [], "error": f"Web search failed: {exc}"}
