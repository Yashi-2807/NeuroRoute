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
