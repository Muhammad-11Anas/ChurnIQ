"""
ChurnIQ — Customer action tracking
==================================
Lets a retention team mark where each at-risk customer stands in the
follow-up workflow: Open -> Contacted -> Saved / Lost.

Status is keyed by customer ID (or row index) and stored in session_state
under ``action_status``. It is included in session export/import so progress
survives across sessions.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st


# Workflow stages, in order. "Open" is the implicit default (untouched).
STATUS_OPTIONS = ["Open", "Contacted", "Saved", "Lost"]

STATUS_META = {
    "Open":      {"key": "open",      "label": "Open",      "desc": "Not yet actioned."},
    "Contacted": {"key": "contacted", "label": "Contacted", "desc": "Outreach has started."},
    "Saved":     {"key": "saved",     "label": "Saved",     "desc": "Successfully retained."},
    "Lost":      {"key": "lost",      "label": "Lost",      "desc": "Customer churned."},
}


def _store() -> dict:
    if "action_status" not in st.session_state:
        st.session_state.action_status = {}
    return st.session_state.action_status


def get_status(customer_key: str) -> str:
    return _store().get(str(customer_key), "Open")


def set_status(customer_key: str, status: str) -> None:
    if status not in STATUS_OPTIONS:
        status = "Open"
    store = _store()
    if status == "Open":
        # keep the store lean — drop defaults
        store.pop(str(customer_key), None)
    else:
        store[str(customer_key)] = status


def status_counts() -> dict:
    """Tally the current statuses (excluding the implicit Open default)."""
    store = _store()
    counts = {s: 0 for s in STATUS_OPTIONS}
    for v in store.values():
        if v in counts:
            counts[v] += 1
    return counts


def resolve_customer_key(row: pd.Series, fallback_index) -> str:
    """Pick a stable identifier for a customer row."""
    for c in row.index:
        if str(c).lower() in ("customerid", "customer_id", "id", "user_id"):
            return str(row[c])
    return str(fallback_index)


def attach_status_column(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with a 'Status' column derived from the store."""
    out = df.copy()
    id_col = None
    for c in out.columns:
        if str(c).lower() in ("customerid", "customer_id", "id", "user_id"):
            id_col = c
            break
    keys = (out[id_col].astype(str) if id_col
            else out.index.astype(str))
    out["Status"] = [get_status(k) for k in keys]
    return out
