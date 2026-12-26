"""Phase 6: does the chat screen work? Uses a fake agent, so it costs nothing."""
import pytest
from streamlit.testing.v1 import AppTest

from helpdesk import graph, mcp_client
from helpdesk.config import ROOT


@pytest.fixture
def asked(monkeypatch):
    """Records what the screen sends to the agent."""
    calls = []

    def fake_agent(question, employee_id):
        calls.append((question, employee_id))
        return {"answer": f"Answer for {employee_id} costs $5 or $6", "sources": ["Leave policy"], "route": "policy"}
    monkeypatch.setattr(graph, "ask_agent", fake_agent)
    return calls


@pytest.fixture
def app(asked):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    return app


def texts(app):
    return [m.value for message in app.chat_message for m in message.markdown]


def test_dropdown_lists_all_ten_employees(app):
    assert len(app.selectbox[0].options) == 10


def test_typed_question_gets_an_answer_with_its_source(app, asked):
    app.chat_input[0].set_value("How do I take leave?").run()
    assert asked == [("How do I take leave?", 1)]
    assert texts(app) == ["How do I take leave?", "Answer for 1 costs \\$5 or \\$6"]
    assert "Source: Leave policy" in [c.value for c in app.caption] + \
        [c.value for m in app.chat_message for c in m.caption]


def test_switching_employee_clears_the_chat_and_uses_the_new_id(app, asked):
    app.chat_input[0].set_value("first").run()
    app.selectbox[0].set_value(2).run()
    assert texts(app) == []
    app.chat_input[0].set_value("second").run()
    assert asked[-1] == ("second", 2)


def test_example_button_asks_its_question_once(app, asked):
    app.button(key="How do I reset my password?").click().run()
    app.run()  # a refresh must not ask again
    assert asked == [("How do I reset my password?", 1)]


def test_new_chat_button_clears_the_chat(app):
    app.chat_input[0].set_value("hello").run()
    next(b for b in app.button if b.label == "New chat").click().run()
    assert texts(app) == []


def test_clear_message_when_the_database_is_down(monkeypatch):
    import streamlit as st
    st.cache_data.clear()

    def down(*_, **__):
        raise mcp_client.ToolError("down")
    monkeypatch.setattr(mcp_client, "call_tool", down)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert "can't reach the database" in app.error[0].value
    assert not app.exception
    st.cache_data.clear()
