"""NeuroRoute AI — Streamlit application entry point."""

import streamlit as st

from ui.pages import (
    render_analytics,
    render_benchmark,
    render_history,
    render_playground,
)

st.set_page_config(
    page_title="NeuroRoute AI",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# NeuroRoute visual theme: soft sage and deep teal
st.markdown("""
<style>
/* Main application background */
.stApp,
[data-testid="stAppViewContainer"] {
    background-color: #263F5B;
    color: #F1F5FA;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #263F3A;
}

[data-testid="stSidebar"] * {
    color: #F0F5F1;
}

/* Consistent typography: three levels */
h1 {
    color: #263F3A !important;
    font-size: 1.85rem !important;
    font-weight: 700 !important;
}

h2 {
    color: #E5EDF7 !important;
    font-size: 1.4rem !important;
    font-weight: 650 !important;
}

h3 {
    color: #DCE7F5 !important;
    font-size: 1.12rem !important;
    font-weight: 600 !important;
}

p, label, [data-testid="stCaptionContainer"] {
    color: #C1D0E0;
    font-size: 0.94rem;
}

/* Metric cards */
[data-testid="stMetric"] {
    background-color: #344F70;
    border: 1px solid #496582;
    border-radius: 12px;
    padding: 15px 16px;
}

[data-testid="stMetricLabel"] {
    color: #C1D0E0 !important;
    font-size: 0.88rem !important;
}

[data-testid="stMetricValue"] {
    color: #263F3A !important;
    font-size: 1.35rem !important;
    font-weight: 650 !important;
}

/* Expandable information sections */
[data-testid="stExpander"] {
    background-color: #263F5B !important;
    border: 1px solid #496582 !important;
    border-radius: 12px;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
    color: #FFFFFF !important;
}

[data-testid="stExpander"] [data-testid="stMarkdownContainer"],
[data-testid="stExpander"] [data-testid="stMarkdownContainer"] * {
    color: #F1F5FA !important;
}

/* Input areas */
.stTextArea textarea,
.stTextInput input {
    background-color: #FFFFFF;
    color: #F1F5FA;
    border-radius: 9px;
    border: 1px solid #CAD8CE;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    border-radius: 9px;
    font-weight: 600;
}

/* Improve contrast throughout the dark main page */
[data-testid="stMain"] {
    color: #F1F5FA !important;
}

[data-testid="stMain"] .stMarkdown,
[data-testid="stMain"] .stMarkdown p,
[data-testid="stMain"] .stMarkdown li,
[data-testid="stMain"] .stText,
[data-testid="stMain"] label,
[data-testid="stMain"] [data-testid="stCaptionContainer"],
[data-testid="stMain"] [data-testid="stHeader"] {
    color: #F1F5FA !important;
}

[data-testid="stMain"] h1,
[data-testid="stMain"] h2,
[data-testid="stMain"] h3 {
    color: #FFFFFF !important;
}

/* Metric card text */
[data-testid="stMetricLabel"] {
    color: #DCE7F5 !important;
}

[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
}

/* Input labels and placeholders */
[data-testid="stMain"] .stTextArea label {
    color: #F1F5FA !important;
}

/* Question input visibility */
[data-testid="stTextArea"] textarea {
    background-color: #344F70 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    caret-color: #FFFFFF !important;
    border: 1px solid #83BDE8 !important;
}

[data-testid="stTextArea"] textarea::placeholder {
    color: #DCE7F5 !important;
    -webkit-text-fill-color: #DCE7F5 !important;
    opacity: 1 !important;
}

[data-testid="stTextArea"] label {
    color: #FFFFFF !important;
}

/* Keep separators subtle */
hr {
    border-color: #496582;
}

/* Run NeuroRoute button text visibility */
[data-testid="stMain"] .stFormSubmitButton button {
    background-color: #496F91 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid #83BDE8 !important;
    font-weight: 700 !important;
}

[data-testid="stMain"] .stFormSubmitButton button:hover {
    background-color: #5B83A6 !important;
    color: #FFFFFF !important;
}
</style>
""", unsafe_allow_html=True)


with st.sidebar:
    st.markdown("# 🧭 NeuroRoute")
    st.caption("Hybrid AI inference orchestration")
    st.divider()
    st.markdown("**System**")
    st.caption("Local · Cloud · Adaptive routing")
    st.caption("Observability · Benchmarking")

navigation = st.navigation(
    {
        "Workspace": [
            st.Page(
                render_playground,
                title="AI Playground",
                icon=":material/smart_toy:",
                default=True,
            ),
        ],
        "Observability": [
            st.Page(render_analytics, title="Analytics", icon=":material/monitoring:"),
            st.Page(render_history, title="Request history", icon=":material/history:"),
            st.Page(render_benchmark, title="Benchmarks", icon=":material/insights:"),
        ],
    }
)
navigation.run()
