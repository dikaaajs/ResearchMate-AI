# ResearchMate AI

A research assistant agent built with **Python** and **LangGraph**. It plans a research task, gathers evidence from web search and local PDF documents, evaluates whether the evidence is sufficient, and produces an answer with source references. Conversation state is persisted with a SQLite checkpointer.

## Features

- Four graph nodes: planner, researcher, analyst, and responder.
- Two research tools: Tavily web search and local PDF retrieval.
- Conditional routing: retry research when evidence is insufficient (bounded by a retry limit).
- Multi-turn conversation memory using LangGraph checkpointing and a conversation `thread_id`.
- Source-aware answers and graceful handling of unavailable tools.
- CLI demo and automated tests.

## Architecture

```mermaid
flowchart TD
    A[User question] --> B[Planner]
    B --> C[Researcher]
    C --> D[Web Search Tool]
    C --> E[PDF Retrieval Tool]
    D --> F[Analyst]
    E --> F
    F --> G{Evidence sufficient?}
    G -->|No, retries left| C
    G -->|Yes or retry limit reached| H[Responder]
    H --> I[Answer with sources]
    I -. checkpointed state .-> J[(SQLite)]
```

Each graph invocation uses a stable `thread_id`. Reusing that ID resumes the previous conversation; using a new ID starts a separate conversation.

## Requirements

- Python 3.11+
- A Google Gemini API key
- A Tavily API key for live web search (optional; the agent continues if it is unavailable)

## Setup

1. Clone the repository and enter it:

   ```bash
   git clone https://github.com/dikaaajs/ResearchMate-AI.git
   cd ResearchMate-AI
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment variables:

   ```bash
   cp .env.example .env
   ```

   Add your `GOOGLE_API_KEY` and, if available, `TAVILY_API_KEY`.

5. Add research PDFs to the `documents/` directory. A small sample PDF can be added for the demo.

6. Run the CLI:

   ```bash
   python -m app.main --thread-id demo-session
   ```

   Ask a first question, then ask a follow-up. Keep the same thread ID to demonstrate memory. Type `/new` to start a fresh conversation or `/exit` to quit.

## Environment variables

| Variable | Description |
| --- | --- |
| `GOOGLE_API_KEY` | Required Gemini API key |
| `GOOGLE_MODEL` | Gemini model name; defaults to `gemini-2.0-flash` |
| `TAVILY_API_KEY` | Optional Tavily search key |
| `DOCUMENTS_DIR` | Local PDF directory; defaults to `documents` |
| `CHECKPOINT_DB` | SQLite checkpoint database; defaults to `data/checkpoints.sqlite` |
| `MAX_RESEARCH_RETRIES` | Maximum additional research attempts; defaults to `1` |

## Tests

Run:

```bash
pytest -q
```

Tool and routing tests use mocked external services and do not require API keys.

## Design decisions and trade-offs

- **LangGraph over a linear chain:** explicit nodes and conditional edges make the workflow observable and allow bounded research loops.
- **SQLite checkpointer:** lightweight and easy to run locally. For concurrent production deployments, use a managed database-backed checkpointer and connection lifecycle management.
- **Tavily + local PDFs:** demonstrates both external discovery and private document retrieval without requiring a vector database for this small pre-task. PDF retrieval currently uses lightweight lexical ranking; semantic retrieval could improve relevance.
- **Bounded retries:** prevents an agent from looping indefinitely. If evidence remains weak, the response should disclose the limitation rather than invent support.
- **LLM-assisted planning and synthesis:** flexible for open-ended research, but outputs still need validation and source-grounding.

## Known limitations

- PDF retrieval is keyword-based and intended for small local collections.
- Web search requires a Tavily API key; without it, the agent reports the unavailable tool and can still use local documents.
- Source quality is not automatically peer-reviewed. Users should open and verify cited material.
- The CLI is the initial interface; an API and web UI can be added after the core graph is validated.

## Next improvements

1. Add chunked semantic retrieval with embeddings and a vector store.
2. Add source deduplication, publication-date extraction, and credibility signals.
3. Add streaming progress events and a FastAPI endpoint.
4. Add richer evaluation datasets for answer relevance and citation coverage.
5. Add deployment configuration and observability.


## Conversation persistence

The graph state uses an append reducer for `messages`, so each new user message is added to the existing thread history. The SQLite checkpointer stores graph snapshots. Reuse the same `thread_id` in the CLI to continue a conversation; use a different ID to isolate a new conversation.
