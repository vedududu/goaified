"""The website. Start it with: streamlit run app.py"""
import streamlit as st

from ui.look import STYLE

st.set_page_config(page_title="Sentient - HR/IT Helpdesk", page_icon="ui/logo.svg", layout="wide")
st.html(STYLE)
st.logo("ui/logo.svg", size="large")
st.navigation({
    "Helpdesk": [st.Page("ui/chat.py", title="Ask a question", icon=":material/forum:", default=True)],
    "About this agent": [
        st.Page("ui/how.py", title="How it works", icon=":material/account_tree:", url_path="how-it-works"),
        st.Page("ui/results.py", title="Test results", icon=":material/fact_check:", url_path="test-results"),
    ],
}).run()
