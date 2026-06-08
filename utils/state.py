"""
ChurnIQ — Session state
=======================
A single source of truth for what's stored in Streamlit session state.
"""

from __future__ import annotations

import streamlit as st


DEFAULTS = {
    # navigation
    "active_page": "dashboard",
    "theme_mode": "light",

    # data
    "raw_df":      None,   # uploaded dataframe (raw)
    "target_col":  None,
    "schema":      None,
    "data_signature": None,
    "data_quality":   None,

    # preprocessing artifacts
    "X":           None,
    "y":           None,
    "cat_in":      None,

    # training artifacts
    "artifacts":   None,    # TrainingArtifacts dataclass
    "active_model_name": None,

    # predictions for the loaded dataset
    "predictions_df": None,

    # SHAP cache
    "shap_values": None,
    "shap_background": None,

    # Prediction snapshots for the "What Changed?" view
    "snapshots":   [],

    # Customer action tracking (customer_id -> status)
    "action_status": {},

    # Prepared PDF report (two-step download flow)
    "pdf_ready": False,
    "pdf_bytes": None,

    # Industry benchmark choice
    "benchmark_industry": "Telecom & ISP",
}


def init_state() -> None:
    """Make sure every key we use exists with a sensible default."""
    for k, v in DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = v


def reset_pipeline_state() -> None:
    """Clear downstream state when data changes."""
    keys = ("X", "y", "cat_in", "artifacts", "active_model_name",
            "predictions_df", "shap_values", "shap_background")
    for k in keys:
        st.session_state[k] = DEFAULTS[k]


def has_data() -> bool:
    return st.session_state.get("raw_df") is not None


def has_models() -> bool:
    return st.session_state.get("artifacts") is not None


def active_model():
    """Return the currently-selected fitted model, or None."""
    arts = st.session_state.get("artifacts")
    name = st.session_state.get("active_model_name")
    if arts is None or name is None:
        return None
    return arts.models.get(name)
