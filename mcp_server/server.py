"""MCP server: the only door between the agent and Postgres.

Each tool runs one fixed, ready-made query. No tool accepts SQL. The database login it uses
cannot read email, phone or salary, so no tool could return them even by mistake.
Every tool only reads, except create_ticket, which adds one ticket.
The app starts this server by itself: python -m mcp_server.server
"""
from typing import Literal

import psycopg
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from psycopg.rows import dict_row

from helpdesk.config import APP_DB, employee_code

server = MCPServer("helpdesk-postgres")
READ_ONLY = ToolAnnotations(read_only_hint=True)


def _query(sql: str, *values) -> list[dict]:
    # Values are sent separately from the SQL, so they can never change the query itself.
    with psycopg.connect(**APP_DB, connect_timeout=5, row_factory=dict_row) as conn:
        return conn.execute(sql, values).fetchall()


@server.tool(annotations=READ_ONLY)
def list_employees() -> list[dict]:
    """Employee ids and names, for the demo login dropdown. Not available to the agent."""
    rows = _query("SELECT id, name, department FROM employees ORDER BY id")
    return [{**row, "code": employee_code(row["id"])} for row in rows]


@server.tool(annotations=READ_ONLY)
def get_profile(employee_id: int) -> list[dict]:
    """The employee's own ID, name, department and manager."""
    rows = _query("SELECT name, department, manager FROM employees WHERE id = %s", employee_id)
    return [{"employee_id": employee_code(employee_id), **row} for row in rows]


@server.tool(annotations=READ_ONLY)
def get_leave_balance(employee_id: int) -> list[dict]:
    """The employee's leave days per leave type: yearly total, used and remaining."""
    return _query(
        "SELECT leave_type, total_days, used_days, total_days - used_days AS remaining_days "
        "FROM leave_balances WHERE employee_id = %s ORDER BY leave_type", employee_id)


@server.tool(annotations=READ_ONLY)
def get_it_assets(employee_id: int) -> list[dict]:
    """The employee's laptops and other equipment, including requests and their status."""
    return _query(
        "SELECT id AS asset_id, asset_type, model, status, assigned_on::text AS assigned_on "
        "FROM it_assets WHERE employee_id = %s ORDER BY id", employee_id)


@server.tool(annotations=READ_ONLY)
def get_tickets(employee_id: int) -> list[dict]:
    """The employee's own HR and IT support tickets and their status, newest first."""
    return _query(
        "SELECT id AS ticket_id, category, title, description, status, "
        "to_char(created_at, 'YYYY-MM-DD') AS created_on "
        "FROM tickets WHERE employee_id = %s ORDER BY created_at DESC, id DESC", employee_id)


@server.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False))
def create_ticket(employee_id: int, category: Literal["IT", "HR"], title: str, description: str) -> list[dict]:
    """Save a new support ticket for the employee and return its number."""
    title, description = title.strip()[:100], description.strip()[:1000]
    if not title or not description:
        raise ValueError("A ticket needs a title and a description.")
    return _query(
        "INSERT INTO tickets (employee_id, category, title, description) VALUES (%s, %s, %s, %s) "
        "RETURNING id AS ticket_id, category, title, status", employee_id, category, title, description)


if __name__ == "__main__":
    server.run("stdio")
