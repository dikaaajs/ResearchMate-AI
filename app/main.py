"""Interactive CLI demonstrating multi-turn state persistence."""

import argparse
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from app.config import CHECKPOINT_DB
from app.graph.workflow import build_graph


def main() -> None:
    parser = argparse.ArgumentParser(description="ResearchMate AI CLI")
    parser.add_argument("--thread-id", default="researchmate-demo", help="Conversation ID to resume")
    args = parser.parse_args()

    Path(CHECKPOINT_DB).parent.mkdir(parents=True, exist_ok=True)
    config = {"configurable": {"thread_id": args.thread_id}}

    print("ResearchMate AI — type /new for a new thread, /exit to quit.")
    with SqliteSaver.from_conn_string(str(CHECKPOINT_DB)) as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        thread_id = args.thread_id
        while True:
            question = input("\nYou: ").strip()
            if not question:
                continue
            if question.lower() == "/exit":
                break
            if question.lower() == "/new":
                import uuid
                thread_id = str(uuid.uuid4())
                print(f"Started new conversation: {thread_id}")
                continue

            config = {"configurable": {"thread_id": thread_id}}
            try:
                result = graph.invoke(
                    {"topic": question, "messages": [{"role": "user", "content": question}],
                     "retry_count": 0, "errors": []},
                    config=config,
                )
                print(f"\nResearchMate: {result.get('final_answer', 'No answer generated.')}")
                if result.get("errors"):
                    print("\nTool notices:")
                    for error in result["errors"]:
                        print(f"- {error}")
            except Exception as exc:
                print(f"\nThe request could not be completed: {exc}")


if __name__ == "__main__":
    main()
