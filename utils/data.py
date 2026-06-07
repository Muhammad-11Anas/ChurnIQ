"""
ChurnIQ — Data utilities
========================
Loading, validation, schema detection and fully-automatic preprocessing.

The pipeline is designed so a non-technical user only needs to upload a file.
Everything else (type inference, missing values, encoding, scaling, balancing)
happens automatically.
"""

from __future__ import annotations

import io
from typing import Any

import numpy as np
import pandas as pd
import streamlit as st


# ────────────────────────────────────────────────────────────────────────────
# LOADING
# ────────────────────────────────────────────────────────────────────────────
def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Load a CSV or Excel upload into a DataFrame.

    Streamlit's UploadedFile is a BytesIO-like object — we read it once
    and let pandas sniff the format from the filename.
    """
    name = uploaded_file.name.lower()
    raw = uploaded_file.read()
    buf = io.BytesIO(raw)

    if name.endswith(".csv"):
        try:
            return pd.read_csv(buf)
        except UnicodeDecodeError:
            buf.seek(0)
            return pd.read_csv(buf, encoding="latin-1")
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(buf)

    raise ValueError("Unsupported file type. Please upload a CSV or Excel file.")


def load_sample_dataset(path: str) -> pd.DataFrame:
    """Load a bundled sample dataset."""
    return pd.read_csv(path)


# ────────────────────────────────────────────────────────────────────────────
# TARGET DETECTION
# ────────────────────────────────────────────────────────────────────────────
TARGET_HINTS = [
    "churn", "exited", "attrition", "is_churn", "has_churned",
    "left", "target", "label", "class",
]


def detect_target_column(df: pd.DataFrame) -> str:
    """Best-effort guess at which column is the churn target.

    Looks for well-known names first, then falls back to the last binary
    column in the frame.
    """
    lower_cols = {c.lower(): c for c in df.columns}
    for hint in TARGET_HINTS:
        if hint in lower_cols:
            return lower_cols[hint]

    # fall back: the right-most binary column
    for col in reversed(df.columns):
        if df[col].nunique(dropna=True) == 2:
            return col

    return df.columns[-1]


def to_binary_target(series: pd.Series) -> pd.Series:
    """Coerce any 2-class target into clean 0/1 ints.

    Handles a wide variety of inputs:
      - "Yes"/"No", "True"/"False", "Churn"/"Active", etc.
      - 0/1 ints, 0.0/1.0 floats, True/False bools
      - Modern pandas string dtypes (e.g. ArrowStringArray) that no longer
        report as plain ``object``.
    """
    positives = {
        "yes", "true", "1", "churn", "churned", "exited", "left",
        "1.0", "y", "t",
    }

    # First, try the numeric path — but only commit to it if essentially
    # everything coerces cleanly. Otherwise treat as text.
    if pd.api.types.is_bool_dtype(series):
        return series.astype(int)

    if pd.api.types.is_numeric_dtype(series):
        numeric = pd.to_numeric(series, errors="coerce").fillna(0)
        return (numeric > 0).astype(int)

    # Anything else (object, category, string[python], string[pyarrow], …) →
    # treat as a label and map known positive tokens to 1.
    return series.astype(str).map(
        lambda v: 1 if v.strip().lower() in positives else 0
    ).astype(int)


# ────────────────────────────────────────────────────────────────────────────
# VALIDATION
# ────────────────────────────────────────────────────────────────────────────
def validate_dataset(df: pd.DataFrame, target_col: str) -> tuple[bool, str]:
    """Quick sanity check before we let the user proceed."""
    if df is None or len(df) == 0:
        return False, "The uploaded file appears to be empty."
    if len(df) < 50:
        return False, "We need at least 50 customer records to train a reliable model."
    if df.shape[1] < 3:
        return False, "We need at least 3 columns (features + a churn indicator)."
    if target_col not in df.columns:
        return False, f"Column '{target_col}' is not in the uploaded file."

    n_classes = df[target_col].dropna().nunique()
    if n_classes != 2:
        return False, (
            f"The churn column needs exactly 2 values (e.g. Yes/No). "
            f"Found {n_classes}."
        )
    return True, "Dataset looks great. You're ready to go."


# ────────────────────────────────────────────────────────────────────────────
# SCHEMA / QUALITY
# ────────────────────────────────────────────────────────────────────────────
def build_schema(df: pd.DataFrame, target_col: str) -> dict[str, dict[str, Any]]:
    """Infer per-column type & stats from the raw frame.

    Used for friendly column displays AND for re-encoding a single
    customer entered manually for prediction.
    """
    schema: dict[str, dict[str, Any]] = {}
    for col in df.columns:
        if col == target_col:
            continue

        # Drop obvious ID columns
        if "id" in col.lower() and df[col].nunique() > len(df) * 0.5:
            continue

        series = df[col].dropna()
        if len(series) == 0:
            continue

        # Try coercing string columns to numeric (Telco TotalCharges trick)
        if series.dtype == object:
            coerced = pd.to_numeric(series.replace(" ", np.nan), errors="coerce")
            if coerced.notna().sum() / len(series) > 0.95:
                vals = coerced.dropna()
                schema[col] = {
                    "type": "numerical",
                    "min": float(vals.min()),
                    "max": float(vals.max()),
                    "mean": float(vals.mean()),
                    "median": float(vals.median()),
                }
                continue

        if pd.api.types.is_numeric_dtype(series):
            schema[col] = {
                "type": "numerical",
                "min": float(series.min()),
                "max": float(series.max()),
                "mean": float(series.mean()),
                "median": float(series.median()),
            }
        else:
            uniques = series.astype(str).unique().tolist()
            if len(uniques) > 20:
                continue  # too many categories — skip for stability
            schema[col] = {
                "type": "categorical",
                "values": sorted(uniques),
                "mode": (
                    str(series.mode().iloc[0])
                    if not series.mode().empty
                    else uniques[0]
                ),
            }
    return schema


def data_quality_report(df: pd.DataFrame, target_col: str) -> dict:
    """Friendly data quality summary for the UI."""
    total = len(df)
    missing = df.isnull().sum().sum()
    dup = df.duplicated().sum()
    issues: list[str] = []

    if missing:
        pct = missing / (df.size) * 100
        issues.append(
            f"{missing:,} missing values detected ({pct:.1f}% of cells) — "
            "we will fill them automatically."
        )
    if dup:
        issues.append(
            f"{dup:,} duplicate rows detected — we will remove them automatically."
        )

    target = df[target_col] if target_col in df.columns else None
    if target is not None and target.nunique(dropna=True) == 2:
        churn_rate = to_binary_target(target).mean() * 100
        if churn_rate < 5 or churn_rate > 95:
            issues.append(
                "The churn rate is very imbalanced — we'll automatically "
                "rebalance customer groups during training."
            )
    else:
        churn_rate = None

    if not issues:
        issues.append("No major issues detected. Your dataset is clean.")

    return {
        "rows": total,
        "cols": df.shape[1],
        "missing": int(missing),
        "duplicates": int(dup),
        "churn_rate": churn_rate,
        "issues": issues,
    }


# ────────────────────────────────────────────────────────────────────────────
# AUTOMATIC PREPROCESSING
# ────────────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def preprocess(
    df: pd.DataFrame,
    target_col: str,
    keep_cols: tuple[str, ...] | None = None,
) -> tuple[pd.DataFrame, pd.Series, list[str]]:
    """End-to-end cleaning + encoding.

    Returns
    -------
    X       : encoded feature frame
    y       : 0/1 target Series
    cat_in  : list of original categorical columns (for SHAP grouping later)
    """
    df = df.copy()

    # 1. drop duplicates
    df = df.drop_duplicates().reset_index(drop=True)

    # 2. keep schema columns + target
    if keep_cols is not None:
        cols = [c for c in df.columns if c in set(keep_cols) | {target_col}]
        df = df[cols]

    # 3. binary target
    y = to_binary_target(df[target_col])
    df = df.drop(columns=[target_col])

    # 4. coerce object → numeric where >95% numeric (handles Telco TotalCharges)
    #    We do this BEFORE high-cardinality drops so numeric columns stored as
    #    strings (and thus highly unique) aren't accidentally dropped.
    for col in df.columns:
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].replace(" ", np.nan)
            coerced = pd.to_numeric(df[col], errors="coerce")
            if coerced.notna().sum() / max(1, len(df)) > 0.95:
                df[col] = coerced

    # 5. drop columns that look like IDs or are otherwise unusable
    #    (high-cardinality text columns explode one-hot encoding and carry
    #    no signal).  We drop columns whose name screams "ID" *or* whose
    #    unique-value ratio is near 1 — but only for non-numeric columns.
    id_name_hints = ("id", "uuid", "customerid", "userid", "email",
                     "phone", "name", "address")
    drop_cols: list[str] = []
    n_rows = max(1, len(df))
    for col in df.columns:
        lname = col.lower().strip()
        # name-based detection
        if any(lname == h or lname.endswith("_" + h) or lname.startswith(h + "_")
               or lname == h + "id" or h in lname.split("_")
               for h in id_name_hints):
            drop_cols.append(col)
            continue
        # cardinality-based detection (only for non-numeric, after coercion)
        if not pd.api.types.is_numeric_dtype(df[col]):
            n_unique = df[col].nunique(dropna=True)
            if n_unique / n_rows > 0.8:
                drop_cols.append(col)
    if drop_cols:
        df = df.drop(columns=drop_cols, errors="ignore")

    # 6. fill missing values
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = [c for c in df.columns
                if c not in num_cols and
                (df[c].dtype == object or pd.api.types.is_string_dtype(df[c])
                 or df[c].dtype.name == "category")]

    for c in num_cols:
        df[c] = df[c].fillna(df[c].median())
    for c in cat_cols:
        mode = df[c].mode()
        df[c] = df[c].fillna(mode.iloc[0] if not mode.empty else "Unknown")

    # 7. one-hot encode categoricals
    cat_in = cat_cols.copy()
    if cat_cols:
        # cast to plain object first so get_dummies handles arrow strings
        for c in cat_cols:
            df[c] = df[c].astype(str)
        df = pd.get_dummies(df, columns=cat_cols, drop_first=True)

    # bool → int
    for c in df.select_dtypes(include="bool").columns:
        df[c] = df[c].astype(int)

    return df.fillna(0), y, cat_in


def encode_single_record(
    record: dict,
    schema: dict,
    training_columns: list[str],
) -> pd.DataFrame:
    """Encode one customer dict to match the trained model's feature schema."""
    row: dict[str, Any] = {}
    for col, meta in schema.items():
        val = record.get(col)
        if meta["type"] == "numerical":
            row[col] = float(val) if val not in (None, "") else meta["median"]
        else:
            row[col] = str(val) if val not in (None, "") else meta["mode"]

    out = pd.DataFrame([row])
    cat_cols = [c for c, m in schema.items() if m["type"] == "categorical"]
    if cat_cols:
        out = pd.get_dummies(out, columns=cat_cols, drop_first=True)
    for c in out.select_dtypes(include="bool").columns:
        out[c] = out[c].astype(int)

    # align with training columns
    for c in training_columns:
        if c not in out.columns:
            out[c] = 0
    return out[training_columns]
