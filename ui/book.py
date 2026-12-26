"""The policy handbook as a 3D book. Clicking a source opens it at the exact section the answer used."""
import re
from pathlib import Path

import streamlit as st

from helpdesk.rag import policy_search

HERE = Path(__file__).parent

_book = st.components.v2.component(
    "policy_book", css=(HERE / "book.css").read_text(encoding="utf-8"), js=(HERE / "book.js").read_text(encoding="utf-8"),
    html="""<div class="corner docked" popover="manual" role="region" aria-label="Employee handbook">
<div class="controls"><span aria-live="polite"></span><button type="button">Back</button><button type="button">Next</button>
<button type="button">Close</button></div><div class="scene" title="Open the handbook"><div class="book">
<div class="ground"></div><div class="edge left"></div><div class="edge right"></div></div></div></div>""")

_links = st.components.v2.component(
    "source_links",
    html='<div class="row"></div>',
    css="""
.row { display:flex; flex-wrap:wrap; gap:8px; }
button { display:inline-flex; gap:.5rem; align-items:center; padding:.42rem .8rem; border:1px solid rgba(255,180,80,.4); border-radius:12px;
         background:rgba(255,180,80,.09); color:#FFD9A0; font:inherit; font-size:.84rem; text-align:left; cursor:pointer; transition:background .15s, transform .15s; }
button:hover, button:focus-visible { background:rgba(255,180,80,.2); transform:translateY(-1px); outline:none; border-color:#FFB450; }
svg { flex:none; width:16px; height:16px; fill:none; stroke:currentColor; stroke-width:1.8; }
""",
    js="""
export default function ({ data, parentElement }) {
  parentElement.querySelector(".row").replaceChildren(...data.links.map(({ name, page }) => {
    const button = document.createElement("button");
    button.type = "button";
    button.title = "Open the handbook at this section";
    button.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 6c-2-1.6-5-2-9-2v14c4 0 7 .4 9 2 2-1.6 5-2 9-2V4c-4 0-7 .4-9 2zm0 0v14"/></svg>';
    button.append(name);
    button.onclick = () => window.dispatchEvent(new CustomEvent("open-policy", { detail: page }));
    return button;
  }));
}
""")


def pages_of(sources: list[str]) -> dict[str, int]:
    """{"[2] Leave > Sick leave (leave.md)": 7}: where in the book each policy source is."""
    places = {}
    for i, chunk in enumerate(policy_search().chunks):
        places.setdefault(f"{chunk.title} > {chunk.section} ({chunk.source})", i)
    return {s: places[s.split("] ", 1)[-1]] for s in sources if s.split("] ", 1)[-1] in places}


def book() -> None:
    chunks = policy_search().chunks
    _book(key="book", data={"company": chunks[0].title.split("|")[0].strip(), "sections": [
        {"title": c.title.split("|")[-1].strip(), "section": c.section, "text": re.sub(r"^- ", "• ", c.text.replace("**", ""), flags=re.M)} for c in chunks]})


def source_links(sources: list[str], key: str) -> None:
    """Policy sources become buttons that open the book. Other sources stay as text."""
    pages = pages_of(sources)
    chunks = policy_search().chunks
    if pages:
        _links(key=key, data={"links": [
            {"name": f"{s.split(' ')[0]} {chunks[page].label.replace(' > ', ': ')}", "page": page} for s, page in pages.items()]})
    others = [s for s in sources if s not in pages]
    if others:
        st.caption("Source: " + " · ".join(others).replace("$", "\\$"))
