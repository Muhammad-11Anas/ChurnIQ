"""
ChurnIQ — Settings page
========================
Theme, dataset reset, model retraining options, and app info.
"""

from __future__ import annotations

import streamlit as st

from assets.styles import divider, insight, page_header
from config import APP_DESCRIPTION, APP_NAME, APP_TAGLINE, APP_VERSION
from utils.state import reset_pipeline_state


def render() -> None:
    page_header("Settings", "Customize ChurnIQ to match how you work.")

    # ── Appearance ───────────────────────────────────────────────────────
    st.markdown("#### Appearance")
    st.caption(
        "Switch between light and dark. Your charts, tables, and cards all "
        "adapt automatically."
    )
    current = st.session_state.get("theme_mode", "light")
    choice = st.radio(
        "Theme",
        options=["light", "dark"],
        format_func=lambda x: "Light" if x == "light" else "Dark",
        index=0 if current == "light" else 1,
        horizontal=True,
    )
    if choice != current:
        st.session_state.theme_mode = choice
        st.rerun()

    divider()

    # ── Data management ──────────────────────────────────────────────────
    st.markdown("#### Data and model management")
    st.caption(
        "Your data and trained model live in this browser session. Resetting "
        "clears them so you can start fresh with a new dataset."
    )

    c1, c2 = st.columns(2)
    with c1:
        if st.button("Reset trained models", width="stretch"):
            reset_pipeline_state()
            st.success("Models and predictions cleared.")
            st.rerun()
    with c2:
        if st.button("Clear everything", width="stretch"):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.success("All session data cleared. Reloading...")
            st.rerun()

    divider()

    # ── About ────────────────────────────────────────────────────────────
    st.markdown("#### About ChurnIQ")
    st.markdown(
        f"""
        <div class="card">
            <div class="card-title">{APP_NAME} v{APP_VERSION} — {APP_TAGLINE}</div>
            <p class="card-sub">{APP_DESCRIPTION}</p>
            <p class="card-sub" style="margin-top:0.6rem">
              Built with Streamlit, scikit-learn, XGBoost, SHAP, and Plotly.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
