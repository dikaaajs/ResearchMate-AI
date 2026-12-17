"""Typed state shared by all LangGraph nodes."""

from typing import TypedDict


class ResearchState(TypedDict, total=False):
    topic: str
    messages: list[dict[str, str]]
    research_plan: list[str]
    search_results: list[dict]
    document_results: list[dict]
    analysis: str
    evidence_sufficient: bool
    retry_count: int
    final_answer: str
    sources: list[dict[str, str]]
    errors: list[str]
