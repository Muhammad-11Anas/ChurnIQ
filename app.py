"""
ChurnIQ — Main entry point
==========================
A modern AI SaaS platform for customer churn prediction and retention.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from assets.styles import get_theme, inject_css
from config import APP_NAME, APP_TAGLINE, NAV_ITEMS
from views import (analytics, dashboard, explain, predictions, reports,
                    retention, settings, upload, whats_changed)
from utils.state import has_data, has_models, init_state


# ────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG  (must be the first Streamlit call)
# ────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title=f"{APP_NAME} — {APP_TAGLINE}",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ────────────────────────────────────────────────────────────────────────────
# BOOTSTRAP
# ────────────────────────────────────────────────────────────────────────────
init_state()
inject_css()


# ────────────────────────────────────────────────────────────────────────────
# PAGE REGISTRY
# ────────────────────────────────────────────────────────────────────────────
PAGES = {
    "dashboard":     dashboard.render,
    "upload":        upload.render,
    "analytics":     analytics.render,
    "predictions":   predictions.render,
    "retention":     retention.render,
    "explain":       explain.render,
    "whats_changed": whats_changed.render,
    "reports":       reports.render,
    "settings":      settings.render,
}


# ────────────────────────────────────────────────────────────────────────────
# TOP NAVIGATION BAR — brand + one-click page tabs + status
# Replaces the old sidebar entirely. A single horizontal nav avoids the
# collapse/re-open problem and reads like a modern SaaS top bar.
# ────────────────────────────────────────────────────────────────────────────
def _on_nav_change() -> None:
    """Callback fired the instant the nav radio changes — translate the chosen
    label into the active page key. Using a callback (not post-hoc comparison)
    is what prevents the click from being reverted on the same rerun."""
    chosen_label = st.session_state.get("topnav_radio")
    for label, key in NAV_ITEMS:
        if label == chosen_label:
            st.session_state.active_page = key
            return


def render_top_nav() -> None:
    t = get_theme()
    labels = [label for label, _key in NAV_ITEMS]
    keys   = [k for _label, k in NAV_ITEMS]
    active = st.session_state.get("active_page", "dashboard")
    try:
        idx = keys.index(active)
    except ValueError:
        idx = 0
    active_label = labels[idx]

    # ── Brand + status row ───────────────────────────────────────────────
    brand_col, status_col = st.columns([2, 3])
    with brand_col:
        st.markdown(
            f"""
            <div class="topbar-brand">
                <span class="topbar-logo">{APP_NAME}</span>
                <span class="topbar-tag">{APP_TAGLINE}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with status_col:
        data_on   = has_data()
        models_on = has_models()
        preds_on  = st.session_state.get("predictions_df") is not None

        def _dot(on: bool, label: str) -> str:
            c = t["success"] if on else t["text_dim"]
            return (f"<span class='topbar-status'>"
                    f"<span class='topbar-dot' style='background:{c};"
                    f"box-shadow:0 0 5px {c if on else 'transparent'}'></span>"
                    f"{label}</span>")

        st.markdown(
            "<div class='topbar-status-row'>"
            + _dot(data_on,   "Data")
            + _dot(models_on, "Models")
            + _dot(preds_on,  "Predictions")
            + "</div>",
            unsafe_allow_html=True,
        )

    # ── One-click page tabs (horizontal radio styled as a segmented nav) ──
    # The widget's stored value is the single source of truth for the radio.
    # We only seed it when it is missing or when another part of the app has
    # navigated programmatically (active_page changed without the radio).
    if ("topnav_radio" not in st.session_state
            or st.session_state.get("_nav_synced_to") != active):
        st.session_state["topnav_radio"] = active_label
        st.session_state["_nav_synced_to"] = active

    st.radio(
        "Navigation",
        options=labels,
        horizontal=True,
        label_visibility="collapsed",
        key="topnav_radio",
        on_change=_on_nav_change,
    )

    st.markdown("<div class='topbar-divider'></div>", unsafe_allow_html=True)


# ────────────────────────────────────────────────────────────────────────────
# RUN
# ────────────────────────────────────────────────────────────────────────────
def main() -> None:
    render_top_nav()
    page_key = st.session_state.get("active_page", "dashboard")
    render_fn = PAGES.get(page_key, dashboard.render)
    render_fn()


if __name__ == "__main__":
    main()
