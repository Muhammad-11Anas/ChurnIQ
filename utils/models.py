"""
ChurnIQ — Modeling
==================
Training pipeline, evaluation, SHAP-based explanations, and
retention-duration estimation.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, f1_score, precision_score,
                             recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

from config import RANDOM_SEED, TEST_SIZE

# Optional dependency — gracefully fall back to class weighting if missing.
try:
    from imblearn.over_sampling import SMOTE
    HAS_SMOTE = True
except ImportError:
    HAS_SMOTE = False


# ────────────────────────────────────────────────────────────────────────────
# DATA STRUCTURES
# ────────────────────────────────────────────────────────────────────────────
@dataclass
class TrainingArtifacts:
    """Everything produced by a single training run."""
    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    scaler: StandardScaler
    feature_names: list[str]
    models: dict          # name -> fitted estimator
    metrics: dict         # name -> metric dict
    best_model_name: str
    training_time: float
    used_smote: bool


# ────────────────────────────────────────────────────────────────────────────
# MODEL FACTORY
# ────────────────────────────────────────────────────────────────────────────
def _build_model(name: str, class_weight=None):
    """Return a fresh estimator instance with sensible defaults."""
    if name == "Logistic Regression":
        return LogisticRegression(
            max_iter=1000, random_state=RANDOM_SEED,
            n_jobs=-1, solver="lbfgs",
            class_weight=class_weight,
        )
    if name == "Random Forest":
        return RandomForestClassifier(
            n_estimators=200, max_depth=15,
            random_state=RANDOM_SEED, n_jobs=-1,
            class_weight=class_weight,
        )
    if name == "XGBoost":
        # XGB uses scale_pos_weight rather than class_weight
        spw = None
        if class_weight == "balanced":
            spw = 1.0   # overridden later if SMOTE not applied
        return XGBClassifier(
            n_estimators=300, learning_rate=0.08, max_depth=6,
            random_state=RANDOM_SEED, eval_metric="logloss",
            verbosity=0, tree_method="hist", n_jobs=-1,
            scale_pos_weight=spw,
        )
    raise ValueError(f"Unknown model: {name}")


# ────────────────────────────────────────────────────────────────────────────
# CORE TRAINING ROUTINE
# ────────────────────────────────────────────────────────────────────────────
def train_pipeline(
    X: pd.DataFrame,
    y: pd.Series,
    model_names: list[str],
    balance: bool = True,
    progress_cb=None,
) -> TrainingArtifacts:
    """Train all selected models and return artifacts ready to use.

    Parameters
    ----------
    X, y         : preprocessed feature frame + target
    model_names  : list of model names to train
    balance      : if True, rebalance classes (SMOTE if available, else class_weight)
    progress_cb  : optional callback(progress: float, message: str)
    """
    start = time.time()

    # ── split ─────────────────────────────────────────────────────────────
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE,
        random_state=RANDOM_SEED, stratify=y,
    )

    # ── scale ─────────────────────────────────────────────────────────────
    scaler = StandardScaler()
    X_train_s = pd.DataFrame(
        scaler.fit_transform(X_train),
        columns=X_train.columns, index=X_train.index,
    )
    X_test_s = pd.DataFrame(
        scaler.transform(X_test),
        columns=X_test.columns, index=X_test.index,
    )

    # ── handle class imbalance ────────────────────────────────────────────
    used_smote = False
    X_fit, y_fit = X_train_s, y_train
    class_weight = None

    if balance:
        churn_rate = y_train.mean()
        # Only act on materially imbalanced sets
        if churn_rate < 0.4 or churn_rate > 0.6:
            if HAS_SMOTE:
                # SMOTE needs at least k_neighbors+1 minority samples
                minority = int(min(y_train.sum(), len(y_train) - y_train.sum()))
                k = max(1, min(5, minority - 1))
                try:
                    sm = SMOTE(random_state=RANDOM_SEED, k_neighbors=k)
                    X_fit, y_fit = sm.fit_resample(X_train_s, y_train)
                    used_smote = True
                except Exception:
                    class_weight = "balanced"
            else:
                class_weight = "balanced"

    # ── train each model ──────────────────────────────────────────────────
    models, metrics = {}, {}
    total = len(model_names) or 1
    for i, name in enumerate(model_names):
        if progress_cb:
            progress_cb(i / total, f"Training {name}…")

        model = _build_model(name, class_weight=class_weight)

        # XGBoost: if we're using class_weight, set scale_pos_weight
        if name == "XGBoost" and class_weight == "balanced":
            neg, pos = int((y_train == 0).sum()), int((y_train == 1).sum())
            model.set_params(scale_pos_weight=neg / max(1, pos))

        model.fit(X_fit, y_fit)

        y_pred = model.predict(X_test_s)
        y_proba = model.predict_proba(X_test_s)[:, 1]

        models[name] = model
        metrics[name] = {
            "accuracy":  accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall":    recall_score(y_test, y_pred, zero_division=0),
            "f1":        f1_score(y_test, y_pred, zero_division=0),
            "auc":       roc_auc_score(y_test, y_proba),
            "y_pred":    y_pred,
            "y_proba":   y_proba,
        }

    if progress_cb:
        progress_cb(1.0, "Complete.")

    best_name = max(metrics, key=lambda n: metrics[n]["auc"])

    return TrainingArtifacts(
        X_train=X_train_s, X_test=X_test_s,
        y_train=y_train,   y_test=y_test,
        scaler=scaler, feature_names=list(X.columns),
        models=models, metrics=metrics,
        best_model_name=best_name,
        training_time=time.time() - start,
        used_smote=used_smote,
    )


# ────────────────────────────────────────────────────────────────────────────
# PREDICTION HELPERS
# ────────────────────────────────────────────────────────────────────────────
def predict_for_all(model, scaler, X: pd.DataFrame) -> np.ndarray:
    """Predict churn probability for every row in X."""
    X_s = pd.DataFrame(scaler.transform(X), columns=X.columns)
    return model.predict_proba(X_s)[:, 1]


def confidence_for_probability(prob: float | np.ndarray) -> float | np.ndarray:
    """Translate a churn probability into a 0-100 confidence score.

    The model is most confident at the extremes (prob near 0 or 1) and least
    confident around the decision boundary (prob near 0.5).  We use the
    distance from 0.5 as the base, then scale into 60-100 range so even
    boundary cases get a meaningful score.

    Returns a percentage (e.g. 87.0 for high confidence).
    """
    p = np.asarray(prob, dtype=float)
    # distance from boundary, max 0.5
    dist = np.abs(p - 0.5)
    # map 0 -> 60, 0.5 -> 100 (linear)
    score = 60.0 + (dist / 0.5) * 40.0
    if np.isscalar(prob):
        return float(score)
    return score


def confidence_label(score: float) -> str:
    """Friendly bucket for a confidence score."""
    if score >= 85:
        return "High"
    if score >= 72:
        return "Medium"
    return "Low"


# ────────────────────────────────────────────────────────────────────────────
# SHAP EXPLANATIONS
# ────────────────────────────────────────────────────────────────────────────
def compute_shap_values(
    model,
    X_explain: pd.DataFrame,
    X_background: pd.DataFrame,
    model_name: str,
) -> np.ndarray:
    """Compute SHAP values for the given rows.

    Always returns a 2-D array of shape (n_rows, n_features) — the SHAP
    contributions toward the positive (churn) class.

    Newer SHAP releases (>=0.45) return a 3-D array of shape
    (n_rows, n_features, n_classes) from TreeExplainer on binary
    classifiers. Older versions returned a list per class. We normalise
    both shapes here so downstream code never has to care.
    """
    if model_name == "Logistic Regression":
        explainer = shap.LinearExplainer(model, X_background)
        sv = explainer.shap_values(X_explain)
    else:
        explainer = shap.TreeExplainer(model)
        sv = explainer.shap_values(X_explain)

    # Legacy list-of-arrays (one per class) → take positive class
    if isinstance(sv, list):
        sv = sv[1] if len(sv) > 1 else sv[0]

    sv = np.asarray(sv)

    # 3-D (rows, features, classes) → slice positive class
    if sv.ndim == 3:
        # Final axis is class dim; binary → index 1, otherwise last
        sv = sv[..., -1] if sv.shape[-1] > 1 else sv[..., 0]

    # Guarantee 2-D
    if sv.ndim == 1:
        sv = sv.reshape(1, -1)

    return sv


def top_drivers_for_row(
    shap_row: np.ndarray,
    feature_names: list[str],
    n: int = 5,
) -> pd.DataFrame:
    """Return top n features pushing toward churn for a single customer.

    Accepts any shape that flattens to ``len(feature_names)`` elements
    (1-D, (1, n), (n, 1), etc.) — this protects callers from SHAP
    version differences.
    """
    arr = np.asarray(shap_row).squeeze()
    # If still multi-dim (e.g. binary class axis sneaked through), pick the
    # positive-class column.
    if arr.ndim > 1:
        if arr.shape[-1] == 2:
            arr = arr[..., 1]
        else:
            arr = arr.reshape(-1)
    arr = arr.ravel()

    n_feats = len(feature_names)
    if arr.shape[0] != n_feats:
        # last-ditch: pad or trim so we never crash the UI
        if arr.shape[0] > n_feats:
            arr = arr[:n_feats]
        else:
            arr = np.pad(arr, (0, n_feats - arr.shape[0]))

    df = pd.DataFrame({
        "feature": feature_names,
        "impact":  arr,
    })
    df["abs"] = df["impact"].abs()
    df = df.sort_values("abs", ascending=False).head(n)
    df["direction"] = np.where(
        df["impact"] > 0, "increases churn risk", "supports retention"
    )
    return df.drop(columns="abs").reset_index(drop=True)


def global_feature_importance(
    shap_values: np.ndarray,
    feature_names: list[str],
    n: int = 15,
) -> pd.DataFrame:
    """Return top n globally-important features by mean |SHAP|.

    Defensive against (rows, features, classes) shapes coming from
    newer SHAP versions.
    """
    sv = np.asarray(shap_values)
    if sv.ndim == 3:
        sv = sv[..., -1] if sv.shape[-1] > 1 else sv[..., 0]
    if sv.ndim == 1:
        sv = sv.reshape(1, -1)
    n_feats = len(feature_names)
    if sv.shape[1] != n_feats:
        # align defensively
        if sv.shape[1] > n_feats:
            sv = sv[:, :n_feats]
        else:
            pad = np.zeros((sv.shape[0], n_feats - sv.shape[1]))
            sv = np.concatenate([sv, pad], axis=1)
    mean_abs = np.abs(sv).mean(axis=0)
    df = pd.DataFrame({"feature": feature_names, "importance": mean_abs})
    return df.sort_values("importance", ascending=False).head(n).reset_index(drop=True)


# ────────────────────────────────────────────────────────────────────────────
# RETENTION DURATION ESTIMATION
# ────────────────────────────────────────────────────────────────────────────
def estimate_retention_duration(
    churn_prob: float,
    avg_tenure_months: float = 32.0,
) -> tuple[float, float]:
    """Estimate expected months of continued use for a customer.

    Uses a simple but well-grounded exponential survival model:
        Higher churn probability  →  higher hazard rate  →  shorter
        expected remaining tenure.

    We anchor the median company tenure to `avg_tenure_months` so the
    output is realistic for the loaded dataset.

    Returns
    -------
    (low_estimate_months, high_estimate_months)
    """
    p = float(np.clip(churn_prob, 0.001, 0.999))
    # Exponential survival: E[remaining lifetime] = 1 / hazard
    # Calibrate hazard so that a "median" customer (p=0.5) has the dataset's avg tenure.
    base_hazard = np.log(2) / max(1.0, avg_tenure_months)
    # Scale hazard by churn-odds ratio (relative to 0.5 baseline)
    relative = (p / (1 - p)) / 1.0
    hazard = base_hazard * (0.5 + relative)   # smoothed scaling

    expected = 1.0 / hazard
    low  = max(1.0, expected * 0.75)
    high = expected * 1.25
    return float(low), float(high)


def retention_duration_for_all(
    probabilities: np.ndarray,
    avg_tenure_months: float = 32.0,
) -> pd.DataFrame:
    """Vectorized retention-duration estimate for many customers."""
    lows, highs = [], []
    for p in probabilities:
        lo, hi = estimate_retention_duration(float(p), avg_tenure_months)
        lows.append(lo)
        highs.append(hi)
    return pd.DataFrame({
        "estimated_min_months": lows,
        "estimated_max_months": highs,
        "estimated_midpoint":   [(l + h) / 2 for l, h in zip(lows, highs)],
    })


# ────────────────────────────────────────────────────────────────────────────
# ROC HELPER
# ────────────────────────────────────────────────────────────────────────────
def roc_points(y_true: pd.Series, y_proba: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    fpr, tpr, _ = roc_curve(y_true, y_proba)
    auc = roc_auc_score(y_true, y_proba)
    return fpr, tpr, auc
