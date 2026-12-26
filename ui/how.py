"""How it works: a short tour for someone seeing the project for the first time."""
import streamlit as st

from ui.flow import steps_html
from ui.live import live_view


def cards(items: list[tuple[str, str]]) -> None:
    st.html('<div class="cards">' + "".join(f'<div class="info"><b>{t}</b><span>{x}</span></div>' for t, x in items) + "</div>")


NOTES = {  # what each step does for a policy question
    "safety": ["No known attack phrase. Prompt Guard risk score is low"], "route": ["Search the company policies"],
    "meaning": ["Finds the same idea in different words"], "words": ["Finds exact terms such as VPN"],
    "merge": ["Sections high on both lists win"], "rerank": ["A second model reads each section next to the question"],
    "write": ["Uses only these sections, and names them"], "privacy": ["Emails, phones, Aadhaar, PAN and salaries"],
}

EXAMPLE = {i: {"status": "done", "notes": n, "model": "", "seconds": 0.0} for i, n in NOTES.items()}

st.title("How it works", anchor=False)
st.write("Every question, typed or spoken, takes the same journey. An AI model picks the path, but plain code decides "
         "what it is allowed to see and do.")
live_view(EXAMPLE)
text, picture = st.columns([1.2, 1], gap="large")
with text:
    st.subheader("What it can do", anchor=False)
    cards([
        ("Answer policy questions", "Searches 8 company documents and names its sources. If they don't cover it, it says so."),
        ("Look up your records", "Leave, equipment and tickets from Postgres, through an MCP server with fixed queries."),
        ("Raise a ticket", "Drafts it first. Nothing is saved until you click Create."),
        ("Talk", "Ask by voice and hear the answer. Speech gets the same safety checks as typing."),
    ])
    st.subheader("Why your data is safe", anchor=False)
    cards([
        ("The AI never picks whose data to open", "The employee comes from the login. No wording can switch it."),
        ("The database says no, too", "The agent's login can't read salaries, phones or emails, and can't edit or delete."),
        ("Tricks are checked twice", "Known attack phrases first, then Llama Prompt Guard, before anything else runs."),
        ("Every answer is filtered", "Personal data is hidden on the way out, as a last safety net."),
    ])
with picture:
    st.subheader("Inside a policy question", anchor=False)
    st.html(f'<div class="panel">{steps_html(EXAMPLE)}</div>')
st.subheader("Built with", anchor=False)
st.write("LangGraph · Groq (gpt-oss-120b and 20b) · ChromaDB and BM25 · cross-encoder re-ranker · MCP · Postgres · "
         "Llama Prompt Guard 2 · Whisper · Streamlit · Docker")
st.link_button("Source code on GitHub", "https://github.com/vedududu/goaified", icon=":material/code:")
