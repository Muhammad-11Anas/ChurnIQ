# ChurnIQ

### Predict. Understand. Retain.

ChurnIQ is a modern, business‑friendly AI platform that turns raw customer data
into clear answers about **who is likely to leave, why, when, and what to do
about it** — without writing a single line of code.

Built for non‑technical business owners, marketing leads, and customer‑success
teams.

---

## What it does

| Capability | What you get |
|---|---|
| **Drag-and-drop upload** | CSV or Excel, with automatic column detection and target-variable suggestion. |
| **Automatic data cleaning** | Missing values, duplicates, encoding, scaling, all handled silently. |
| **Customer analytics** | Interactive churn dashboards with plain-English business insights on every chart. |
| **Industry benchmark comparison** | See how your churn rate compares to typical ranges across 9 industries. |
| **3 ML models, automatic selection** | Logistic Regression, Random Forest, and XGBoost. The best performer is chosen for you. |
| **Class-imbalance handling** | SMOTE when available, intelligent class-weighting as a fallback. |
| **Risk segmentation with confidence scores** | Every customer scored Low / Medium / High risk with churn probability AND a confidence indicator. |
| **Retention duration forecast** | Estimates *how long* each customer is likely to stay (e.g. "8 to 10 months"). |
| **Explainable AI (SHAP)** | Per-customer and global explanations, translated into plain business language. |
| **Smart recommendations** | Concrete retention actions based on each customer's risk drivers. |
| **What Changed tracking** | Save prediction snapshots and compare across time to find customers who moved into higher-risk bands. |
| **Per-customer one-page PDF brief** | Forward a polished, account-manager-ready PDF for any individual customer. |
| **One-click team reports** | Download full prediction lists (CSV) or executive summaries (PDF). |
| **Light & dark themes** | Polished SaaS aesthetic in both modes. |

---

## Project structure

```
ChurnIQ/
├── app.py                  # Entry point + sidebar nav + page router
├── config.py               # App constants, risk bands, model registry
├── requirements.txt
├── README.md
│
├── assets/
│   └── styles.py           # Theme system + reusable UI primitives
│
├── utils/
│   ├── state.py            # Session‑state bootstrapping
│   ├── data.py             # Loading, validation, preprocessing
│   ├── models.py           # Training pipeline, SHAP, retention model
│   ├── viz.py              # Plotly chart helpers
│   ├── recommendations.py  # Plain‑language driver explanations + actions
│   └── reports.py          # CSV / PDF export
│
├── views/                  # One module per sidebar page
│   ├── dashboard.py
│   ├── upload.py
│   ├── analytics.py
│   ├── predictions.py
│   ├── retention.py
│   ├── explain.py
│   ├── reports.py
│   └── settings.py
│
├── data/                   # Sample datasets (Telco Churn included)
├── models/                 # Reserved for persisted model artefacts
└── reports/                # Reserved for generated reports
```

> **Why `views/` instead of `pages/`?** Streamlit auto‑mounts any top‑level
> `pages/` folder as a multi‑page app, which would conflict with our custom
> sidebar router. Naming the folder `views/` keeps full control of navigation.

---

## Run locally

### 1. Prerequisites
- Python 3.10 – 3.12
- pip

### 2. Install
```bash
git clone <your-repo-url> ChurnIQ
cd ChurnIQ
python -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows
pip install -r requirements.txt
```

### 3. Launch
```bash
streamlit run app.py
```

The app opens at <http://localhost:8501>.

### 4. Try it instantly
On the **Upload Data** page, click **"Try a sample dataset"** to load the
Telco Customer Churn dataset (already bundled in `data/`). Then visit
**Churn Predictions** → train models → explore every other page.

---

## ️ Deploy to Streamlit Cloud

1. Push this folder to a GitHub repository.
2. On <https://streamlit.io/cloud>, click **New app**.
3. Point it at your repo, branch, and `app.py`.
4. Streamlit Cloud auto‑installs `requirements.txt`. No further config needed.

**Tip:** if SHAP or XGBoost fail to build on the cloud, pin them one minor
version older in `requirements.txt`.

---

## Bring your own data

Any CSV or Excel file works as long as it contains a column indicating churn
(values like `Yes`/`No`, `1`/`0`, `True`/`False`, or `Churned`/`Active`).
ChurnIQ tries to detect this column automatically; you can also pick it
manually on the upload page.

Recommended fields for richest insights:
- A tenure / age / signup‑date column
- Monthly spend or charges
- Contract or subscription type
- Service / feature usage flags

---

## How the retention duration estimate works

ChurnIQ fits a lightweight **exponential survival model** on top of the churn
probability:

- A base hazard rate is derived from the average tenure in your dataset.
- Each customer's hazard is scaled by their personal churn odds.
- The expected remaining months and an 80 % confidence range are returned.

This gives non‑technical users an intuitive "how long will they stay?" answer
without requiring a full survival‑analysis workflow.

---

## Roadmap

- Optional team authentication
- In‑app AI assistant for natural‑language data Q&A
- Smart alerts when high‑risk segments cross a threshold
- Multi‑company / multi‑workspace support
- Trend monitoring across re‑uploads

---

## License

Released for educational and internal business use. Commercial redistribution
requires permission from the project author.

---

<p align="center">
  <b>ChurnIQ</b> — Predict. Understand. Retain.
</p>
