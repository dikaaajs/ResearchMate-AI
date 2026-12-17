"""Typed state shared by all LangGraph nodes."""

import operator
from typing import Annotated, TypedDict


class ResearchState(TypedDict, total=False):
    topic: str
    # The reducer appends each new user message instead of replacing prior turns.
    messages: Annotated[list[dict[str, str]], operator.add]
    research_plan: list[str]
    search_results: list[dict]
    document_results: list[dict]
    analysis: str
    evidence_sufficient: bool
    # Counts completed researcher runs, including the initial run.
    retry_count: int
    final_answer: str
    sources: list[dict[str, str]]
    errors: list[str]
