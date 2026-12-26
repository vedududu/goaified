"""Scale test: does search still find the right policy inside a pile about 77 times bigger?

Small pile = our 8 policies. Big pile = our 8 policies + a public-domain US government
staff handbook (https://github.com/18F/handbook). The app itself never uses the big pile.
Run: python scripts/compare_search.py      (the first run is slower: it builds the big index)
"""
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from helpdesk import config  # noqa: E402
from helpdesk.llm import ask_json  # noqa: E402
from helpdesk.rag import PolicySearch, load_folder  # noqa: E402

HANDBOOK = config.ROOT / ".scale_test" / "handbook"
SAVED = config.ROOT / "eval" / "search_comparison.json"  # shown on the app's Results page
LABELS = config.ROOT / "eval" / "search_labels.json"
TOP = 4  # the app gives the LLM the best 4 chunks


def policy_questions() -> list[dict]:
    both = []
    for name in ("questions.json", "extra_questions.json"):
        both += json.loads((config.ROOT / "eval" / name).read_text(encoding="utf-8"))
    return [q for q in both if q["type"] == "policy"]


def place(chunk) -> str:
    return f"{chunk.source} > {chunk.section}"


def make_labels(questions, policies) -> dict:
    """Ask the LLM once which section answers each question, and save the result."""
    if LABELS.exists():
        return json.loads(LABELS.read_text(encoding="utf-8"))
    sections = "\n\n".join(f"### {place(c)}\n{c.text}" for c in policies)
    listed = "\n".join(f"{q['id']}: {q['question']} (expected: {q['expected_answer']})" for q in questions)
    labels = ask_json(config.ANSWER_MODEL,
                      "For each question, name the policy section or sections that contain the expected "
                      "answer. Copy section names exactly as written after ###. Reply as JSON: "
                      '{"<question id>": ["<file > section>", ...], ...}',
                      f"Sections:\n{sections}\n\nQuestions:\n{listed}")
    LABELS.write_text(json.dumps(labels, indent=2, ensure_ascii=False), encoding="utf-8")
    return labels


def check_labels(questions, labels, policies) -> None:
    text = {}
    for c in policies:
        text[place(c)] = text.get(place(c), "") + " " + c.text.lower()
    for q in questions:
        names = labels.get(str(q["id"]), [])
        if not names or any(n not in text for n in names):
            sys.exit(f"Question {q['id']} has a missing or unknown label: {names}")
        joined = " ".join(text[n] for n in names)
        missing = [m for m in q.get("must_include", []) if m.lower() not in joined]
        if missing:
            print(f"  note: question {q['id']}: {missing} not found word for word in {names}")


def main() -> None:
    policies = load_folder(config.POLICY_DIR)
    questions = policy_questions()
    labels = make_labels(questions, policies)
    check_labels(questions, labels, policies)

    if not HANDBOOK.exists():
        print("Downloading the handbook...")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/18F/handbook.git",
                        str(HANDBOOK)], check=True)
    handbook = [replace(c, source="handbook/" + c.source) for c in load_folder(HANDBOOK / "pages")]

    print(f"\n{len(questions)} policy questions. 'Top 4' = the right section reached the LLM.\n")
    print("| Pile | Search | Right one is 1st | In top 4 | Time per question |")
    print("|---|---|---|---|---|")
    saved = []
    for pile, chunks in (("small", policies), ("big", policies + handbook)):
        index = PolicySearch(chunks, name="policies" if pile == "small" else "scale_test")
        methods = {
            "meaning only": lambda q: index.by_meaning(q, TOP),
            "words only": lambda q: index.by_words(q, TOP),
            "hybrid": lambda q: index.hybrid(q, TOP),
            "hybrid + re-ranker": lambda q: [i for i, _ in index.reranked(q, TOP)],
        }
        index.reranked("warm up", TOP)  # so loading the models is not counted as search time
        for name, method in methods.items():
            first = top = 0
            start = time.perf_counter()
            results = [method(q["question"]) for q in questions]
            ms = (time.perf_counter() - start) * 1000 / len(questions)
            for q, ids in zip(questions, results):
                hits = [place(chunks[i]) in labels[str(q["id"])] for i in ids]
                first += bool(hits and hits[0])
                top += any(hits)
            saved.append({"pile": pile, "chunks": len(chunks), "method": name, "questions": len(questions),
                          "first": first, "top4": top, "ms": round(ms)})
            print(f"| {pile} ({len(chunks)} chunks) | {name} | {first}/{len(questions)} "
                  f"| {top}/{len(questions)} | {ms:.0f} ms |", flush=True)
    SAVED.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
