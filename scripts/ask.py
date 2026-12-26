"""Chat with the agent in the terminal, logged in as one employee.

python scripts/ask.py                                  pick an employee, then chat
python scripts/ask.py --employee 2 "How many leaves do I have left?"
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")
from helpdesk.graph import ask_agent, save_ticket  # noqa: E402
from helpdesk.mcp_client import call_tool  # noqa: E402


def show(question: str, employee_id: int) -> None:
    result = ask_agent(question, employee_id)
    print(f"\n{result['answer']}")
    for source in result["sources"]:
        print(f"  Source: {source}")
    print(f"  (path taken: {result['route']})")
    if result["draft"] and input("  Create this ticket? (y/n) ").strip().lower() == "y":
        print(f"\n{save_ticket(result['draft'], employee_id)['answer']}")


parser = argparse.ArgumentParser()
parser.add_argument("question", nargs="*")
parser.add_argument("--employee", type=int)
args = parser.parse_args()

employees = {e["id"]: e for e in call_tool("list_employees")}
while args.employee not in employees:
    for e in employees.values():
        print(f"  {e['id']}: {e['code']} {e['name']} ({e['department']})")
    typed = input("Log in as which number? ").strip()
    args.employee = int(typed) if typed.isdigit() else None

if args.question:
    show(" ".join(args.question), args.employee)
else:
    print(f"\nLogged in as {employees[args.employee]['name']} ({employees[args.employee]['code']}). Press Enter on an empty line to stop.")
    while question := input("\nYou: ").strip():
        show(question, args.employee)
