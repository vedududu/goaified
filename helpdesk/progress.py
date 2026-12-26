"""Live progress: every part of the agent reports when it starts and finishes, so the screen can show it.

    with track("rerank") as step:
        ...do the work...
        step["notes"].append("kept the best 4")

Outside the agent (tests, scripts) track() does nothing visible.
"""
import time
from contextlib import contextmanager

from langgraph.config import get_stream_writer

from helpdesk.llm import models_used


def _send(step: dict) -> None:
    try:
        get_stream_writer()({**step, "notes": list(step["notes"])})
    except RuntimeError:
        pass  # not running inside the agent


@contextmanager
def track(step_id: str):
    """step["status"] is running, then done. Set it to "stopped" when a safety check ends the journey here."""
    step = {"id": step_id, "status": "running", "notes": [], "model": "", "seconds": 0.0}
    models: list[str] = []
    token, start = models_used.set(models), time.perf_counter()
    _send(step)
    try:
        yield step
        if step["status"] == "running":
            step["status"] = "done"
    except Exception:
        step["status"] = "failed"
        raise
    finally:
        models_used.reset(token)
        step["model"] = models[-1].split("/")[-1] if models else step["model"]
        step["seconds"] = round(time.perf_counter() - start, 2)
        _send(step)
