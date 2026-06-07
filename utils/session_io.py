"""
ChurnIQ — Session persistence
==============================
Save the full working session (uploaded data, trained models, predictions,
snapshots, action statuses, settings) to a single downloadable file, and
restore it later. This lets a non-technical user close the browser and pick
up exactly where they left off.

The session is serialized with joblib (handles sklearn models, scalers, and
pandas frames) into an in-memory bytes blob that the user downloads as a
``.churniq`` file and re-uploads to restore.
"""

from __future__ import annotations

import io
from datetime import datetime

import joblib
import streamlit as st


# Keys that make up a restorable session. We deliberately exclude transient
# UI keys (active_page, widget seeds) so a restore doesn't fight the UI.
PERSIST_KEYS = [
    "raw_df",
    "target_col",
    "schema",
    "data_quality",
    "data_signature",
    "X",
    "y",
    "cat_in",
    "artifacts",
    "active_model_name",
    "predictions_df",
    "shap_values",
    "shap_background",
    "snapshots",
    "benchmark_industry",
    "action_status",     # customer action tracking
    "theme_mode",
]

SESSION_FORMAT_VERSION = 1


def export_session() -> bytes:
    """Serialize the current session into a downloadable bytes blob."""
    payload = {
        "_format_version": SESSION_FORMAT_VERSION,
        "_saved_at": datetime.now().isoformat(timespec="seconds"),
        "data": {},
    }
    for key in PERSIST_KEYS:
        if key in st.session_state:
            payload["data"][key] = st.session_state[key]

    buf = io.BytesIO()
    joblib.dump(payload, buf, compress=3)
    return buf.getvalue()


def import_session(blob: bytes) -> dict:
    """Restore a session from a previously-exported blob.

    Returns a small summary dict for display. Raises ValueError on a bad file.
    """
    buf = io.BytesIO(blob)
    try:
        payload = joblib.load(buf)
    except Exception as exc:
        raise ValueError(
            "This file could not be read. Make sure it is a .churniq session "
            "file exported from ChurnIQ."
        ) from exc

    if not isinstance(payload, dict) or "data" not in payload:
        raise ValueError("This file is not a valid ChurnIQ session.")

    version = payload.get("_format_version", 0)
    if version > SESSION_FORMAT_VERSION:
        raise ValueError(
            "This session was saved by a newer version of ChurnIQ. "
            "Please update before loading it."
        )

    data = payload["data"]
    for key, value in data.items():
        st.session_state[key] = value

    return {
        "saved_at": payload.get("_saved_at", "unknown"),
        "n_keys": len(data),
        "has_data": "raw_df" in data,
        "has_models": "artifacts" in data,
        "n_snapshots": len(data.get("snapshots", []) or []),
    }


def session_summary() -> dict:
    """Lightweight description of what is currently in the session, for the UI."""
    df = st.session_state.get("raw_df")
    arts = st.session_state.get("artifacts")
    preds = st.session_state.get("predictions_df")
    snaps = st.session_state.get("snapshots", []) or []
    actions = st.session_state.get("action_status", {}) or {}
    return {
        "rows":        0 if df is None else len(df),
        "has_models":  arts is not None,
        "model_name":  st.session_state.get("active_model_name") or "—",
        "has_preds":   preds is not None,
        "n_snapshots": len(snaps),
        "n_actions":   len([v for v in actions.values() if v and v != "Open"]),
    }


def default_filename() -> str:
    return f"churniq_session_{datetime.now():%Y%m%d_%H%M}.churniq"
