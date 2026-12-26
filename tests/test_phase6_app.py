"""Phases 6 and 9: do the web pages work? Uses a fake agent, so it costs nothing."""
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from helpdesk import config, graph, mcp_client, voice
from helpdesk.rag import policy_search
from ui import limits
from ui.book import pages_of
from ui.flow import flow_html, steps_html
from ui.speech import word_times

DRAFT = {"category": "IT", "title": "VPN is down", "description": "VPN is down, raise a ticket"}


@pytest.fixture(autouse=True)
def fresh_limits():
    st.cache_resource.clear()
    st.cache_data.clear()


@pytest.fixture(autouse=True)
def spoken(monkeypatch):
    """A fake voice that fails, so answers stay as plain text. Tests can swap in a working one."""
    texts = []

    def broken(text):
        texts.append(text)
        raise voice.VoiceError("no voice in this test")
    monkeypatch.setattr(voice, "text_to_speech", broken)
    return texts


@pytest.fixture
def asked(monkeypatch):
    """Records what the page sends to the agent."""
    calls = []

    def fake_agent(question, employee_id, on_step=None):
        calls.append((question, employee_id))
        steps = {"safety": {"status": "done", "notes": ["fine"], "model": "", "seconds": 0.1}}
        on_step(steps)
        return {"answer": f"Answer for {employee_id}", "sources": ["Leave policy"], "route": "policy",
                "steps": steps, "draft": DRAFT if "ticket" in question else None}
    monkeypatch.setattr(graph, "ask_agent", fake_agent)
    return calls


def page(name):
    app = AppTest.from_file(str(config.ROOT / "ui" / name), default_timeout=60).run()
    assert not app.exception
    return app


@pytest.fixture
def app(asked):
    return page("chat.py")


def texts(app):
    return [t.value for message in app.chat_message for t in message.text]


def ask(app, question):
    app.chat_input[0].set_value(question).run()
    assert not app.exception


def test_dropdown_lists_all_ten_employees(app):
    assert len(app.selectbox[0].options) == 10


def test_typed_question_gets_an_answer_with_its_source(app, asked):
    ask(app, "How do I take leave?")
    assert asked == [("How do I take leave?", 1)]
    assert texts(app) == ["How do I take leave?", "Answer for 1"]
    assert "Source: Leave policy" in [c.value for m in app.chat_message for c in m.caption]


def test_switching_employee_clears_the_chat_and_uses_the_new_id(app, asked):
    ask(app, "first")
    app.selectbox[0].set_value(2).run()
    assert texts(app) == []
    ask(app, "second")
    assert asked[-1] == ("second", 2)


def test_example_card_asks_its_question_once(app, asked):
    next(b for b in app.button if "reset my password" in b.label).click().run()
    app.run()  # a refresh must not ask again
    assert asked == [("How do I reset my password?", 1)]


def test_ticket_is_saved_once_and_only_after_create(app, monkeypatch):
    saved = []
    monkeypatch.setattr(graph, "save_ticket", lambda draft, who: saved.append((draft, who)) or
                        {"answer": "Saved as #99", "sources": []})
    ask(app, "raise a ticket")
    assert saved == []
    app.button(key="yes1").click().run()
    app.run()
    assert saved == [(DRAFT, 1)]
    assert "Saved as #99" in texts(app)


def test_cancelled_ticket_is_not_saved(app, monkeypatch):
    monkeypatch.setattr(graph, "save_ticket", lambda *a: pytest.fail("the ticket was saved"))
    ask(app, "raise a ticket")
    app.button(key="no1").click().run()
    assert "No problem, nothing was saved." in texts(app)


def test_visitor_limit(app, asked, monkeypatch):
    monkeypatch.setattr(limits, "VISITOR_LIMIT", 2)
    for question in ("one", "two", "three"):
        ask(app, question)
    assert [q for q, _ in asked] == ["one", "two"]
    assert "the limit for one visit" in app.warning[0].value


def test_new_chat_does_not_reset_the_limit(app, asked, monkeypatch):
    monkeypatch.setattr(limits, "VISITOR_LIMIT", 1)
    ask(app, "one")
    next(b for b in app.button if b.label == "New chat").click().run()
    ask(app, "two")
    assert [q for q, _ in asked] == ["one"]


def test_daily_limit_counts_all_visitors_together(asked, monkeypatch):
    monkeypatch.setattr(limits, "DAILY_LIMIT", 1)
    ask(page("chat.py"), "from visitor one")
    second = page("chat.py")
    ask(second, "from visitor two")
    assert len(asked) == 1 and "come back tomorrow" in second.warning[0].value


def test_clear_message_when_the_database_is_down(monkeypatch):
    def down(*_, **__):
        raise mcp_client.ToolError("down")
    monkeypatch.setattr(mcp_client, "call_tool", down)
    assert "can't reach the database" in page("chat.py").error[0].value


@pytest.mark.parametrize("name", ["how.py", "results.py"])
def test_other_pages_open(name):
    page(name)


# --- reading aloud ---

def test_answers_are_read_aloud_unless_switched_off(app, spoken):
    ask(app, "one")
    assert spoken == ["Answer for 1"]
    app.toggle[0].set_value(False).run()
    ask(app, "two")
    assert spoken == ["Answer for 1"]


def test_page_works_when_the_voice_works(app, monkeypatch):
    monkeypatch.setattr(voice, "text_to_speech", lambda text: (b"sound", "audio/mp3", [("Answer", 0.1)]))
    ask(app, "one")
    ask(app, "two")
    assert len(app.chat_message) == 4


def test_each_shown_word_gets_the_time_it_is_spoken():
    words, times = word_times("Ticket #12 costs INR 4,500 [1]. Done",
                              [("Ticket", 0.1), ("number", 0.5), ("12", 0.8), ("costs", 1.2), ("4,500 rupees", 1.6), ("Done", 3.0)])
    assert [w.strip() for w in words] == ["Ticket", "#12", "costs", "INR", "4,500", "[1].", "Done"]
    assert times == [0.1, 0.8, 1.2, 1.2, 1.6, 1.6, 3.0]


def test_words_without_times_are_left_to_the_browser():
    assert word_times("Hello there", [])[1] is None


# --- the handbook ---

def test_every_policy_source_opens_its_own_page():
    chunks = policy_search().chunks
    sources = [f"[1] {c.title} > {c.section} ({c.source})" for c in chunks]
    assert list(pages_of(sources).values()) == list(range(len(chunks)))
    assert pages_of(["Your leave balance", "Ticket #3 in the helpdesk database"]) == {}


# --- the live map ---

def test_map_escapes_the_visitors_words():
    step = {"status": "done", "notes": ["<img src=x onerror=alert(1)>"], "model": "", "seconds": 0.1}
    assert "<img" not in flow_html({"route": step}, finished=True) + steps_html({"route": step})


def test_map_shows_a_blocked_question_stopping_early():
    stopped = {"status": "stopped", "notes": ["Matches a known attack phrase"], "model": "", "seconds": 0.0}
    html = flow_html({"safety": stopped}, finished=True)
    assert 'class="dot stopped"' in html and html.count('class="dot off"') == 8


def test_agent_reports_steps_in_order(monkeypatch):
    monkeypatch.setattr(graph, "check_injection", lambda q: (False, "fine"))
    monkeypatch.setattr(graph, "ask_json", lambda *a: {"route": "policy", "english": "How do I reset my password?"})
    monkeypatch.setattr("helpdesk.rag.ask_json", lambda *a: {"found": True, "answer": "Use the portal [1]"})
    seen = []
    result = graph.ask_agent("How do I reset my password?", 1, on_step=lambda s: seen.append(dict(s)))
    assert list(result["steps"]) == ["safety", "route", "meaning", "words", "merge", "rerank", "write", "privacy"]
    assert all(s["status"] == "done" for s in result["steps"].values())
    assert any(s.get("rerank", {}).get("status") == "running" for s in seen), "the screen never saw it running"
