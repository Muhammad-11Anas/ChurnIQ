"""
ChurnIQ — Explainable AI page
==============================
SHAP-powered explanations at two levels:
  - Global: what drives churn across the entire customer base?
  - Per-customer: why is THIS person at risk, and what to do about it?
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from assets.styles import (confidence_pill, divider, empty_state, insight,
                            page_header, risk_badge)
from config import risk_band
from utils.actions import (STATUS_OPTIONS, get_status, resolve_customer_key,
                           set_status)
from utils.models import (compute_shap_values, confidence_for_probability,
                          estimate_retention_duration,
                          global_feature_importance, top_drivers_for_row)
from utils.recommendations import (fleet_recommendations,
                                    recommendations_for_customer)
from utils.state import has_models
from utils.viz import feature_importance_bar, waterfall_explain

# Max rows fed to SHAP for the global explanation (perf cap).
MAX_SHAP_ROWS = 600


def render() -> None:
    page_header(
        "Explainable AI",
        "See exactly why each customer is predicted to stay or leave.",
    )

    if not has_models():
        empty_state(
            "Train a model to unlock explanations",
            "Once a model is trained, ChurnIQ can show you the factors "
            "behind every prediction in plain language.",
        )
        return

    arts = st.session_state.artifacts
    model_name = st.session_state.active_model_name

    tab_global, tab_customer = st.tabs(
        ["Across all customers", "Per-customer"]
    )

    with tab_global:
        _render_global(arts, model_name)

    with tab_customer:
        _render_per_customer(arts, model_name)


# ────────────────────────────────────────────────────────────────────────────
# GLOBAL
# ────────────────────────────────────────────────────────────────────────────
def _render_global(arts, model_name: str) -> None:
    sv, bg = _ensure_shap_global(arts, model_name)
    if sv is None:
        return

    importance = global_feature_importance(sv, arts.feature_names, n=12)

    top_feature = importance.iloc[0]["feature"]
    from utils.viz import _humanize
    insight(
        f"The single biggest driver of churn across your customer base is "
        f"<strong>{_humanize(top_feature)}</strong>. Optimizing this attribute "
        f"could have a significant retention impact."
    )

    st.markdown(
        "**What this chart shows in plain terms:** Each bar is a customer "
        "attribute, and the longer the bar, the more that attribute pushes "
        "ChurnIQ's churn predictions up or down across all your customers. "
        "Focus your retention strategy on the factors at the top."
    )

    # FIX BUG-009: unique key for global feature importance chart
    st.plotly_chart(feature_importance_bar(importance),
                    width="stretch", key="explain_global_importance")

    divider()

    # ── Fleet-level recommendations ──────────────────────────────────────
    preds = st.session_state.predictions_df
    if preds is not None:
        counts = preds["risk_band"].value_counts().to_dict()
        recs = fleet_recommendations(counts, importance)
        st.markdown("#### Strategic retention recommendations")
        for r in recs:
            st.markdown(
                f"""
                <div class="rec-card {r['severity']}">
                    <div class="rec-card-title">{r['title']}</div>
                    <p class="rec-card-body">{r['body']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


# ────────────────────────────────────────────────────────────────────────────
# PER-CUSTOMER
# ────────────────────────────────────────────────────────────────────────────
def _render_per_customer(arts, model_name: str) -> None:
    preds = st.session_state.predictions_df
    if preds is None:
        st.info("Train a model first.")
        return

    # ── Pick a customer ──────────────────────────────────────────────────
    st.markdown("#### Find a customer")
    fcol1, fcol2, fcol3 = st.columns([1, 1, 2])
    with fcol1:
        risk_filter = st.selectbox(
            "Risk band",
            ["High Risk", "Medium Risk", "Low Risk", "All"],
            index=0,   # default to High Risk — most actionable
            help="Start with High Risk to find the customers who need attention first.",
        )
    with fcol2:
        sort_by = st.selectbox(
            "Sort by",
            ["Highest risk first", "Lowest risk first"],
        )
    with fcol3:
        search_term = st.text_input(
            "Search by customer ID or any value",
            placeholder="e.g. 4321-XYZAB or 'Fiber optic'",
        )

    pool = preds if risk_filter == "All" \
                 else preds[preds["risk_band"] == risk_filter]

    # Apply search
    if search_term.strip():
        mask = pd.Series([False] * len(pool), index=pool.index)
        for col in pool.columns:
            mask = mask | pool[col].astype(str).str.contains(
                search_term.strip(), case=False, na=False
            )
        pool = pool[mask]

    # Apply sort
    ascending = sort_by == "Lowest risk first"
    pool = pool.sort_values("churn_probability", ascending=ascending)

    if pool.empty:
        st.warning("No customers match your filter. Try broadening the search or selecting a different risk band.")
        return

    # show count context
    st.caption(
        f"Showing {len(pool):,} customers"
        + (f" · filtered from {len(preds):,}" if len(pool) < len(preds) else "")
        + " · select one below to see their full explanation."
    )

    id_col = _find_id_column(pool)
    labels = (pool[id_col].astype(str).values
              if id_col else pool.index.astype(str).values)
    choice = st.selectbox(
        "Select customer",
        options=list(range(len(pool))),
        format_func=lambda i: f"{labels[i]}  —  {pool.iloc[i]['churn_probability']*100:.1f}% churn risk  ({pool.iloc[i]['risk_band']})",
        help="Select a customer to see a full explanation of their risk and recommended actions.",
    )

    row_in_pool = pool.iloc[choice]
    original_index = row_in_pool.name  # index in full preds frame

    # ── Header ───────────────────────────────────────────────────────────
    band = risk_band(float(row_in_pool["churn_probability"]))
    conf = confidence_for_probability(float(row_in_pool["churn_probability"]))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Churn probability", f"{row_in_pool['churn_probability']*100:.1f}%")
    c2.markdown(
        f"<div class='field-label'>Risk classification</div>"
        f"<div style='padding-top:0.5rem'>"
        f"{risk_badge(band['label'], band['key'])}</div>",
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"<div class='field-label'>Prediction confidence</div>"
        f"<div style='padding-top:0.5rem'>{confidence_pill(float(conf))}</div>"
        f"<div class='field-hint'>"
        f"Treat 'Exploratory' predictions with caution.</div>",
        unsafe_allow_html=True,
    )
    c4.metric("Active model", model_name)

    # ── Action tracking for this customer ────────────────────────────────
    cust_key = resolve_customer_key(row_in_pool, original_index)
    current_status = get_status(cust_key)
    st.markdown("")
    sc1, sc2 = st.columns([1, 3])
    with sc1:
        new_status = st.selectbox(
            "Follow-up status",
            STATUS_OPTIONS,
            index=STATUS_OPTIONS.index(current_status),
            help="Track where this customer stands in your retention workflow. "
                 "Saved automatically and included when you export your session.",
            key=f"status_select_{cust_key}",
        )
        if new_status != current_status:
            set_status(cust_key, new_status)
            st.rerun()
    with sc2:
        st.markdown(
            f"<div class='field-label' style='padding-top:1.9rem'>"
            f"This status is saved with your session and visible on the "
            f"customer list and reports.</div>",
            unsafe_allow_html=True,
        )

    divider()
    X = st.session_state.X
    X_s = pd.DataFrame(arts.scaler.transform(X), columns=X.columns,
                        index=X.index)

    # Find this customer in the scaled frame, with safe fallbacks
    if original_index in X_s.index:
        single_X = X_s.loc[[original_index]]
    else:
        # Fallback by positional index if the labelled index is unavailable
        try:
            pos = X_s.index.get_loc(original_index)
        except Exception:
            pos = int(original_index) if isinstance(original_index, (int, np.integer)) else 0
            pos = max(0, min(pos, len(X_s) - 1))
        single_X = X_s.iloc[[pos]]

    bg = _get_background_sample(X_s)
    try:
        sv = compute_shap_values(arts.models[model_name],
                                  single_X, bg, model_name)
    except Exception as e:
        st.warning(f"Could not compute explanation: {e}")
        return

    # sv is guaranteed 2-D (1, n_features) — take the first (only) row
    shap_row = np.asarray(sv)[0]
    try:
        drivers = top_drivers_for_row(shap_row, arts.feature_names, n=6)
    except Exception as e:
        st.warning(f"Could not derive drivers: {e}")
        return

    # ── Waterfall ────────────────────────────────────────────────────────
    st.markdown("#### Top factors for this customer")
    st.markdown(
        "**How to read this:** Red bars are pushing this customer *toward* "
        "leaving; green bars are helping keep them. The bigger the bar, the "
        "stronger that factor weighed on the prediction for this one customer."
    )
    # FIX BUG-010: per-customer key avoids collision across customer switches
    st.plotly_chart(waterfall_explain(drivers),
                    width="stretch",
                    key=f"explain_waterfall_{original_index}")

    # ── Driver list with plain-English text ──────────────────────────────
    st.markdown("#### What is pushing them toward churn (or keeping them)")
    for _, row in drivers.iterrows():
        arrow = "▲" if row["impact"] > 0 else "▼"
        color_key = "high" if row["impact"] > 0 else "low"
        st.markdown(
            f"""
            <div class="rec-card {color_key}">
                <div class="rec-card-title">
                    <span class="driver-arrow {color_key}">{arrow}</span>
                    {row['feature']}
                </div>
                <p class="rec-card-body">{row['direction']}
                   <span style="opacity:0.7">(impact {row['impact']:+.3f})</span></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    divider()

    # ── Recommendations ──────────────────────────────────────────────────
    st.markdown("#### Recommended retention plays for this customer")
    recs = recommendations_for_customer(band["key"], drivers)
    for r in recs:
        st.markdown(
            f"""
            <div class="rec-card {r['severity']}">
                <div class="rec-card-title">{r['title']}</div>
                <p class="rec-card-body">{r['body']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    divider()

    # ── One-page PDF export for this customer ────────────────────────────
    st.markdown("#### Share this customer's brief")
    st.markdown(
        "Download a one-page PDF you can forward directly to an account "
        "manager or include in a CRM record."
    )
    try:
        from utils.reports import build_customer_pdf
        from datetime import datetime as _dt

        # Resolve expected lifetime range
        avg_tenure = 32.0
        if "tenure" in st.session_state.raw_df.columns:
            try:
                vals = pd.to_numeric(
                    st.session_state.raw_df["tenure"], errors="coerce"
                ).dropna()
                if len(vals) and 1 < vals.mean() < 200:
                    avg_tenure = float(vals.mean())
            except Exception:
                pass
        lt_low, lt_high = estimate_retention_duration(
            float(row_in_pool["churn_probability"]), avg_tenure_months=avg_tenure
        )
        expected_lifetime = f"{lt_low:.0f} to {lt_high:.0f} months"

        # Find a friendly customer ID
        customer_id = "Unknown"
        for c in row_in_pool.index:
            if str(c).lower() in ("customerid", "customer_id", "id"):
                customer_id = str(row_in_pool[c])
                break
        if customer_id == "Unknown":
            customer_id = f"Row {original_index}"

        pdf_bytes = build_customer_pdf(
            customer_id=customer_id,
            churn_probability=float(row_in_pool["churn_probability"]),
            risk_band=band["label"],
            confidence_score=float(confidence_for_probability(
                float(row_in_pool["churn_probability"]))),
            expected_lifetime=expected_lifetime,
            top_drivers=drivers,
            recommendations=recs,
            model_name=model_name,
        )
        today = _dt.now().strftime("%Y-%m-%d")
        st.download_button(
            f"Download brief for {customer_id} (PDF)",
            data=pdf_bytes,
            file_name=f"churniq_customer_{customer_id}_{today}.pdf",
            mime="application/pdf",
            width="content",
            type="primary",
        )
    except Exception as e:
        st.warning(f"Could not generate customer brief: {e}")


# ────────────────────────────────────────────────────────────────────────────
# HELPERS
# ────────────────────────────────────────────────────────────────────────────
def _ensure_shap_global(arts, model_name: str):
    """Compute and cache global SHAP values for the active model."""
    if st.session_state.get("shap_values") is not None:
        return st.session_state.shap_values, st.session_state.shap_background

    with st.spinner("Computing explanations..."):
        X = st.session_state.X
        X_s = pd.DataFrame(arts.scaler.transform(X), columns=X.columns)
        sample = X_s.sample(
            n=min(MAX_SHAP_ROWS, len(X_s)),
            random_state=42,
        )
        bg = X_s.sample(n=min(100, len(X_s)), random_state=0)
        try:
            sv = compute_shap_values(arts.models[model_name], sample, bg,
                                      model_name)
        except Exception as e:
            st.error(f"Could not compute SHAP explanations: {e}")
            return None, None

    st.session_state.shap_values = sv
    st.session_state.shap_background = bg
    return sv, bg


def _get_background_sample(X_s: pd.DataFrame) -> pd.DataFrame:
    """Return the cached background, or a fresh sample."""
    bg = st.session_state.get("shap_background")
    if bg is not None:
        return bg
    return X_s.sample(n=min(100, len(X_s)), random_state=0)


def _find_id_column(df: pd.DataFrame) -> str | None:
    """Pick a friendly ID-looking column to label customers."""
    for c in df.columns:
        lc = c.lower()
        if lc in ("customerid", "customer_id", "id", "user_id"):
            return c
    return None
