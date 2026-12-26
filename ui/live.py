"""The live view on the page: a halo that breathes, thinks and speaks, beside the map drawn by flow.py."""
from html import escape
from pathlib import Path

import streamlit as st

from ui.flow import flow_html

HERE = Path(__file__).parent

_live = st.components.v2.component(
    "live_view", css=(HERE / "live.css").read_text(encoding="utf-8"), js=(HERE / "live.js").read_text(encoding="utf-8"),
    html='<div class="row"><canvas aria-hidden="true"></canvas><div class="view"></div></div>')


def live_view(steps: dict):
    """Shows the view, and returns a function that redraws it while a question is being answered."""
    with st.container(key="live"):
        _live(key="live_view")
        source = st.empty()

    def draw(steps: dict, finished: bool = False) -> None:
        # Hidden text: live.js picks it up and moves the drawing to the new state.
        source.html(f'<div class="flow-source" hidden>{escape(flow_html(steps, finished))}</div>')
    draw(steps, finished=True)
    return draw
