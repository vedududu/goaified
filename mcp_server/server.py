"""MCP server: the only door between the agent and Postgres.

Each tool runs one fixed, ready-made query. No tool accepts SQL. The database login it uses
cannot read email, phone or salary, so no tool could return them even by mistake.
The app starts this server by itself: python -m mcp_server.server
"""
import psycopg
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from psycopg.rows import dict_row

from helpdesk.config import APP_DB

server = MCPServer("helpdesk-postgres")
READ_ONLY = ToolAnnotations(read_only_hint=True)


def _query(sql: str, *values) -> list[dict]:
    # Values are sent separately from the SQL, so they can never change the query itself.
    with psycopg.connect(**APP_DB, connect_timeout=5, row_factory=dict_row) as conn:
        return conn.execute(sql, values).fetchall()


@server.tool(annotations=READ_ONLY)
def list_employees() -> list[dict]:
    """Employee ids and names, for the demo login dropdown. Not available to the agent."""
    return _query("SELECT id, name, department FROM employees ORDER BY id")


@server.tool(annotations=READ_ONLY)
def get_profile(employee_id: int) -> list[dict]:
    """The employee's own name, department and manager."""
    return _query("SELECT name, department, manager FROM employees WHERE id = %s", employee_id)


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


if __name__ == "__main__":
    server.run("stdio")
