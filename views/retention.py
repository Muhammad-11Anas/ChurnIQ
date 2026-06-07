"""
ChurnIQ — Retention Forecast page
==================================
Estimates how long customers are expected to keep using the product
based on their churn-probability score and the dataset's average tenure.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from assets.styles import divider, empty_state, insight, page_header
from utils.models import retention_duration_for_all
from utils.state import has_data, has_models
from utils.viz import retention_timeline


def render() -> None:
    page_header(
        "Retention Forecast",
        "How long are your customers expected to keep using your product?",
    )

    if not has_data() or not has_models():
        empty_state(
            "Train a model to see retention forecasts",
            "Once you have predictions, ChurnIQ estimates each customer's "
            "expected remaining lifetime and breaks it down by risk band.",
        )
        return

    preds = st.session_state.predictions_df.copy()
    df_raw = st.session_state.raw_df

    # Try to anchor on a "tenure" or similar column when available
    avg_tenure = _infer_avg_tenure(df_raw)

    # ── Compute durations ────────────────────────────────────────────────
    durations = retention_duration_for_all(
        preds["churn_probability"].values, avg_tenure_months=avg_tenure
    )
    preds = pd.concat([preds.reset_index(drop=True),
                       durations.reset_index(drop=True)], axis=1)

    # ── KPI strip ────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    overall_median = durations["estimated_midpoint"].median()
    hr = preds[preds["risk_band"] == "High Risk"]["churn_probability"]
    lr = preds[preds["risk_band"] == "Low Risk"]["churn_probability"]
    from utils.models import estimate_retention_duration as _erd
    hr_mid = _erd(float(hr.mean()), avg_tenure)[0] if len(hr) else 0
    lr_mid = _erd(float(lr.mean()), avg_tenure)[1] if len(lr) else 0
    c1.metric("Typical customer lifetime",
              f"{overall_median:.0f} mo",
              help="Median expected months remaining across all customers.")
    c2.metric("Loyal customers (median)",
              f"{lr_mid:.0f} mo",
              help="Expected remaining lifetime for your low-risk segment.")
    c3.metric("At-risk customers (median)",
              f"{hr_mid:.0f} mo",
              help="Expected remaining lifetime for your high-risk segment.")
    c4.metric("Customers in forecast", f"{len(preds):,}")

    divider()

    # ── Timeline by risk band ────────────────────────────────────────────
    st.markdown("#### Expected lifetime by risk band")
    band_summary = (
        preds.groupby("risk_band")[["estimated_min_months",
                                    "estimated_max_months"]]
             .mean().reset_index()
    )
    band_summary["Average Months"] = (
        band_summary["estimated_min_months"]
        + band_summary["estimated_max_months"]
    ) / 2
    band_summary = band_summary.rename(columns={"risk_band": "Risk Band"})
    # ensure consistent ordering
    order = ["Low Risk", "Medium Risk", "High Risk"]
    band_summary["__order"] = band_summary["Risk Band"].apply(
        lambda x: order.index(x) if x in order else 99
    )
    band_summary = band_summary.sort_values("__order").drop(columns="__order")

    # FIX BUG-014: unique key for retention timeline chart
    st.plotly_chart(retention_timeline(band_summary), width="stretch",
                    key="retention_timeline")

    # Insight
    if "High Risk" in band_summary["Risk Band"].values:
        hi = band_summary.loc[band_summary["Risk Band"] == "High Risk",
                              "Average Months"].iloc[0]
        if "Low Risk" in band_summary["Risk Band"].values:
            lo = band_summary.loc[band_summary["Risk Band"] == "Low Risk",
                                  "Average Months"].iloc[0]
            insight(
                f"High-risk customers are expected to stay around "
                f"<strong>{hi:.0f} months</strong>, while low-risk customers "
                f"are projected to remain for <strong>{lo:.0f} months</strong>. "
                f"The best time to intervene with high-risk customers is "
                f"<strong>within the next 30 days</strong> — before churn intent hardens."
            )

    divider()

    # ── Per-customer view ────────────────────────────────────────────────
    st.markdown("#### Individual customer estimates")
    display = preds.copy()
    display["Expected duration"] = display.apply(
        lambda r: f"{r['estimated_min_months']:.0f} to "
                  f"{r['estimated_max_months']:.0f} months",
        axis=1,
    )
    display["Churn risk"] = (display["churn_probability"] * 100).round(1).astype(str) + "%"
    display = display.rename(columns={"risk_band": "Risk band"})

    # show the most useful columns
    keep = ["Risk band", "Churn risk", "Expected duration"]
    rest = [c for c in display.columns
            if c not in keep + ["churn_probability",
                                "estimated_min_months",
                                "estimated_max_months",
                                "estimated_midpoint"]]
    show = display[keep + rest].sort_values("Churn risk", ascending=False)
    st.dataframe(show, width="stretch", height=460, hide_index=True)


# ────────────────────────────────────────────────────────────────────────────
# HELPERS
# ────────────────────────────────────────────────────────────────────────────
def _infer_avg_tenure(df: pd.DataFrame) -> float:
    """Best-effort guess at average customer tenure in months."""
    candidates = ["tenure", "Tenure", "TENURE", "months", "Months", "customer_age"]
    for c in candidates:
        if c in df.columns:
            try:
                vals = pd.to_numeric(df[c], errors="coerce").dropna()
                if len(vals) and 1 < vals.mean() < 200:
                    return float(vals.mean())
            except Exception:
                pass
    return 32.0   # reasonable default
