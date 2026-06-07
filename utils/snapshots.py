"""
ChurnIQ — Prediction snapshots
==============================
Stores point-in-time snapshots of churn predictions so the "What Changed?"
view can compare runs over time.

Snapshots are kept in-memory inside session_state for the current session
and (optionally) persisted to a JSON file in ``snapshots/`` for cross-session
comparison.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

import streamlit as st


SNAPSHOTS_DIR = Path(__file__).resolve().parent.parent / "snapshots"


@dataclass
class Snapshot:
    """A single prediction snapshot in time."""
    label:    str
    taken_at: str
    n_rows:   int
    churn_rate: float
    model:    str
    # Compact representation: id_or_index -> (probability, risk_band)
    rows: dict = field(default_factory=dict)

    @classmethod
    def from_predictions(cls,
                         pred_df: pd.DataFrame,
                         model: str,
                         label: str | None = None) -> "Snapshot":
        """Build a snapshot from a predictions dataframe."""
        # find an ID-like column
        id_col = None
        for c in pred_df.columns:
            if c.lower() in ("customerid", "customer_id", "id", "user_id"):
                id_col = c
                break

        rows = {}
        for idx, r in pred_df.iterrows():
            key = str(r[id_col]) if id_col else str(idx)
            rows[key] = {
                "prob":     float(r.get("churn_probability", 0)),
                "band":     str(r.get("risk_band", "")),
            }

        churn_rate = float(pred_df["churn_probability"].mean()) \
            if "churn_probability" in pred_df.columns else 0.0
        ts = datetime.now()
        return cls(
            label=label or ts.strftime("%b %d, %Y at %H:%M"),
            taken_at=ts.isoformat(timespec="seconds"),
            n_rows=len(pred_df),
            churn_rate=churn_rate,
            model=model,
            rows=rows,
        )


# ────────────────────────────────────────────────────────────────────────────
# SESSION STORAGE
# ────────────────────────────────────────────────────────────────────────────
def list_snapshots() -> list[Snapshot]:
    return st.session_state.get("snapshots", [])


def save_snapshot(snap: Snapshot, persist_disk: bool = False) -> None:
    """Save to session state. Persist to disk if requested."""
    snaps = list_snapshots()
    snaps.append(snap)
    # keep the most recent 10 for memory hygiene
    st.session_state.snapshots = snaps[-10:]

    if persist_disk:
        SNAPSHOTS_DIR.mkdir(exist_ok=True)
        fname = f"{datetime.now():%Y%m%d_%H%M%S}.json"
        with open(SNAPSHOTS_DIR / fname, "w") as f:
            json.dump(asdict(snap), f)


def delete_snapshot(idx: int) -> None:
    snaps = list_snapshots()
    if 0 <= idx < len(snaps):
        snaps.pop(idx)
        st.session_state.snapshots = snaps


def clear_snapshots() -> None:
    st.session_state.snapshots = []


# ────────────────────────────────────────────────────────────────────────────
# COMPARISON
# ────────────────────────────────────────────────────────────────────────────
def diff_snapshots(prev: Snapshot, curr: Snapshot) -> dict:
    """Return a structured comparison between two snapshots.

    Result keys:
      - changes:    DataFrame of customer-level movements
      - improved:   customers who moved to a lower-risk band
      - worsened:   customers who moved to a higher-risk band
      - new:        customers present in curr but not prev
      - lost:       customers present in prev but not curr
      - summary:    headline numbers
    """
    band_rank = {"Low Risk": 0, "Medium Risk": 1, "High Risk": 2}
    prev_ids = set(prev.rows.keys())
    curr_ids = set(curr.rows.keys())

    common = prev_ids & curr_ids
    new_ids = curr_ids - prev_ids
    lost_ids = prev_ids - curr_ids

    changes = []
    for cid in common:
        p = prev.rows[cid]
        c = curr.rows[cid]
        movement = band_rank.get(c["band"], 0) - band_rank.get(p["band"], 0)
        delta_prob = c["prob"] - p["prob"]
        changes.append({
            "customer_id":  cid,
            "previous_band": p["band"],
            "current_band":  c["band"],
            "previous_prob": p["prob"],
            "current_prob":  c["prob"],
            "delta_prob":    delta_prob,
            "movement":      movement,  # +1 worse, -1 better, 0 same
        })
    changes_df = pd.DataFrame(changes)

    if not changes_df.empty:
        worsened = changes_df[changes_df["movement"] > 0]\
                       .sort_values("delta_prob", ascending=False)
        improved = changes_df[changes_df["movement"] < 0]\
                       .sort_values("delta_prob")
    else:
        worsened = changes_df
        improved = changes_df

    summary = {
        "n_compared": len(common),
        "n_worsened": int((changes_df["movement"] > 0).sum())
                      if not changes_df.empty else 0,
        "n_improved": int((changes_df["movement"] < 0).sum())
                      if not changes_df.empty else 0,
        "n_unchanged": int((changes_df["movement"] == 0).sum())
                       if not changes_df.empty else 0,
        "n_new":   len(new_ids),
        "n_lost":  len(lost_ids),
        "rate_delta_pp": (curr.churn_rate - prev.churn_rate) * 100,
    }

    return {
        "changes":  changes_df,
        "improved": improved,
        "worsened": worsened,
        "new":      sorted(new_ids),
        "lost":     sorted(lost_ids),
        "summary":  summary,
    }
