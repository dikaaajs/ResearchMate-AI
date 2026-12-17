"""Node functions for the research graph."""

from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import GOOGLE_API_KEY, GOOGLE_MODEL, MAX_RESEARCH_RETRIES
from app.graph.state import ResearchState
from app.tools.document_retrieval import document_retrieval_tool
from app.tools.web_search import web_search_tool


def _model() -> ChatGoogleGenerativeAI:
    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured. Add it to your .env file.")
    return ChatGoogleGenerativeAI(model=GOOGLE_MODEL, google_api_key=GOOGLE_API_KEY, temperature=0.2)


def planner_node(state: ResearchState) -> dict:
    """Turn the user's topic into a concise, actionable research plan."""
    topic = state.get("topic", "")
    history = state.get("messages", [])
    prompt = (
        "You are a research planner. Use the conversation context to understand the user's latest request. "
        "Create 3-5 focused search queries or subquestions. Return only a numbered list.\n\n"
        f"Conversation: {history[-6:]}\nLatest research topic: {topic}"
    )
    response = _model().invoke(prompt)
    plan = [line.strip(" -*0123456789.\t") for line in response.content.splitlines() if line.strip()]
    return {"research_plan": plan[:5] or [topic]}


def researcher_node(state: ResearchState) -> dict:
    """Call both tools and collect evidence; tool failures are recorded, not raised."""
    queries = state.get("research_plan") or [state.get("topic", "")]
    web_results: list[dict] = []
    document_results: list[dict] = []
    errors = list(state.get("errors", []))

    # Use the first focused query for web search and all plan terms for local retrieval.
    web = web_search_tool(queries[0])
    web_results.extend(web.get("results", []))
    if web.get("error"):
        errors.append(web["error"])

    docs = document_retrieval_tool(" ".join(queries))
    document_results.extend(docs.get("results", []))
    if docs.get("error"):
        errors.append(docs["error"])

    return {"search_results": web_results, "document_results": document_results, "errors": errors}


def analyst_node(state: ResearchState) -> dict:
    """Assess evidence quality and decide whether another research pass is needed."""
    web = state.get("search_results", [])
    docs = state.get("document_results", [])
    evidence = web + docs
    retry_count = state.get("retry_count", 0)

    if not evidence and retry_count < MAX_RESEARCH_RETRIES:
        return {"evidence_sufficient": False, "retry_count": retry_count + 1,
                "analysis": "No evidence was retrieved. A revised research attempt is needed."}

    if not evidence:
        return {"evidence_sufficient": False, "analysis": "No external or local evidence was available."}

    prompt = (
        "Assess whether these sources provide enough relevant evidence to answer the research topic. "
        "Be conservative. Reply with the first word YES or NO, then explain briefly.\n\n"
        f"Topic: {state.get('topic', '')}\nEvidence: {evidence[:8]}"
    )
    assessment = str(_model().invoke(prompt).content)
    sufficient = assessment.strip().upper().startswith("YES")
    if not sufficient and retry_count < MAX_RESEARCH_RETRIES:
        return {"evidence_sufficient": False, "retry_count": retry_count + 1, "analysis": assessment}
    return {"evidence_sufficient": sufficient, "analysis": assessment}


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
