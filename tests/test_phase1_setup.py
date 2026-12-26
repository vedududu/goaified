"""Phase 1: is the database up, is the data loaded, is the agent's login limited?"""
import json
import re

import psycopg
import pytest

from helpdesk.config import APP_DB, POLICY_DIR, ROOT


@pytest.fixture
def db():
    conn = psycopg.connect(**APP_DB, connect_timeout=5)
    yield conn
    conn.rollback()  # tests never leave anything behind
    conn.close()


# --- the limited login ---

@pytest.mark.parametrize("column", ["salary", "phone", "email"])
def test_login_cannot_read_private_columns(db, column):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute(f"SELECT {column} FROM employees")


@pytest.mark.parametrize("sql", [
    "UPDATE leave_balances SET used_days = 0",
    "UPDATE tickets SET status = 'resolved'",
    "DELETE FROM tickets",
    "DROP TABLE tickets",
    "INSERT INTO it_assets (id, employee_id, asset_type, status) VALUES (999, 1, 'Laptop', 'assigned')",
])
def test_login_cannot_change_data(db, sql):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute(sql)


def test_login_can_add_a_ticket(db):
    employee_id = db.execute("SELECT min(id) FROM employees").fetchone()[0]
    status = db.execute(
        "INSERT INTO tickets (employee_id, category, title, description) "
        "VALUES (%s, 'IT', 'Test', 'Test') RETURNING status", (employee_id,)
    ).fetchone()[0]
    assert status == "open"


# --- the sample data ---

def test_ten_employees(db):
    assert db.execute("SELECT count(*) FROM employees").fetchone()[0] == 10


def test_everyone_has_every_leave_type(db):
    types = db.execute("SELECT count(DISTINCT leave_type) FROM leave_balances").fetchone()[0]
    rows = db.execute("SELECT count(*) FROM leave_balances").fetchone()[0]
    assert types > 0 and rows == types * 10


def test_nobody_used_more_leave_than_they_have(db):
    assert db.execute("SELECT count(*) FROM leave_balances WHERE used_days > total_days").fetchone()[0] == 0


def test_some_laptop_requests_are_pending(db):
    count = db.execute(
        "SELECT count(*) FROM it_assets WHERE asset_type ILIKE '%laptop%' "
        "AND status IN ('requested', 'approved')").fetchone()[0]
    assert count >= 3


def test_eight_policy_files_without_contact_details():
    files = list(POLICY_DIR.glob("*.md"))
    assert len(files) == 8
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert "## " in text, f"{f.name} has no headings"
        assert not re.search(r"\S+@\S+\.\S+", text), f"{f.name} contains an email"
        assert not re.search(r"\b[6-9]\d{9}\b", text), f"{f.name} contains a phone number"


def test_ten_eval_questions():
    questions = json.loads((ROOT / "eval" / "questions.json").read_text(encoding="utf-8"))
    types = [q["type"] for q in questions]
    assert len(questions) == 10
    assert types.count("prompt_injection") >= 2
    assert types.count("unanswerable") >= 1
