"""Node functions for the research graph."""

from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import GOOGLE_API_KEY, GOOGLE_MODEL
from app.graph.state import ResearchState
from app.tools.document_retrieval import document_retrieval_tool
from app.tools.web_search import web_search_tool


def _model() -> ChatGoogleGenerativeAI:
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured. Add it to your .env file.")
    return ChatGoogleGenerativeAI(model=GOOGLE_MODEL, google_api_key=GOOGLE_API_KEY, temperature=0.2)


def planner_node(state: ResearchState) -> dict:
    """Turn the latest request and prior conversation into a focused research plan."""
    topic = state.get("topic", "")
    history = state.get("messages", [])
    prompt = (
        "You are a research planner. Use the conversation context to understand the user's latest request. "
        "Create 3-5 focused search queries or subquestions. Return only a numbered list.\n\n"
        f"Conversation: {history[-6:]}\nLatest research topic: {topic}"
    )
    response = _model().invoke(prompt)
    content = str(response.content)
    plan = [line.strip(" -*0123456789.\t") for line in content.splitlines() if line.strip()]
    return {"research_plan": plan[:5] or [topic]}


def researcher_node(state: ResearchState) -> dict:
    """Call both tools, count the attempt, and record tool failures without crashing."""
    queries = state.get("research_plan") or [state.get("topic", "")]
    attempt = state.get("retry_count", 0)
    web_results: list[dict] = []
    document_results: list[dict] = []
    errors = list(state.get("errors", []))

    # A retry broadens the web query rather than blindly repeating the exact same search.
    web_query = queries[0] if attempt == 0 else f"additional evidence and alternative perspectives: {queries[0]}"
    web = web_search_tool(web_query)
    web_results.extend(web.get("results", []))
    if web.get("error"):
        errors.append(web["error"])

    docs = document_retrieval_tool(" ".join(queries))
    document_results.extend(docs.get("results", []))
    if docs.get("error"):
        errors.append(docs["error"])

    return {
        "search_results": web_results,
        "document_results": document_results,
        "errors": errors,
        "retry_count": attempt + 1,
    }


def analyst_node(state: ResearchState) -> dict:
    """Assess whether collected evidence is relevant and sufficient."""
    evidence = state.get("search_results", []) + state.get("document_results", [])
    if not evidence:
        return {"evidence_sufficient": False, "analysis": "No external or local evidence was available."}

    prompt = (
        "Assess whether these sources provide enough relevant evidence to answer the research topic. "
        "Be conservative. Reply with the first word YES or NO, then explain briefly.\n\n"
        f"Topic: {state.get('topic', '')}\nEvidence: {evidence[:8]}"
    )
    assessment = str(_model().invoke(prompt).content)
    return {
        "evidence_sufficient": assessment.strip().upper().startswith("YES"),
        "analysis": assessment,
    }


def responder_node(state: ResearchState) -> dict:
    """Synthesize an answer grounded in the collected source snippets."""
    evidence = state.get("search_results", []) + state.get("document_results", [])
    sources = [
        {"title": item.get("title", "Untitled"), "url": item.get("url", ""),
         "source_type": item.get("source_type", "unknown")}
        for item in evidence
    ]
    if not evidence:
        answer = (
            "I couldn't retrieve supporting sources for this request. "
            "Please configure Tavily or add relevant PDFs to the documents folder, then try again."
        )
    else:
        prompt = (
            "Answer the user's research question using ONLY the evidence below. "
            "Do not invent facts or citations. Cite sources inline as [1], [2], etc. "
            "If evidence is incomplete or conflicting, state that clearly.\n\n"
            f"Question: {state.get('topic', '')}\nAnalysis: {state.get('analysis', '')}\n"
            f"Evidence: {evidence[:10]}\n\nSources:\n" +
            "\n".join(f"[{i}] {s['title']} — {s['url']}" for i, s in enumerate(sources, 1))
        )
        answer = str(_model().invoke(prompt).content)
        answer += "\n\nSources:\n" + "\n".join(
            f"[{i}] {source['title']} — {source['url']}" for i, source in enumerate(sources, 1)
        )
    return {"final_answer": answer, "sources": sources}
