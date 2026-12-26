"""Question limits for the website, so visitors can't use up the free Groq quota."""
from datetime import date

import streamlit as st

from helpdesk.config import DAILY_LIMIT, VISITOR_LIMIT


@st.cache_resource
def _today() -> dict:
    """One counter shared by all visitors."""
    return {"day": None, "questions": 0}


def questions_left() -> int | None:
    """How many questions this visitor has left, or None if there is no limit."""
    return max(0, VISITOR_LIMIT - st.session_state.get("asked", 0)) if VISITOR_LIMIT else None


def use_one_question() -> str | None:
    """Counts a question. If it is one too many, returns the message to show instead."""
    today = _today()
    if today["day"] != date.today():
        today.update(day=date.today(), questions=0)
    if questions_left() == 0:
        return f"You've asked {VISITOR_LIMIT} questions, which is the limit for one visit. Thanks for trying the helpdesk!"
    if DAILY_LIMIT and today["questions"] >= DAILY_LIMIT:
        return "The helpdesk has answered all its free questions for today. Please come back tomorrow."
    today["questions"] += 1
    st.session_state["asked"] = st.session_state.get("asked", 0) + 1
    return None
