"""
ChurnIQ — Churn Predictions page
=================================
- Train and compare models
- View per-customer risk scores
- Predict for a manually-entered customer
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from assets.styles import (confidence_pill, divider, empty_state, insight,
                            page_header, risk_badge)
from config import MODEL_REGISTRY, risk_band
from utils.actions import attach_status_column, status_counts
from utils.data import encode_single_record, preprocess
from utils.models import (confidence_for_probability, predict_for_all,
                          roc_points, train_pipeline)
from utils.state import has_data, has_models
from utils.viz import (confusion_heatmap, metric_comparison, risk_distribution,
                       roc_curves)


def render() -> None:
    page_header(
        "Churn Predictions",
        "Train models, compare performance, and score every customer.",
    )

    if not has_data():
        empty_state(
            "Upload data first",
            "Once you upload a customer dataset, you will be able to train "
            "models and generate churn predictions here.",
        )
        return

    tab_train, tab_results, tab_browser, tab_manual = st.tabs(
        ["Train models", "Performance", "Customer risk list",
         "Single customer"]
    )

    with tab_train:
        _render_training_tab()

    with tab_results:
        _render_results_tab()

    with tab_browser:
        _render_browser_tab()

    with tab_manual:
        _render_manual_tab()


# ────────────────────────────────────────────────────────────────────────────
# TRAINING TAB
# ────────────────────────────────────────────────────────────────────────────
def _render_training_tab() -> None:
    st.markdown("#### Step 1 — Choose models to train")
    all_models = list(MODEL_REGISTRY.keys())
    selected = st.multiselect(
        "Pick one or more models",
        all_models,
        default=all_models,
        help="ChurnIQ will train each model and automatically pick the best.",
    )

    with st.expander("How do the models compare?"):
        for name, meta in MODEL_REGISTRY.items():
            st.markdown(
                f"**{name}** — {meta['description']} "
                f"<br><span class='muted-note'>"
                f"Training speed: {meta['training_speed']} · "
                f"Best for: {meta['best_for']}</span>",
                unsafe_allow_html=True,
            )

    balance = st.checkbox(
        "Rebalance customer groups automatically",
        value=True,
        help=(
            "If your churn rate is very imbalanced, ChurnIQ creates a more "
            "balanced view so the model learns from both groups equally."
        ),
    )

    st.markdown("#### Step 2 — Train")
    if not selected:
        st.warning("Select at least one model.")
        return

    if st.button("Train models now", type="primary"):
        _run_training(selected, balance)


def _run_training(selected: list[str], balance: bool) -> None:
    df = st.session_state.raw_df
    target = st.session_state.target_col
    schema = st.session_state.schema or {}

    with st.spinner("Preparing your data..."):
        X, y, _ = preprocess(df, target, keep_cols=tuple(schema.keys()))
        st.session_state.X, st.session_state.y = X, y

    progress = st.progress(0.0, text="Initializing training...")
    msg_box = st.empty()

    def _cb(p, msg):
        progress.progress(min(0.99, p), text=msg)
        msg_box.markdown(f"<span class='muted-note'>{msg}</span>",
                          unsafe_allow_html=True)

    artifacts = train_pipeline(X, y, selected, balance=balance, progress_cb=_cb)
    progress.progress(1.0, text="Complete.")
    msg_box.empty()

    # generate predictions for the entire dataset
    best_model = artifacts.models[artifacts.best_model_name]
    full_probs = predict_for_all(best_model, artifacts.scaler, X)

    pred_df = df.copy().reset_index(drop=True)
    pred_df["churn_probability"] = np.round(full_probs, 4)
    pred_df["risk_band"] = pred_df["churn_probability"].apply(
        lambda p: risk_band(p)["label"]
    )

    st.session_state.artifacts = artifacts
    st.session_state.active_model_name = artifacts.best_model_name
    st.session_state.predictions_df = pred_df
    # Invalidate any previously-prepared PDF so it regenerates from fresh data
    st.session_state.pdf_ready = False
    st.session_state.pdf_bytes = None

    # Auto-save a snapshot so users build a comparison history without thinking
    # about it. The What Changed page picks these up automatically.
    try:
        from datetime import datetime as _dt
        from utils.snapshots import Snapshot, save_snapshot
        auto_label = (
            f"Auto: {_dt.now().strftime('%b %d, %H:%M')} "
            f"({artifacts.best_model_name})"
        )
        save_snapshot(Snapshot.from_predictions(
            pred_df, artifacts.best_model_name, label=auto_label,
        ))
    except Exception:
        # never block training on snapshot failures
        pass

    st.success(
        f"Training complete in {artifacts.training_time:.1f}s. "
        f"Best model: **{artifacts.best_model_name}** "
        f"(AUC {artifacts.metrics[artifacts.best_model_name]['auc']:.3f}). "
        f"A snapshot of these predictions was saved automatically — "
        f"compare runs on the What Changed page."
    )

    if artifacts.used_smote:
        insight(
            "Customer groups were uneven, so ChurnIQ automatically "
            "rebalanced them using SMOTE for fairer learning."
        )


# ────────────────────────────────────────────────────────────────────────────
# RESULTS / PERFORMANCE TAB
# ────────────────────────────────────────────────────────────────────────────
def _render_results_tab() -> None:
    if not has_models():
        empty_state(
            "No models trained yet",
            "Train a model in the 'Train models' tab to see performance "
            "metrics and accuracy comparisons here.",
        )
        return

    arts = st.session_state.artifacts
    best_name = arts.best_model_name

    # ── Friendly summary ─────────────────────────────────────────────────
    best = arts.metrics[best_name]
    caught_pct   = int(best['recall']    * 100)
    accurate_pct = int(best['precision'] * 100)
    overall_pct  = int(best['accuracy']  * 100)
    auc_pct      = int(best['auc']       * 100)
    insight(
        f"Your best model is <strong>{best_name}</strong>. "
        f"It catches <strong>{caught_pct}%</strong> of customers who are actually "
        f"going to leave, and <strong>{accurate_pct}%</strong> of its high-risk "
        f"flags turn out to be correct."
    )

    # ── Plain-English metric table ────────────────────────────────────────
    rows = []
    for name, m in arts.metrics.items():
        rows.append({
            "Model": name,
            "Churners caught":      f"{int(m['recall']*100)}%",
            "Flags that are right": f"{int(m['precision']*100)}%",
            "Overall accuracy":     f"{int(m['accuracy']*100)}%",
            "Balance score":        f"{int(m['f1']*100)}%",
            "Confidence score":     f"{int(m['auc']*100)}%",
            "Best": "Yes" if name == best_name else "",
        })
    st.markdown("#### Side-by-side performance")
    with st.expander("What do these columns mean?"):
        st.markdown(
            "**Churners caught** — out of all customers who actually left, "
            "what percentage did the model flag in advance?  \n"
            "**Flags that are right** — of all customers the model labelled high-risk, "
            "what percentage really did churn?  \n"
            "**Overall accuracy** — percentage of all customers (churn + non-churn) "
            "correctly classified.  \n"
            "**Balance score** — a single number that balances the two goals: catching "
            "churners and avoiding false alarms. Higher is better.  \n"
            "**Confidence score** — how well the model separates churners from loyal "
            "customers overall. 100% = perfect, 50% = random guessing."
        )
    st.dataframe(pd.DataFrame(rows), width="stretch",
                 hide_index=True, height=180)

    # ── Active model picker ──────────────────────────────────────────────
    active = st.selectbox(
        "Active model for predictions",
        list(arts.models.keys()),
        index=list(arts.models.keys()).index(
            st.session_state.active_model_name or best_name
        ),
        help="Predictions on the other tabs will use this model.",
    )
    if active != st.session_state.active_model_name:
        st.session_state.active_model_name = active
        # Regenerate predictions for the new active model
        model = arts.models[active]
        X = st.session_state.X
        probs = predict_for_all(model, arts.scaler, X)
        df = st.session_state.raw_df.copy().reset_index(drop=True)
        df["churn_probability"] = np.round(probs, 4)
        df["risk_band"] = df["churn_probability"].apply(
            lambda p: risk_band(p)["label"]
        )
        st.session_state.predictions_df = df
        # Invalidate cached SHAP
        st.session_state.shap_values = None
        st.session_state.shap_background = None
        st.rerun()

    divider()

    # ── ROC + bar comparison ─────────────────────────────────────────────
    left, right = st.columns(2)
    with left:
        roc_data = {}
        for name, m in arts.metrics.items():
            fpr, tpr, auc = roc_points(arts.y_test, m["y_proba"])
            roc_data[name] = {"fpr": fpr, "tpr": tpr, "auc": auc}
        # FIX BUG-011: unique key for ROC curves chart
        st.plotly_chart(roc_curves(roc_data), width="stretch",
                        key="predictions_roc")

    with right:
        bar_rows = []
        for name, m in arts.metrics.items():
            for metric_key, label in [("accuracy", "Accuracy"),
                                       ("precision", "Precision"),
                                       ("recall", "Recall"),
                                       ("f1", "F1")]:
                bar_rows.append({"Model": name, "Metric": label,
                                 "Score": m[metric_key]})
        # FIX BUG-012: unique key for metric comparison chart
        st.plotly_chart(metric_comparison(pd.DataFrame(bar_rows)),
                        width="stretch", key="predictions_metric_compare")

    # ── Confusion matrix for active ──────────────────────────────────────
    from sklearn.metrics import confusion_matrix
    m = arts.metrics[active]
    cm = confusion_matrix(arts.y_test, m["y_pred"])
    # FIX BUG-013: per-model key for the confusion matrix
    st.plotly_chart(confusion_heatmap(cm, active), width="stretch",
                    key=f"predictions_confusion_{active}")


# ────────────────────────────────────────────────────────────────────────────
# CUSTOMER LIST TAB
# ────────────────────────────────────────────────────────────────────────────
def _render_browser_tab() -> None:
    if not has_models() or st.session_state.predictions_df is None:
        empty_state(
            "No predictions yet",
            "Train a model first. Once trained, you will be able to browse "
            "every customer with their risk score and category here.",
        )
        return

    df = st.session_state.predictions_df.copy()

    # ── Filters ──────────────────────────────────────────────────────────
    fcol1, fcol2 = st.columns([1, 2])
    with fcol1:
        risk_filter = st.multiselect(
            "Filter by risk band",
            options=["High Risk", "Medium Risk", "Low Risk"],
            default=["High Risk", "Medium Risk", "Low Risk"],
        )
    with fcol2:
        search = st.text_input("Search across customer data", "")

    filtered = df[df["risk_band"].isin(risk_filter)]
    if search:
        mask = pd.Series([False] * len(filtered), index=filtered.index)
        for col in filtered.columns:
            mask = mask | filtered[col].astype(str).str.contains(
                search, case=False, na=False
            )
        filtered = filtered[mask]

    # ── KPI strip ────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Matching customers", f"{len(filtered):,}")
    c2.metric("High risk",   f"{(filtered['risk_band']=='High Risk').sum():,}")
    c3.metric("Medium risk", f"{(filtered['risk_band']=='Medium Risk').sum():,}")
    c4.metric("Low risk",    f"{(filtered['risk_band']=='Low Risk').sum():,}")

    # ── Follow-up status summary ─────────────────────────────────────────
    counts = status_counts()
    actioned = counts["Contacted"] + counts["Saved"] + counts["Lost"]
    if actioned > 0:
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Contacted", f"{counts['Contacted']:,}")
        s2.metric("Saved",     f"{counts['Saved']:,}")
        s3.metric("Lost",      f"{counts['Lost']:,}")
        s4.metric("Still open", f"{len(filtered) - actioned:,}",
                  help="Set a customer's follow-up status on the Explainable AI page.")
    else:
        insight(
            "Tip: open any customer on the <strong>Explainable AI</strong> page "
            "to mark them as Contacted, Saved, or Lost. Their status will appear "
            "here and in your exported session."
        )

    st.markdown("#### Customers, sorted by risk")
    sort_col = "churn_probability"
    show = attach_status_column(filtered.sort_values(sort_col, ascending=False))

    # Pretty-format probability and add confidence
    display = show.copy()
    probs_pct = (display["churn_probability"] * 100).round(1)
    display["Churn risk"] = probs_pct.astype(str) + "%"
    conf_scores = confidence_for_probability(display["churn_probability"].values)

    def _conf_label_table(s):
        if s >= 85:   return f"High  ({s:.0f})"
        if s >= 70:   return f"Medium  ({s:.0f})"
        return            f"Exploratory  ({s:.0f})"

    display["Confidence"] = [_conf_label_table(s) for s in conf_scores]
    display = display.drop(columns=["churn_probability"])

    # Move risk + status columns to the front
    risk_cols = ["risk_band", "Churn risk", "Confidence", "Status"]
    other = [c for c in display.columns if c not in risk_cols]
    display = display[risk_cols + other]
    display = display.rename(columns={"risk_band": "Risk band"})

    st.dataframe(display, width="stretch", height=460, hide_index=True)


# ────────────────────────────────────────────────────────────────────────────
# MANUAL SINGLE-CUSTOMER PREDICTION
# ────────────────────────────────────────────────────────────────────────────
def _render_manual_tab() -> None:
    if not has_models():
        empty_state(
            "Train a model first",
            "After training, you will be able to enter a custom customer "
            "profile here and instantly see their churn risk.",
        )
        return

    schema = st.session_state.schema or {}
    arts = st.session_state.artifacts
    name = st.session_state.active_model_name

    st.markdown(
        "Use this tool to predict the churn risk for a hypothetical customer. "
        "Open the form below, fill in their profile, and ChurnIQ will score them."
    )

    # ── Gate the form behind a button to keep the page light ─────────────
    if "show_manual_form" not in st.session_state:
        st.session_state.show_manual_form = False

    if not st.session_state.show_manual_form:
        c1, c2 = st.columns([1, 3])
        with c1:
            if st.button("Open customer profile form", type="primary",
                         width="stretch"):
                st.session_state.show_manual_form = True
                st.rerun()
        with c2:
            st.caption(
                "Hidden by default to keep this page fast. Click to load the "
                "form with your dataset's columns and average values pre-filled."
            )
        return

    # Form is opened — add a "Close" affordance
    cclose, _ = st.columns([1, 5])
    with cclose:
        if st.button("Close form"):
            st.session_state.show_manual_form = False
            st.rerun()

    record: dict = {}

    # ── Group columns into named sections heuristically ───────────────────
    sections = _group_schema_columns(schema)

    for section_name, section_cols in sections.items():
        if not section_cols:
            continue
        st.markdown(f"##### {section_name}")
        # render section's columns in a 3-column grid
        for i in range(0, len(section_cols), 3):
            row = st.columns(3)
            for col, name_ in zip(row, section_cols[i:i + 3]):
                meta = schema[name_]
                with col:
                    if meta["type"] == "numerical":
                        record[name_] = st.number_input(
                            name_,
                            min_value=float(meta["min"]),
                            max_value=float(meta["max"]),
                            value=float(meta["median"]),
                            key=f"manual_num_{name_}",
                        )
                    else:
                        record[name_] = st.selectbox(
                            name_, options=meta["values"],
                            index=meta["values"].index(meta["mode"])
                                  if meta["mode"] in meta["values"] else 0,
                            key=f"manual_sel_{name_}",
                        )
        st.markdown("")

    st.markdown("")
    if st.button("Predict churn risk", type="primary"):
        X_single = encode_single_record(record, schema, arts.feature_names)
        prob = predict_for_all(arts.models[name], arts.scaler, X_single)[0]
        band = risk_band(float(prob))
        conf = confidence_for_probability(float(prob))

        st.markdown("#### Result")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Churn probability", f"{prob*100:.1f}%")
        with c2:
            st.markdown(
                f"<div class='field-label'>Risk classification</div>"
                f"<div style='padding-top:0.5rem'>"
                f"{risk_badge(band['label'], band['key'])}</div>",
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                f"<div class='field-label'>Prediction confidence</div>"
                f"<div style='padding-top:0.5rem'>{confidence_pill(float(conf))}</div>"
                f"<div class='field-hint'>"
                f"'Exploratory' predictions should be verified manually.</div>",
                unsafe_allow_html=True,
            )

        if band["key"] == "high":
            insight("This customer is at <strong>high risk</strong> of "
                    "leaving. Visit the Explainable AI page to see exactly "
                    "why and what to do about it.")
        elif band["key"] == "medium":
            insight("This customer is on the fence. Targeted engagement "
                    "now can swing them toward retention.")
        else:
            insight("This customer looks healthy. Consider upsell or "
                    "referral opportunities.")


# ────────────────────────────────────────────────────────────────────────────
# SCHEMA GROUPING (Single Customer form)
# ────────────────────────────────────────────────────────────────────────────
def _group_schema_columns(schema: dict) -> dict[str, list[str]]:
    """Bucket schema columns into business-friendly sections by name pattern.

    Falls back to "Other attributes" for anything that does not match a known
    pattern, so unfamiliar datasets still render gracefully.
    """
    profile_hints  = ("gender", "age", "senior", "partner", "dependents",
                      "marital", "income", "tenure", "customer")
    services_hints = ("service", "phone", "internet", "stream", "online",
                      "tech", "device", "protection", "backup", "security",
                      "lines")
    billing_hints  = ("contract", "billing", "payment", "charge", "price",
                      "fee", "method")

    profile, services, billing, other = [], [], [], []
    for col in schema.keys():
        c = col.lower()
        if any(h in c for h in services_hints):
            services.append(col)
        elif any(h in c for h in billing_hints):
            billing.append(col)
        elif any(h in c for h in profile_hints):
            profile.append(col)
        else:
            other.append(col)

    sections = {
        "Customer profile":   profile,
        "Services subscribed": services,
        "Billing & payment":   billing,
    }
    if other:
        sections["Other attributes"] = other
    # remove empty sections so we do not render bare headers
    return {k: v for k, v in sections.items() if v}
