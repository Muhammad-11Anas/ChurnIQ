"""
ChurnIQ — Configuration
=======================
Central place for app metadata, paths, model defaults, and UI constants.
"""

from pathlib import Path

# ────────────────────────────────────────────────────────────────────────────
# APP META
# ────────────────────────────────────────────────────────────────────────────
APP_NAME = "ChurnIQ"
APP_TAGLINE = "Predict. Understand. Retain."
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "An AI-powered customer retention platform that helps you understand "
    "which customers are likely to leave, why, and what to do about it."
)

# ────────────────────────────────────────────────────────────────────────────
# PATHS
# ────────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
ASSETS_DIR = ROOT / "assets"

for d in (DATA_DIR, MODELS_DIR, REPORTS_DIR, ASSETS_DIR):
    d.mkdir(exist_ok=True)

# ────────────────────────────────────────────────────────────────────────────
# NAVIGATION (matches spec sidebar sections)
# ────────────────────────────────────────────────────────────────────────────
# Each item: (label, key)
NAV_ITEMS = [
    ("Dashboard",          "dashboard"),
    ("Upload Data",        "upload"),
    ("Customer Analytics", "analytics"),
    ("Churn Predictions",  "predictions"),
    ("Retention Forecast", "retention"),
    ("Explainable AI",     "explain"),
    ("What Changed",       "whats_changed"),
    ("Reports",            "reports"),
    ("Settings",           "settings"),
]

# ────────────────────────────────────────────────────────────────────────────
# RISK BANDS
# ────────────────────────────────────────────────────────────────────────────
# Each band: (label, lo, hi, key)
RISK_BANDS = [
    ("Low Risk",    0.00, 0.35, "low"),
    ("Medium Risk", 0.35, 0.65, "medium"),
    ("High Risk",   0.65, 1.01, "high"),
]

def risk_band(probability: float) -> dict:
    """Return risk band info for a given churn probability."""
    for label, lo, hi, key in RISK_BANDS:
        if lo <= probability < hi:
            return {"label": label, "key": key,
                    "lo": lo, "hi": hi, "probability": probability}
    return {"label": "Unknown", "key": "unknown",
            "lo": 0, "hi": 1, "probability": probability}

# ────────────────────────────────────────────────────────────────────────────
# MODELS AVAILABLE
# ────────────────────────────────────────────────────────────────────────────
MODEL_REGISTRY = {
    "Logistic Regression": {
        "description": "A reliable, fast baseline that performs well on most customer data.",
        "training_speed": "Very Fast",
        "best_for": "Quick first look or smaller customer bases.",
    },
    "Random Forest": {
        "description": "An ensemble model that captures complex customer patterns.",
        "training_speed": "Fast",
        "best_for": "Balanced accuracy and interpretability.",
    },
    "XGBoost": {
        "description": "An advanced gradient-boosting model — typically the most accurate.",
        "training_speed": "Moderate",
        "best_for": "Highest accuracy on most business datasets.",
    },
}

# ────────────────────────────────────────────────────────────────────────────
# DEFAULTS
# ────────────────────────────────────────────────────────────────────────────
RANDOM_SEED = 42
TEST_SIZE = 0.20

# Sample dataset shipped with the app
SAMPLE_DATASETS = {
    "Telco Customer Churn":
        "WA_Fn-UseC_-Telco-Customer-Churn.csv",
}
