"""Connects the agent to the MCP server.

The server is started once, in the background, and stays open so each question is fast.
"""
import asyncio
import os
import sys
import threading
from functools import lru_cache

from mcp import Client, StdioServerParameters

from helpdesk.config import ROOT


# The server is a separate program. It gets the database settings it needs and no API keys.
SERVER_SETTINGS = ("DB_HOST", "DB_PORT", "POSTGRES_DB", "APP_DB_PASSWORD", "DB_SSLMODE")


class ToolError(Exception):
    """The database or the MCP server could not answer."""


class McpConnection:
    def __init__(self):
        # Starting a program from a background thread on Windows needs this kind of loop.
        self.loop = asyncio.ProactorEventLoop() if sys.platform == "win32" else asyncio.new_event_loop()
        self.ready = threading.Event()
        self.client: Client | None = None
        self.error: Exception | None = None
        threading.Thread(target=self._run, daemon=True).start()
        if not self.ready.wait(60) or self.client is None:
            raise ToolError(f"The MCP server did not start: {self.error}")

    def _run(self) -> None:
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._keep_open())
        except Exception as error:
            self.error = error
        finally:
            self.client = None
            self.ready.set()

    async def _keep_open(self) -> None:
        settings = {name: os.environ[name] for name in SERVER_SETTINGS if name in os.environ}
        params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"],
                                       cwd=str(ROOT), env=settings)
        async with Client(params) as client:
            self.client = client
            self.ready.set()
            await asyncio.Event().wait()  # stay connected until the app closes

    def run(self, coroutine_maker):
        if self.client is None:
            raise ToolError("The MCP server is not running.")
        try:
            return asyncio.run_coroutine_threadsafe(coroutine_maker(self.client), self.loop).result(30)
        except Exception as error:
            raise ToolError(str(error)) from error


@lru_cache
def _connection() -> McpConnection:
    return McpConnection()


def list_tools() -> list:
    return _connection().run(lambda client: client.list_tools()).tools


def call_tool(name: str, **arguments) -> list[dict]:
    result = _connection().run(lambda client: client.call_tool(name, arguments))
    if result.is_error:
        raise ToolError(f"{name} failed")
    return result.structured_content["result"]
