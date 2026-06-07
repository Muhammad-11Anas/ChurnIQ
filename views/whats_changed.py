"""
ChurnIQ — What Changed page
============================
Compare two prediction snapshots to surface customers who moved between
risk bands. Designed for monthly recurring use.

Workflow:
1. Train model and get predictions (Predictions page)
2. Click "Save snapshot" on this page
3. Upload new data later and re-train
4. Come back and the page compares current predictions to the saved snapshot
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from assets.styles import (divider, empty_state, get_theme, insight,
                            page_header)
from utils.snapshots import (Snapshot, clear_snapshots, delete_snapshot,
                              diff_snapshots, list_snapshots, save_snapshot)
from utils.state import has_models


def render() -> None:
    page_header(
        "What changed?",
        "Track how your customer risk profile shifts over time.",
    )

    if not has_models() or st.session_state.predictions_df is None:
        empty_state(
            "Train a model first",
            "Generate predictions on the Churn Predictions page. Then come "
            "back here to save a snapshot and compare against future runs.",
        )
        return

    snaps = list_snapshots()

    # ── Save snapshot strip ──────────────────────────────────────────────
    _render_save_panel(snaps)

    if len(snaps) < 2:
        st.markdown("")
        empty_state(
            "Save at least two snapshots to compare",
            "Take a snapshot today, run predictions again next week or next "
            "month after fresh data has been uploaded, then return here to "
            "see exactly which customers moved into a higher-risk band.",
        )
        return

    divider()

    # ── Pick two snapshots to diff ───────────────────────────────────────
    st.markdown("#### Compare two snapshots")
    options = [(i, s) for i, s in enumerate(snaps)]
    labels = [f"{s.label}  ({s.n_rows:,} customers, "
              f"{s.churn_rate*100:.1f}% churn)" for _, s in options]

    cols = st.columns(2)
    with cols[0]:
        prev_idx = st.selectbox(
            "Previous snapshot",
            options=list(range(len(options))),
            format_func=lambda i: labels[i],
            index=0,
        )
    with cols[1]:
        curr_idx = st.selectbox(
            "Current snapshot",
            options=list(range(len(options))),
            format_func=lambda i: labels[i],
            index=len(options) - 1,
        )

    if prev_idx == curr_idx:
        st.warning("Choose two different snapshots to compare.")
        return

    prev = snaps[prev_idx]
    curr = snaps[curr_idx]
    result = diff_snapshots(prev, curr)
    summary = result["summary"]

    divider()

    # ── Headline summary ─────────────────────────────────────────────────
    st.markdown(f"#### From {prev.label} to {curr.label}")

    c1, c2, c3, c4 = st.columns(4)
    rate_delta = summary["rate_delta_pp"]
    direction = "" if abs(rate_delta) < 0.05 else \
                ("up " if rate_delta > 0 else "down ")
    c1.metric("Avg churn risk",
              f"{curr.churn_rate*100:.1f}%",
              delta=f"{direction}{abs(rate_delta):.1f} pp",
              delta_color="inverse")
    c2.metric("Customers worsened",
              f"{summary['n_worsened']:,}",
              help="Customers who moved to a higher-risk band.",
              delta_color="inverse")
    c3.metric("Customers improved",
              f"{summary['n_improved']:,}",
              help="Customers who moved to a lower-risk band.")
    c4.metric("New customers",
              f"{summary['n_new']:,}",
              help="Customers present in the current snapshot but not the previous one.")

    # Headline insight
    if summary["n_worsened"] > 0:
        insight(
            f"<strong>{summary['n_worsened']:,} customers</strong> moved to a "
            f"higher-risk band since the previous snapshot. "
            f"<strong>{summary['n_improved']:,}</strong> improved. "
            f"Act on the worsened list below first."
        )
    else:
        insight(
            f"Good news. No customers worsened between snapshots, and "
            f"<strong>{summary['n_improved']:,}</strong> improved."
        )

    divider()

    # ── Worsened customers (top focus) ───────────────────────────────────
    st.markdown("#### Customers needing immediate attention")
    st.caption("Customers who moved into a higher-risk band since the previous snapshot.")

    if result["worsened"].empty:
        st.success("No customers worsened. Keep doing what you are doing.")
    else:
        _render_movement_table(result["worsened"].head(50))

    # ── Improved customers ───────────────────────────────────────────────
    if not result["improved"].empty:
        with st.expander(
            f"Customers who improved ({len(result['improved'])})", expanded=False
        ):
            _render_movement_table(result["improved"].head(50))

    # ── New / Lost ───────────────────────────────────────────────────────
    cols = st.columns(2)
    with cols[0]:
        with st.expander(
            f"New customers in the current snapshot ({summary['n_new']})",
            expanded=False,
        ):
            if result["new"]:
                st.dataframe(
                    pd.DataFrame({"Customer": result["new"]}),
                    width="stretch", height=200, hide_index=True,
                )
            else:
                st.info("No new customers.")
    with cols[1]:
        with st.expander(
            f"Customers no longer in your data ({summary['n_lost']})",
            expanded=False,
        ):
            if result["lost"]:
                st.dataframe(
                    pd.DataFrame({"Customer": result["lost"]}),
                    width="stretch", height=200, hide_index=True,
                )
            else:
                st.info("No customers are missing from the current snapshot.")


# ────────────────────────────────────────────────────────────────────────────
# SAVE PANEL
# ────────────────────────────────────────────────────────────────────────────
def _render_save_panel(snaps: list[Snapshot]) -> None:
    t = get_theme()
    st.markdown(
        f"""
<div class="card" style="padding:1.2rem 1.4rem; margin-bottom:1rem">
  <div style="display:flex; justify-content:space-between; align-items:center">
    <div>
      <div class="card-title">Saved snapshots</div>
      <p class="card-sub" style="margin-top:0.2rem">
        {len(snaps)} snapshot{'s' if len(snaps) != 1 else ''} stored in this session.
      </p>
    </div>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )

    # Use a key counter to force the text input to remount with a fresh
    # default value after each save (so the label does not persist).
    if "snapshot_label_seed" not in st.session_state:
        st.session_state.snapshot_label_seed = 0

    # Generate a smart default that auto-increments if today's date is taken
    today_str = datetime.now().strftime("%b %d, %Y")
    existing_labels = {s.label for s in snaps}
    default_label = today_str
    if default_label in existing_labels:
        for n in range(2, 50):
            candidate = f"{today_str} (v{n})"
            if candidate not in existing_labels:
                default_label = candidate
                break

    cols = st.columns([2, 1, 1])
    with cols[0]:
        label = st.text_input(
            "Snapshot label",
            value=default_label,
            label_visibility="collapsed",
            placeholder="e.g. May 2026 baseline",
            key=f"snap_label_input_{st.session_state.snapshot_label_seed}",
        )
    with cols[1]:
        if st.button("Save current predictions as snapshot", type="primary",
                     width="stretch"):
            snap = Snapshot.from_predictions(
                st.session_state.predictions_df,
                st.session_state.active_model_name or "Unknown",
                label=label or None,
            )
            save_snapshot(snap)
            st.session_state.snapshot_label_seed += 1
            st.success(f"Saved snapshot: {snap.label}")
            st.rerun()
    with cols[2]:
        if st.button("Clear all snapshots", width="stretch"):
            clear_snapshots()
            st.session_state.snapshot_label_seed += 1
            st.rerun()

    if snaps:
        with st.expander("Manage saved snapshots", expanded=False):
            for i, s in enumerate(snaps):
                row = st.columns([4, 1])
                with row[0]:
                    st.markdown(
                        f"**{s.label}**  &nbsp;<span class='muted-note'>"
                        f"{s.n_rows:,} customers · "
                        f"{s.churn_rate*100:.1f}% churn · model: {s.model}</span>",
                        unsafe_allow_html=True,
                    )
                with row[1]:
                    if st.button("Delete", key=f"del_snap_{i}",
                                  width="stretch"):
                        delete_snapshot(i)
                        st.rerun()


# ────────────────────────────────────────────────────────────────────────────
# MOVEMENT TABLE
# ────────────────────────────────────────────────────────────────────────────
def _render_movement_table(df: pd.DataFrame) -> None:
    show = df.copy()
    show["Previous risk"]  = (show["previous_prob"] * 100).round(1).astype(str) + "%"
    show["Current risk"]   = (show["current_prob"]  * 100).round(1).astype(str) + "%"
    show["Change"] = show["delta_prob"].apply(
        lambda x: f"{'up' if x > 0 else 'down'} {abs(x)*100:.1f} pp"
    )
    show = show.rename(columns={
        "customer_id":    "Customer",
        "previous_band":  "Previous band",
        "current_band":   "Current band",
    })
    keep = ["Customer", "Previous band", "Current band",
            "Previous risk", "Current risk", "Change"]
    st.dataframe(show[keep], width="stretch", height=380, hide_index=True)
