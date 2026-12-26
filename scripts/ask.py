"""Ask a policy question in the terminal: python scripts/ask.py "How do I reset my password?" """
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from helpdesk.rag import answer_policy_question  # noqa: E402


def show(question: str) -> None:
    result = answer_policy_question(question)
    print(f"\n{result['answer']}")
    for source in result["sources"]:
        print(f"  Source {source}")


if len(sys.argv) > 1:
    show(" ".join(sys.argv[1:]))
else:
    print("Ask a policy question. Press Enter on an empty line to stop.")
    while question := input("\nYou: ").strip():
        show(question)
