# ResearchMate AI — Technical Write-up

## 1. Project overview

ResearchMate AI is a multi-step research assistant implemented with Python and LangGraph. Given a research question, it creates a focused plan, gathers evidence from two independent sources (web search and a local PDF collection), evaluates the evidence, and writes a source-grounded response. The graph is designed to make each stage explicit and observable rather than hiding the entire process inside one large prompt.

## 2. Architecture

```mermaid
flowchart TD
    U[User message] --> P[Planner node]
    P --> R[Researcher node]
    R --> W[Tool: Tavily web search]
    R --> D[Tool: local PDF retrieval]
    W --> A[Analyst node]
    D --> A
    A --> C{Evidence sufficient?}
    C -->|No and retry available| R
    C -->|Yes or retry limit reached| S[Responder node]
    S --> O[Answer with numbered sources]
    O -. persisted by thread_id .-> DB[(SQLite checkpointer)]
```

The graph has four nodes:

- **Planner:** uses the latest question and recent conversation history to create focused research queries.
- **Researcher:** calls both tools and stores normalized results and tool errors.
- **Analyst:** assesses whether the retrieved evidence is relevant and sufficient.
- **Responder:** synthesizes an answer from retrieved evidence and attaches source references.

The conditional edge after the analyst either sends the workflow back to the researcher or moves it to the responder. The retry count is incremented by each researcher run, which bounds the loop and prevents infinite execution.

## 3. State and persistence

The shared `ResearchState` contains the current topic, conversation messages, plan, web results, document results, analysis, retry count, final answer, sources, and errors.

The `messages` field uses an append reducer so a new user turn does not overwrite earlier messages. A LangGraph SQLite checkpointer stores graph snapshots. Each conversation is identified by a `thread_id`: reusing an ID resumes that conversation, while a new ID creates an isolated thread.

SQLite was selected because it is easy to configure for a local pre-task demo and does not require an external database service. A production deployment with multiple workers should use a database-backed checkpointer with an appropriate shared connection strategy.

## 4. Tools

1. **Tavily Web Search:** searches public web pages and returns a title, URL, and content excerpt. If the API key is absent or the request fails, the tool returns a structured error instead of crashing the graph.
2. **Local PDF Retrieval:** extracts page text with PyPDF, ranks pages by keyword overlap, and returns the filename, page number, excerpt, and local reference.

The PDF retriever uses lexical ranking rather than embeddings. This keeps the prototype lightweight and easy to run, but it can miss semantically related passages that do not share keywords.

## 5. Design decisions and trade-offs

- **Explicit graph nodes:** improves readability, testability, and observability compared with one monolithic agent function.
- **Bounded conditional retry:** gives the agent a chance to broaden its search while guaranteeing termination.
- **Gemini through LangChain integration:** keeps model invocation separate from graph orchestration and makes model configuration environment-driven.
- **Source-grounded response prompt:** asks the responder to use only retrieved evidence and disclose gaps. This reduces, but does not eliminate, hallucination risk.
- **Two complementary retrieval tools:** web search provides current external material, while local PDF retrieval demonstrates access to user-provided knowledge.

## 6. Challenge and solution

A key implementation challenge is preserving conversation context across separate graph invocations. Simply storing a list of messages in a typed state is not enough: without a reducer, a new input can replace the old list. The solution is to annotate the messages field with an append reducer and compile the graph with a SQLite checkpointer. The CLI passes a stable `thread_id` on each invocation, allowing LangGraph to restore the prior state and append the new turn.

A second correctness concern is preventing a conditional research loop from running forever. The researcher node increments the attempt counter, and the conditional edge checks it against the configured retry limit before routing back.

## 7. What I would improve with more time

- Replace keyword PDF matching with chunking, embeddings, and a vector database.
- Deduplicate sources and extract publication dates, authors, and source-quality signals.
- Add tests for graph execution with mocked LLM and retrieval tools, plus evaluation cases for citation coverage.
- Add a FastAPI service and a Next.js interface with visible node/tool progress.
- Add streaming, structured logs, rate limiting, and deployment configuration.
- Improve citation verification so every inline citation maps to a specific retrieved passage.
