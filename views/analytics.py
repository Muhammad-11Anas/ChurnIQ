"""
ChurnIQ — Customer Analytics page (EDA)
========================================
Interactive analytics with one-line business insights per chart.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from assets.styles import divider, empty_state, insight, page_header
from utils.data import to_binary_target
from utils.state import has_data
from utils.viz import (churn_by_category, churn_donut, numeric_distribution)


def render() -> None:
    page_header(
        "Customer Analytics",
        "Understand who your customers are and how they behave.",
    )

    if not has_data():
        empty_state(
            "Upload your data to unlock analytics",
            "Go to Upload Data to add a CSV or load the sample dataset, "
            "then return here to explore patterns.",
        )
        return

    df = st.session_state.raw_df
    target = st.session_state.target_col
    schema = st.session_state.schema or {}

    # Working frame with a clean 0/1 churn column
    work = df.copy()
    work["_churn"] = to_binary_target(df[target])
    churn_rate = work["_churn"].mean()

    # ── KPI strip ────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Customers analyzed", f"{len(work):,}")
    c2.metric("Churn rate",         f"{churn_rate*100:.1f}%")
    numeric_cols = [c for c, m in schema.items() if m["type"] == "numerical"]
    cat_cols     = [c for c, m in schema.items() if m["type"] == "categorical"]
    c3.metric("Numerical features",   f"{len(numeric_cols)}")
    c4.metric("Categorical features", f"{len(cat_cols)}")

    divider()

    # ── Tabbed analytics ─────────────────────────────────────────────────
    tab_overview, tab_segments, tab_features = st.tabs(
        ["Overview", "Segments", "Feature deep-dive"]
    )

    with tab_overview:
        _tab_overview(work, churn_rate, cat_cols)

    with tab_segments:
        _tab_segments(work, cat_cols, numeric_cols)

    with tab_features:
        _tab_features(work, numeric_cols, cat_cols)


# ────────────────────────────────────────────────────────────────────────────
# TABS
# ────────────────────────────────────────────────────────────────────────────
def _tab_overview(df: pd.DataFrame, churn_rate: float, cat_cols: list[str]) -> None:
    left, right = st.columns([1, 1])
    with left:
        st.markdown("#### Outcome breakdown")
        # FIX BUG-002: unique key prevents collision with same donut elsewhere
        st.plotly_chart(churn_donut(churn_rate), width="stretch",
                        key="analytics_overview_donut")
        insight(
            f"<strong>{churn_rate*100:.1f}%</strong> of customers in your "
            f"dataset have already churned."
        )
    with right:
        st.markdown("#### Highest-churn category")
        if cat_cols:
            # find category with highest within-segment churn rate
            best_col, best_rate, best_val = None, -1, None
            for c in cat_cols:
                grouped = df.groupby(c)["_churn"].mean()
                if grouped.empty:
                    continue
                top = grouped.idxmax()
                if grouped[top] > best_rate:
                    best_rate, best_col, best_val = grouped[top], c, top
            if best_col is not None:
                # FIX BUG-003: unique key for the overview category chart
                st.plotly_chart(
                    churn_by_category(df, best_col, "_churn"),
                    width="stretch",
                    key=f"analytics_overview_cat_{best_col}",
                )
                insight(
                    f"In <strong>{best_col}</strong>, the value "
                    f"'<strong>{best_val}</strong>' shows the highest churn "
                    f"rate ({best_rate*100:.1f}%). Focus retention efforts "
                    f"on this segment."
                )
            else:
                st.info("No categorical columns to compare.")
        else:
            st.info("No categorical columns to compare.")


def _tab_segments(df: pd.DataFrame, cat_cols: list[str],
                  numeric_cols: list[str]) -> None:
    if not cat_cols:
        st.info("No categorical columns available for segment analysis.")
        return

    selected = st.selectbox(
        "Choose a customer attribute to break down",
        cat_cols,
    )
    # FIX BUG-004: unique key for the segments category chart
    st.plotly_chart(
        churn_by_category(df, selected, "_churn"),
        width="stretch",
        key=f"analytics_segments_cat_{selected}",
    )

    grouped = df.groupby(selected)["_churn"].agg(["count", "mean"]).reset_index()
    grouped.columns = [selected, "Customers", "Churn rate"]
    grouped["Churn rate"] = (grouped["Churn rate"] * 100).round(1)
    grouped = grouped.sort_values("Churn rate", ascending=False)
    st.markdown("#### Detailed segment table")
    st.dataframe(grouped, width="stretch", hide_index=True,
                 height=min(380, 40 + 35 * len(grouped)))

    # FIX BUG-016: guard against an empty groupby (all-null segment column)
    if grouped.empty:
        st.info("This attribute has no values to summarize.")
        return
    top = grouped.iloc[0]
    insight(
        f"The '<strong>{top[selected]}</strong>' segment churns at "
        f"<strong>{top['Churn rate']:.1f}%</strong> across "
        f"<strong>{int(top['Customers']):,}</strong> customers."
    )


def _tab_features(df: pd.DataFrame, numeric_cols: list[str],
                  cat_cols: list[str]) -> None:
    if not numeric_cols and not cat_cols:
        st.info("No analyzable columns available.")
        return

    choice = st.selectbox(
        "Pick a feature to inspect",
        numeric_cols + cat_cols,
    )

    if choice in numeric_cols:
        # FIX BUG-005: unique key for the numeric distribution chart
        st.plotly_chart(
            numeric_distribution(df, choice, "_churn"),
            width="stretch",
            key=f"analytics_feature_num_{choice}",
        )
        churned_avg = df.loc[df["_churn"] == 1, choice].mean()
        stayed_avg  = df.loc[df["_churn"] == 0, choice].mean()
        gap = churned_avg - stayed_avg
        direction = "higher" if gap > 0 else "lower"
        insight(
            f"Customers who churned have a {direction} average "
            f"<strong>{choice}</strong> ({churned_avg:.2f}) versus customers "
            f"who stayed ({stayed_avg:.2f})."
        )
    else:
        # FIX BUG-001: unique key for the feature category chart (crash site)
        st.plotly_chart(
            churn_by_category(df, choice, "_churn"),
            width="stretch",
            key=f"analytics_feature_cat_{choice}",
        )
        grouped = df.groupby(choice)["_churn"].mean().sort_values(ascending=False)
        # FIX BUG-015: guard against empty groupby (all-null categorical column)
        if grouped.empty:
            st.info("This feature has no values to summarize.")
            return
        top_val, top_rate = grouped.index[0], grouped.iloc[0]
        insight(
            f"Within <strong>{choice}</strong>, customers with value "
            f"'<strong>{top_val}</strong>' churn at "
            f"<strong>{top_rate*100:.1f}%</strong> — the highest in this group."
        )
