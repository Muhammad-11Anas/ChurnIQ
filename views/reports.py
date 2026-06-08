"""
ChurnIQ — Reports page
=======================
Download churn predictions, risk summaries, and a polished PDF report.
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from assets.styles import divider, empty_state, insight, page_header
from utils.models import global_feature_importance
from utils.reports import build_pdf_report, predictions_to_csv
from utils.state import has_models


def render() -> None:
    page_header(
        "Reports",
        "Download polished summaries to share with your team.",
    )

    if not has_models() or st.session_state.predictions_df is None:
        empty_state(
            "Train a model first",
            "Once you have churn predictions, you can export them as CSV "
            "or generate a professional PDF report for your team.",
        )
        return

    preds = st.session_state.predictions_df
    arts = st.session_state.artifacts
    model_name = st.session_state.active_model_name

    # ── KPI summary ──────────────────────────────────────────────────────
    counts = preds["risk_band"].value_counts().to_dict()
    high = counts.get("High Risk", 0)
    med  = counts.get("Medium Risk", 0)
    low  = counts.get("Low Risk", 0)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total customers", f"{len(preds):,}")
    c2.metric("High risk",   f"{high:,}")
    c3.metric("Medium risk", f"{med:,}")
    c4.metric("Low risk",    f"{low:,}")

    insight(
        f"<strong>{high:,}</strong> customers are at high risk of churning. "
        f"This report contains the data and explanations you need to act."
    )

    st.caption(
        "How downloads work: click a button below to prepare the file, then "
        "your browser will save it to your usual Downloads folder. Nothing "
        "downloads automatically — you are always in control."
    )

    divider()

    # ── Downloads ────────────────────────────────────────────────────────
    st.markdown("#### Choose a download")
    today = datetime.now().strftime("%Y-%m-%d")
    high_risk_df = preds[preds["risk_band"] == "High Risk"]\
                      .sort_values("churn_probability", ascending=False)

    col1, col2, col3 = st.columns(3)

    # CSV: full predictions
    with col1:
        st.markdown(
            "<div class='card card-tight'>"
            "<div class='card-title'>Full predictions (CSV)</div>"
            "<p class='card-sub'>Every customer with their risk score and "
            "band. Open in Excel, Google Sheets, or your CRM.</p></div>",
            unsafe_allow_html=True,
        )
        st.download_button(
            "Download CSV",
            data=predictions_to_csv(preds),
            file_name=f"churniq_predictions_{today}.csv",
            mime="text/csv",
            width="stretch",
            key="dl_full_csv",
        )

    # CSV: high-risk only
    with col2:
        st.markdown(
            "<div class='card card-tight'>"
            "<div class='card-title'>High-risk customers (CSV)</div>"
            "<p class='card-sub'>Just the customers your team should "
            "contact first. Sorted by churn probability.</p></div>",
            unsafe_allow_html=True,
        )
        if len(high_risk_df) > 0:
            st.download_button(
                "Download CSV",
                data=predictions_to_csv(high_risk_df),
                file_name=f"churniq_high_risk_{today}.csv",
                mime="text/csv",
                width="stretch",
                key="dl_high_csv",
            )
        else:
            st.info("No high-risk customers found.")

    # PDF report — TWO-STEP so it never auto-generates or re-pops on rerun.
    with col3:
        st.markdown(
            "<div class='card card-tight'>"
            "<div class='card-title'>Executive PDF report</div>"
            "<p class='card-sub'>A polished summary with KPIs, top "
            "drivers, and a high-risk customer list.</p></div>",
            unsafe_allow_html=True,
        )
        if not st.session_state.get("pdf_ready"):
            if st.button("Prepare PDF report", width="stretch",
                          key="prep_pdf"):
                try:
                    st.session_state.pdf_bytes = _build_pdf(preds, arts, model_name)
                    st.session_state.pdf_ready = True
                    st.rerun()
                except Exception as e:
                    st.warning(f"PDF could not be generated ({e}). "
                               f"Use the CSV download instead.")
        else:
            st.download_button(
                "Download PDF",
                data=st.session_state.pdf_bytes,
                file_name=f"churniq_report_{today}.pdf",
                mime="application/pdf",
                width="stretch",
                key="dl_pdf",
            )
            st.caption("Saved to your Downloads folder when you click.")

    divider()

    st.markdown("#### Preview — top high-risk customers")
    if len(high_risk_df) == 0:
        st.info("No high-risk customers in this dataset.")
    else:
        st.dataframe(
            high_risk_df.head(15),
            width="stretch", height=480, hide_index=True,
        )


# ────────────────────────────────────────────────────────────────────────────
# PDF BUILDER
# ────────────────────────────────────────────────────────────────────────────
def _build_pdf(preds: pd.DataFrame, arts, model_name: str) -> bytes:
    counts = preds["risk_band"].value_counts().to_dict()
    risk_counts = {b: counts.get(b, 0)
                   for b in ("High Risk", "Medium Risk", "Low Risk")}

    kpis = {
        "Total customers":   f"{len(preds):,}",
        "Average risk":      f"{preds['churn_probability'].mean()*100:.1f}%",
        "High-risk count":   f"{risk_counts['High Risk']:,}",
        "Medium-risk count": f"{risk_counts['Medium Risk']:,}",
        "Low-risk count":    f"{risk_counts['Low Risk']:,}",
        "Active model":      model_name,
        "Model AUC":         f"{arts.metrics[model_name]['auc']:.3f}",
    }

    # Top drivers from cached SHAP, if available
    sv = st.session_state.get("shap_values")
    top_drivers = None
    if sv is not None:
        top_drivers = global_feature_importance(sv, arts.feature_names, n=10)

    high_risk_sample = preds[preds["risk_band"] == "High Risk"]\
                          .sort_values("churn_probability", ascending=False)
    return build_pdf_report(
        kpis=kpis,
        risk_counts=risk_counts,
        top_drivers=top_drivers,
        high_risk_sample=high_risk_sample,
        model_name=model_name,
    )
