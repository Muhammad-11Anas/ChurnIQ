"""
ChurnIQ — Settings page
========================
Theme, dataset reset, model retraining options, and app info.
"""

from __future__ import annotations

import streamlit as st

from assets.styles import divider, insight, page_header
from config import APP_DESCRIPTION, APP_NAME, APP_TAGLINE, APP_VERSION
from utils.session_io import (default_filename, export_session, import_session,
                              session_summary)
from utils.state import reset_pipeline_state


def render() -> None:
    page_header("Settings", "Customize ChurnIQ to match how you work.")

    # ── Appearance ───────────────────────────────────────────────────────
    st.markdown("#### Appearance")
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

    # ── Save / load session ──────────────────────────────────────────────
    st.markdown("#### Save & restore your work")
    summary = session_summary()
    st.markdown(
        f"<div class='card' style='padding:1rem 1.2rem'>"
        f"<div class='card-title'>Current session</div>"
        f"<p class='card-sub'>"
        f"{summary['rows']:,} customers loaded · "
        f"{'model trained (' + summary['model_name'] + ')' if summary['has_models'] else 'no model yet'} · "
        f"{summary['n_snapshots']} snapshot(s) · "
        f"{summary['n_actions']} customer(s) actioned</p></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "Download your full session — data, trained model, predictions, "
        "snapshots, and follow-up statuses — as a single file. Re-upload it "
        "any time to pick up exactly where you left off, even on another computer."
    )

    sc1, sc2 = st.columns(2)
    with sc1:
        if summary["rows"] > 0:
            try:
                blob = export_session()
                st.download_button(
                    "Download my session",
                    data=blob,
                    file_name=default_filename(),
                    mime="application/octet-stream",
                    width="stretch",
                    type="primary",
                )
            except Exception as e:
                st.warning(f"Could not prepare session for download: {e}")
        else:
            st.button("Download my session", width="stretch", disabled=True,
                       help="Load some data first.")
    with sc2:
        uploaded = st.file_uploader(
            "Restore a saved session (.churniq)",
            type=["churniq", "joblib", "pkl"],
            label_visibility="collapsed",
        )
        if uploaded is not None:
            if st.button("Restore this session", width="stretch"):
                try:
                    info = import_session(uploaded.getvalue())
                    st.success(
                        f"Session restored (saved {info['saved_at']}). "
                        f"{info['n_snapshots']} snapshot(s) loaded."
                    )
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))

    divider()

    # ── Data management ──────────────────────────────────────────────────
    st.markdown("#### Data and model management")
    st.markdown(
        "Use these controls to reset your session or clear cached models.",
        unsafe_allow_html=True,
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
