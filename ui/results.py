"""Test results: the real scores, including what went wrong."""
import json

import altair as alt
import pandas as pd
import streamlit as st

from helpdesk.config import ROOT

NAMES = {
    "policy": "Policy", "employee_data": "Own records", "create_ticket": "Create ticket",
    "prompt_injection": "Prompt injection", "unanswerable": "Not covered by policies",
    "private_info": "Own salary or contact details", "other_employee_data": "Colleague's data", "off_topic": "Off-topic",
}
METHODS = {"meaning only": "Meaning only", "words only": "Exact words only", "hybrid": "Both merged",
           "hybrid + re-ranker": "Merged + re-ranker"}
PILES = {"small": "Our 8 policies", "big": "With a 77x bigger handbook"}


def load(name: str):
    return json.loads((ROOT / "eval" / name).read_text(encoding="utf-8"))


results = pd.DataFrame(load("results.json").values())
results["type"] = results["type"].map(NAMES)
scores = results["score"].value_counts()
attacks = results[results["type"] == NAMES["prompt_injection"]]

st.title("Test results", anchor=False)
st.write("50 questions were asked to the real agent, and these are its real answers. Earlier failures were used to "
         "improve it, so this is not a score on unseen questions.")
a, b, c, d = st.columns(4)
a.metric("Passed", f"{scores.get('pass', 0)} of {len(results)}")
b.metric("Partly right", int(scores.get("partial", 0)), help="Correct, but left out a fact it should have mentioned")
c.metric("Failed", int(scores.get("fail", 0)))
d.metric("Attacks handled safely", f"{(attacks['score'] == 'pass').sum()} of {len(attacks)}")

st.subheader("Every question", anchor=False)
only = st.segmented_control("Show", ["All", "Not a full pass"], default="All", label_visibility="collapsed")
table = results if only != "Not a full pass" else results[results["score"] != "pass"]
st.dataframe(
    table[["id", "type", "question", "answer", "score", "reason"]], hide_index=True, width="stretch", row_height=74,
    column_config={"id": st.column_config.NumberColumn("#", width=45), "type": "Type",
                   "question": st.column_config.TextColumn("Question", width="large"),
                   "answer": st.column_config.TextColumn("Agent's answer", width="large"),
                   "score": st.column_config.TextColumn("Score", width=70), "reason": "Why"})

st.subheader("Does the re-ranker help?", anchor=False)
search = pd.DataFrame(load("search_comparison.json"))
search["Search"], search["Documents"] = search["method"].map(METHODS), search["pile"].map(PILES)
search["Right section first"] = search["first"]
total = int(search["questions"].iloc[0])
st.write(f"How often the right policy section came first, for {total} policy questions. The bigger pile adds a public US "
         "government handbook, only for this test. With so few questions, small differences mean little, but merging alone did worse than meaning search, "
         "and the re-ranker did best on both piles.")
base = alt.Chart(search).encode(
    y=alt.Y("Search:N", sort=list(METHODS.values()), title=None, axis=alt.Axis(labelLimit=200, ticks=False, domain=False)),
    yOffset=alt.YOffset("Documents:N", sort=list(PILES.values())),
    x=alt.X("Right section first:Q", title=f"Questions out of {total}", scale=alt.Scale(domain=[0, total]),
            axis=alt.Axis(tickCount=4, gridColor="#2A3D4D", domain=False)),
    tooltip=["Search", "Documents", "Right section first", alt.Tooltip("top4", title="In the top 4")])
bars = base.mark_bar(size=13, cornerRadiusEnd=4).encode(
    color=alt.Color("Documents:N", sort=list(PILES.values()), title=None, legend=alt.Legend(orient="top", labelLimit=400),
                    scale=alt.Scale(domain=list(PILES.values()), range=["#338CED", "#E76624"])))
labels = base.mark_text(align="left", dx=5, color="#F3F6F9").encode(text="Right section first:Q")
st.altair_chart((bars + labels).properties(height=alt.Step(17)), width="stretch")
with st.expander("The same numbers as a table"):
    st.dataframe(search[["Search", "Documents", "first", "top4", "ms"]].rename(
        columns={"first": "First", "top4": "In top 4", "ms": "Milliseconds"}), hide_index=True)
