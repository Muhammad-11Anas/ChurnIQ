"""
ChurnIQ — Upload Data page
==========================
Drag-and-drop upload, auto-detection of the target column,
data-quality summary, and friendly onboarding.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from assets.styles import divider, empty_state, insight, page_header
from config import SAMPLE_DATASETS, DATA_DIR
from utils.data import (build_schema, data_quality_report,
                         detect_target_column, load_sample_dataset,
                         load_uploaded_file, validate_dataset)
from utils.state import reset_pipeline_state


def render() -> None:
    page_header(
        "Upload your customer data",
        "Drop in a CSV or Excel file. ChurnIQ will handle the rest.",
    )

    # ── Two columns: uploader + sample loader ────────────────────────────
    left, right = st.columns([2, 1])

    with left:
        st.markdown(
            "<div class='card' style='padding:1.2rem 1.4rem;'>"
            "<div class='card-title'>Upload a file</div>"
            "<p class='card-sub'>Accepted formats: CSV, Excel (.xlsx, .xls). "
            "Up to 200 MB.</p></div>",
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Drag and drop your dataset here",
            type=["csv", "xlsx", "xls"],
            label_visibility="collapsed",
        )

        if uploaded is not None:
            _handle_upload(uploaded)

    with right:
        st.markdown(
            "<div class='card' style='padding:1.2rem 1.4rem;'>"
            "<div class='card-title'>Try a sample dataset</div>"
            "<p class='card-sub'>No data ready? Try the Telco customer "
            "churn dataset to explore the platform.</p></div>",
            unsafe_allow_html=True,
        )
        sample = st.selectbox(
            "Choose a sample",
            options=["—"] + list(SAMPLE_DATASETS.keys()),
            label_visibility="collapsed",
        )
        if sample != "—":
            if st.button("Load this sample", width="stretch"):
                _load_sample(sample)

    divider()

    # ── Show preview if data is loaded ───────────────────────────────────
    df = st.session_state.get("raw_df")
    if df is None:
        empty_state(
            "No file loaded yet",
            "Once you upload a customer dataset (or load a sample), you will "
            "see a preview, quality summary, and column information here.",
        )
        return

    _render_data_overview(df)


# ────────────────────────────────────────────────────────────────────────────
# HANDLERS
# ────────────────────────────────────────────────────────────────────────────
def _handle_upload(uploaded) -> None:
    """Read the uploaded file into session state."""
    try:
        with st.spinner("Reading your file..."):
            df = load_uploaded_file(uploaded)
    except Exception as e:
        st.error(
            f"Could not read this file: {e}  \n"
            "Please check the file is a valid CSV or Excel file, then try uploading again."
        )
        # Reset session so the widget re-enables
        if st.button("Clear and try again"):
            st.session_state.raw_df = None
            st.rerun()
        return
    _stage_dataframe(df, source_label=uploaded.name)


def _load_sample(name: str) -> None:
    """Load a bundled sample dataset."""
    path = DATA_DIR / SAMPLE_DATASETS[name]
    if not path.exists():
        st.error(
            f"Sample dataset '{name}' was not found at {path}. "
            "Please re-add the file to /data."
        )
        return
    df = load_sample_dataset(str(path))
    _stage_dataframe(df, source_label=f"Sample: {name}")


def _stage_dataframe(df: pd.DataFrame, source_label: str) -> None:
    """Set session state for a freshly-loaded dataframe."""
    detected = detect_target_column(df)
    if detected is None and len(df.columns) > 0:
        detected = df.columns[-1]

    # detect if anything changed; reset pipeline state if so
    signature = f"{source_label}::{df.shape}::{','.join(df.columns)}"
    if st.session_state.get("data_signature") != signature:
        st.session_state.data_signature = signature
        st.session_state.raw_df = df
        st.session_state.target_col = detected
        st.session_state.schema = build_schema(df, detected) if detected else {}
        st.session_state.data_quality = (
            data_quality_report(df, detected) if detected else None
        )
        reset_pipeline_state()
    st.success(f"Loaded {len(df):,} rows × {df.shape[1]} columns from "
               f"**{source_label}**.")


# ────────────────────────────────────────────────────────────────────────────
# PREVIEW + QUALITY
# ────────────────────────────────────────────────────────────────────────────
def _render_data_overview(df: pd.DataFrame) -> None:
    # Target picker (in case we got it wrong)
    st.markdown("#### Confirm the churn column")
    cols = df.columns.tolist()
    current = st.session_state.target_col or detect_target_column(df)
    if current not in cols:
        current = cols[-1]

    target = st.selectbox(
        "Which column tells us whether a customer churned?",
        options=cols,
        index=cols.index(current),
        help="ChurnIQ auto-detects this, but you can override it.",
    )
    if target != st.session_state.target_col:
        st.session_state.target_col = target
        st.session_state.schema = build_schema(df, target)
        st.session_state.data_quality = data_quality_report(df, target)
        reset_pipeline_state()

    ok, msg = validate_dataset(df, target)
    if ok:
        st.success(msg)
    else:
        st.error(msg)
        return

    divider()

    # ── KPI summary ──────────────────────────────────────────────────────
    quality = st.session_state.get("data_quality")
    if quality is None:
        quality = data_quality_report(df, target)
        st.session_state.data_quality = quality
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows",            f"{quality['rows']:,}")
    c2.metric("Columns",         f"{quality['cols']}")
    c3.metric("Missing values",  f"{quality['missing']:,}")
    c4.metric(
        "Churn rate",
        f"{quality['churn_rate']:.1f}%" if quality.get("churn_rate") is not None else "—",
    )

    # ── Quality issues ───────────────────────────────────────────────────
    st.markdown("#### Data quality check")
    issues = quality.get("issues") or []
    if not issues:
        insight("No data quality issues detected.")
    else:
        for issue in issues:
            insight(issue)

    # ── Preview table ────────────────────────────────────────────────────
    st.markdown("#### Data preview")
    st.dataframe(df.head(10), width="stretch", height=320)

    # ── Column information ───────────────────────────────────────────────
    st.markdown("#### Columns detected")
    schema = st.session_state.schema or {}
    rows = []
    for col, meta in schema.items():
        if meta["type"] == "numerical":
            detail = (f"Range {meta['min']:.2f} to {meta['max']:.2f}, "
                      f"average {meta['mean']:.2f}")
            kind = "Numerical"
        else:
            vals = ", ".join(map(str, meta["values"][:5]))
            detail = f"Values: {vals}" + ("..." if len(meta["values"]) > 5 else "")
            kind = "Categorical"
        rows.append({"Column": col, "Type": kind, "Details": detail})
    schema_df = pd.DataFrame(rows)
    st.dataframe(schema_df, width="stretch", height=320, hide_index=True)

    divider()

    st.markdown("#### What is next?")
    nxt1, nxt2 = st.columns(2)
    with nxt1:
        if st.button("Explore analytics", width="stretch"):
            st.session_state.active_page = "analytics"
            st.rerun()
    with nxt2:
        if st.button("Generate churn predictions", width="stretch"):
            st.session_state.active_page = "predictions"
            st.rerun()
