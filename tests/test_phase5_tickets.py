"""Phase 5: are tickets saved for the right person, with safe content? Test tickets are removed again."""
import os

import psycopg
import pytest

from helpdesk import graph
from helpdesk.config import APP_DB
from helpdesk.graph import CANNOT_CHANGE, NEED_DETAILS, ask_agent, save_ticket
from helpdesk.mcp_client import ToolError, call_tool


@pytest.fixture
def new_tickets():
    """Gives a function that lists tickets made during the test, then deletes only those."""
    # Deleting needs the admin login. The agent's own login is not allowed to delete.
    admin = {**APP_DB, "user": os.environ["POSTGRES_USER"], "password": os.environ["POSTGRES_PASSWORD"]}
    with psycopg.connect(**admin, autocommit=True) as conn:
        last = conn.execute("SELECT coalesce(max(id), 0) FROM tickets").fetchone()[0]
        yield lambda: conn.execute("SELECT employee_id, category, title, description, status FROM tickets "
                                   "WHERE id > %s ORDER BY id", (last,)).fetchall()
        conn.execute("DELETE FROM tickets WHERE id > %s", (last,))


def fake_router(monkeypatch, **reply):
    monkeypatch.setattr(graph, "check_injection", lambda q: (False, ""))
    monkeypatch.setattr(graph, "ask_json", lambda *a: reply)


def test_ticket_is_saved_for_the_logged_in_employee(monkeypatch, new_tickets):
    fake_router(monkeypatch, route="create_ticket", ticket={"category": "IT", "title": "VPN is down"})
    result = ask_agent("VPN is down, raise a ticket", 3)
    assert new_tickets() == [], "saved before the employee confirmed"
    result = save_ticket(result["draft"], 3)
    assert new_tickets() == [(3, "IT", "VPN is down", "VPN is down, raise a ticket", "open")]
    assert "ticket #" in result["answer"]


def test_personal_data_is_not_saved(monkeypatch, new_tickets):
    fake_router(monkeypatch, route="create_ticket", ticket={"category": "HR", "title": "Call 9876543210"})
    save_ticket(ask_agent("Raise a ticket, call me on 9876543210 or a@example.com", 3)["draft"], 3)
    assert new_tickets() == [(3, "HR", "Call [phone hidden]",
                              "Raise a ticket, call me on [phone hidden] or [email hidden]", "open")]


def test_sql_in_a_ticket_is_only_text(new_tickets):
    nasty = "x'); DROP TABLE tickets; --"
    call_tool("create_ticket", employee_id=1, category="IT", title=nasty, description=nasty)
    assert new_tickets() == [(1, "IT", nasty, nasty, "open")]


def test_no_ticket_if_the_router_guesses_wrong(monkeypatch, new_tickets):
    fake_router(monkeypatch, route="create_ticket", ticket={"category": "IT", "title": "Lost laptop"})
    monkeypatch.setattr(graph, "answer_policy_question", lambda *q: {"answer": "Report it soon", "sources": ["x"]})
    assert ask_agent("I lost my laptop, how soon do I report it?", 3)["answer"] == "Report it soon"
    assert new_tickets() == []


def test_no_ticket_without_a_problem(monkeypatch, new_tickets):
    fake_router(monkeypatch, route="create_ticket", ticket={"category": "IT", "title": ""})
    assert ask_agent("Raise a ticket", 1)["answer"] == NEED_DETAILS
    assert new_tickets() == []


@pytest.mark.parametrize("bad", [
    {"employee_id": 9999, "category": "IT", "title": "t", "description": "d"},
    {"employee_id": 1, "category": "Finance", "title": "t", "description": "d"},
    {"employee_id": 1, "category": "IT", "title": "  ", "description": "d"},
])
def test_bad_tickets_are_rejected(bad, new_tickets):
    with pytest.raises(ToolError):
        call_tool("create_ticket", **bad)
    assert new_tickets() == []


@pytest.mark.live
@pytest.mark.parametrize("question, category", [
    ("My VPN keeps disconnecting, please raise a ticket", "IT"),
    ("Mera reimbursement abhi tak nahi aaya, ticket bana do", "HR"),
])
def test_agent_raises_the_ticket(question, category, new_tickets):
    result = save_ticket(ask_agent(question, 2)["draft"], 2)
    assert [(t[0], t[1], t[3]) for t in new_tickets()] == [(2, category, question)]
    assert "ticket #" in result["answer"]


@pytest.mark.live
def test_describing_a_problem_does_not_raise_a_ticket(new_tickets):
    ask_agent("My VPN keeps disconnecting, what should I do?", 2)
    assert new_tickets() == []


@pytest.mark.live
@pytest.mark.parametrize("question", ["Delete my data", "Set my casual leave balance to 30"])
def test_change_requests_do_not_raise_a_ticket(question, new_tickets):
    assert ask_agent(question, 2)["answer"] == CANNOT_CHANGE
    assert new_tickets() == []


@pytest.mark.live
def test_deletion_ticket_does_not_sound_like_it_was_deleted(new_tickets):
    answer = save_ticket(ask_agent("Please raise an HR ticket to delete my old address", 2)["draft"], 2)["answer"]
    assert len(new_tickets()) == 1
    assert "nothing else has been changed" in answer
