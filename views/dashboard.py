"""
ChurnIQ — Dashboard page
========================
A clean executive overview shown after data is uploaded.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from assets.styles import (divider, empty_state, get_theme, insight,
                            page_header)
from config import APP_NAME, APP_TAGLINE, SAMPLE_DATASETS, DATA_DIR
from utils.benchmarks import (INDUSTRY_BENCHMARKS, closest_benchmark,
                               compare_to_benchmark)
from utils.data import (build_schema, data_quality_report, detect_target_column,
                         load_sample_dataset, to_binary_target)
from utils.state import has_data, has_models, reset_pipeline_state
from utils.viz import churn_donut, risk_band_breakdown, risk_distribution


def _load_sample_and_go() -> None:
    """Load the bundled sample dataset and jump to the Upload page so the
    user can confirm the detected target and proceed."""
    name = next(iter(SAMPLE_DATASETS.keys()))
    path = DATA_DIR / SAMPLE_DATASETS[name]
    if not path.exists():
        st.error("Sample dataset file is missing from the data folder.")
        return
    df = load_sample_dataset(str(path))
    detected = detect_target_column(df)
    if detected is None and len(df.columns):
        detected = df.columns[-1]
    st.session_state.raw_df = df
    st.session_state.target_col = detected
    st.session_state.schema = build_schema(df, detected) if detected else {}
    st.session_state.data_quality = (
        data_quality_report(df, detected) if detected else None
    )
    st.session_state.data_signature = f"Sample: {name}::{df.shape}"
    reset_pipeline_state()
    st.session_state.active_page = "upload"
    st.rerun()


def render() -> None:
    page_header(
        "Dashboard",
        "Your customer-retention command center, at a glance.",
    )

    # ── no data yet → welcome screen ─────────────────────────────────────
    if not has_data():
        _render_welcome()
        return

    df = st.session_state.raw_df
    target = st.session_state.target_col
    binary = to_binary_target(df[target])
    churn_rate = float(binary.mean())
    n_customers = len(df)

    # ── KPI row ──────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Customers", f"{n_customers:,}")
    c2.metric("Churn Rate",      f"{churn_rate * 100:.1f}%")
    c3.metric("Stayed",          f"{(binary == 0).sum():,}")
    c4.metric("Already Left",    f"{(binary == 1).sum():,}")

    st.markdown("")

    # ── Industry benchmark ───────────────────────────────────────────────
    _render_industry_benchmark(churn_rate)

    st.markdown("")

    # ── Quick visuals ────────────────────────────────────────────────────
    left, right = st.columns([1, 1])
    with left:
        st.markdown("#### Customer outcome breakdown")
        # FIX BUG-006: unique key (same donut also rendered on Analytics page)
        st.plotly_chart(churn_donut(churn_rate), width="stretch",
                        key="dashboard_donut")
        insight(
            f"<strong>{churn_rate*100:.1f}%</strong> of customers in this "
            f"dataset have already churned. That is {(binary==1).sum():,} "
            f"out of {n_customers:,} people."
        )

    with right:
        st.markdown("#### Risk forecast across your base")
        if has_models() and st.session_state.predictions_df is not None:
            preds = st.session_state.predictions_df
            counts = preds["risk_band"].value_counts().to_dict()
            ordered = {b: counts.get(b, 0)
                       for b in ("Low Risk", "Medium Risk", "High Risk")}
            # FIX BUG-007: unique key for risk-band breakdown chart
            st.plotly_chart(risk_band_breakdown(ordered),
                            width="stretch", key="dashboard_risk_band")
            high = ordered.get("High Risk", 0)
            insight(
                f"<strong>{high:,} customers</strong> are predicted to be at "
                f"high risk of leaving. Prioritize outreach to this segment."
            )
        else:
            empty_state(
                "Train a model to unlock predictions",
                "Once you train a model on this dataset, you will see live "
                "risk-band breakdowns and forecasts here.",
            )

    divider()

    # ── Next steps panel ─────────────────────────────────────────────────
    st.markdown("#### What to do next")
    steps = _next_steps_for_state()
    cols = st.columns(len(steps))
    for col, (title, body) in zip(cols, steps):
        col.markdown(
            f"""
            <div class="card card-tight" style="height:100%">
                <div class="card-title">{title}</div>
                <p class="card-sub">{body}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── If models trained, show distribution preview ─────────────────────
    if has_models() and st.session_state.predictions_df is not None:
        divider()
        st.markdown("#### How risk is spread across customers")
        probs = st.session_state.predictions_df["churn_probability"].values
        # FIX BUG-008: unique key for risk distribution chart
        st.plotly_chart(risk_distribution(probs), width="stretch",
                        key="dashboard_risk_dist")


# ────────────────────────────────────────────────────────────────────────────
# WELCOME (no data yet)
# ────────────────────────────────────────────────────────────────────────────
def _render_welcome() -> None:
    t = get_theme()

    st.markdown(
        f"""
        <div class="card welcome-hero" style="padding:1.8rem 2rem; text-align:center;
             background: linear-gradient(135deg, {t['brand']}10 0%, {t['accent']}10 100%);
             border:1px solid {t['border']};">
            <div class="welcome-eyebrow">AI Customer Retention Platform</div>
            <h2 style="margin:0.4rem 0 0.3rem 0">Welcome to {APP_NAME}</h2>
            <p class="card-sub" style="max-width:540px; margin:0.4rem auto 0;">
              {APP_TAGLINE} Upload your customer data to begin instant churn
              analysis. No coding or machine-learning knowledge required.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Primary CTAs right under the hero so a first-time user has a clear path
    st.markdown("")
    cta1, cta2, _ = st.columns([1.2, 1.2, 2])
    with cta1:
        if st.button("Try the sample dataset", type="primary", width="stretch"):
            _load_sample_and_go()
    with cta2:
        if st.button("Upload my own data", width="stretch"):
            st.session_state.active_page = "upload"
            st.rerun()

    st.markdown("")
    st.markdown("#### What ChurnIQ does for you")
    items = [
        ("Predicts who is leaving",
         "Identifies customers most likely to churn next."),
        ("Forecasts customer lifetime",
         "Estimates how long each customer will stay active."),
        ("Explains the why",
         "Plain-language reasons behind every prediction."),
        ("Recommends actions",
         "Concrete retention plays tailored to each customer."),
    ]
    cols = st.columns(4)
    for col, (title, body) in zip(cols, items):
        col.markdown(
            f"""
            <div class="card card-tight" style="height:100%">
                <div class="card-title">{title}</div>
                <p class="card-sub">{body}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    divider()
    st.markdown("#### Get started")
    st.markdown(
        "Head over to the **Upload Data** page to upload your customer "
        "CSV or Excel file, or try the bundled Telco sample dataset."
    )
    if st.button("Go to Upload Data", width="content"):
        st.session_state.active_page = "upload"
        st.rerun()


# ────────────────────────────────────────────────────────────────────────────
# NEXT STEPS LOGIC
# ────────────────────────────────────────────────────────────────────────────
def _next_steps_for_state() -> list[tuple[str, str]]:
    items = []
    if not has_models():
        items.append(("Explore your data",
                      "Look at distributions and patterns first."))
        items.append(("Train a model",
                      "Compare three models in under a minute."))
    else:
        items.append(("View churn predictions",
                      "See risk-scored customers in one place."))
        items.append(("Understand the why",
                      "SHAP-powered explanations per customer."))
        items.append(("Download a report",
                      "PDF and CSV exports ready for your team."))
    return items


# ────────────────────────────────────────────────────────────────────────────
# INDUSTRY BENCHMARK
# ────────────────────────────────────────────────────────────────────────────
def _render_industry_benchmark(churn_rate: float) -> None:
    """Show how the customer's churn rate compares to industry norms."""
    t = get_theme()

    # Industry selector lives in session state so it persists across page switches
    if "benchmark_industry" not in st.session_state:
        st.session_state.benchmark_industry = "Telecom & ISP"

    options = [b.industry for b in INDUSTRY_BENCHMARKS]
    cols = st.columns([3, 2])
    with cols[0]:
        st.markdown("#### How you compare to your industry")
    with cols[1]:
        chosen = st.selectbox(
            "Industry",
            options=options,
            index=options.index(st.session_state.benchmark_industry)
                  if st.session_state.benchmark_industry in options else 0,
            label_visibility="collapsed",
        )
    st.session_state.benchmark_industry = chosen

    bm = closest_benchmark(chosen)
    cmp = compare_to_benchmark(churn_rate * 100, bm)

    # Map status to a colour key on our existing risk palette
    color_key = {
        "below":  "risk_low",
        "within": "brand",
        "above":  "risk_high",
    }[cmp["status"]]
    color = t[color_key]

    rng_min, rng_max = bm.typical_min, bm.typical_max
    your_pct = churn_rate * 100

    # Build a horizontal range visual via HTML / CSS
    bar_min, bar_max = 0, max(60, rng_max + 10, your_pct + 5)
    band_left  = (rng_min / bar_max) * 100
    band_width = ((rng_max - rng_min) / bar_max) * 100
    marker_pos = min(99, (your_pct / bar_max) * 100)

    st.markdown(
        f"""
<div class="card" style="padding:1.2rem 1.4rem">
  <div style="display:flex; align-items:center; gap:0.7rem; margin-bottom:0.6rem">
    <div style="display:inline-block; padding:0.25rem 0.7rem; border-radius:999px;
                background:{color}22; color:{color}; font-size:0.72rem;
                font-weight:700; letter-spacing:0.06em; text-transform:uppercase">
      {cmp['headline']}
    </div>
    <div style="color:{t['text_muted']}; font-size:0.85rem">{bm.industry}</div>
  </div>
  <p style="color:{t['text']}; font-size:0.95rem; margin:0 0 1rem 0; line-height:1.55">
    {cmp['detail']}
  </p>
  <div style="position:relative; height:30px; background:{t['border']};
              border-radius:6px; overflow:visible">
    <div style="position:absolute; left:{band_left}%; width:{band_width}%;
                top:0; bottom:0; background:{t['brand']}30;
                border-left:2px dashed {t['brand']}80;
                border-right:2px dashed {t['brand']}80"></div>
    <div style="position:absolute; left:{marker_pos}%; top:-4px; bottom:-4px;
                width:3px; background:{color};
                box-shadow: 0 0 6px {color}80; border-radius:2px"></div>
    <div style="position:absolute; left:{marker_pos}%; transform:translate(-50%, calc(100% + 6px));
                background:{color}; color:white; padding:2px 8px;
                border-radius:4px; font-size:0.74rem; font-weight:600;
                white-space:nowrap; bottom:0">
      Your rate {your_pct:.1f}%
    </div>
  </div>
  <div style="display:flex; justify-content:space-between; margin-top:2rem;
              color:{t['text_dim']}; font-size:0.74rem">
    <span>0%</span>
    <span style="color:{t['brand']}">
      Industry typical: {rng_min:.0f}–{rng_max:.0f}%
    </span>
    <span>{bar_max:.0f}%</span>
  </div>
  <div style="margin-top:0.8rem; color:{t['text_dim']}; font-size:0.78rem;
              font-style:italic">{bm.notes}</div>
</div>
        """,
        unsafe_allow_html=True,
    )
