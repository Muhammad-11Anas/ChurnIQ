# ChurnIQ — Predict. Understand. Retain.

> **Stop losing customers you could have saved.**

Every month, customers quietly leave — and most businesses only find out after the revenue is gone. ChurnIQ reads your customer data, learns who is about to leave and why, and tells your team exactly who to save first. No code. No data scientist. No guesswork.

Built for business owners, customer-success teams, marketing leads, and anyone who needs answers about churn without needing to understand machine learning.

---

## What problem does it solve?

Most churn tools tell you a percentage. ChurnIQ tells you **names**.

Upload your customer export, click Train, and within minutes you get:

- A ranked list of every customer by churn risk (Low / Medium / High)
- The specific reasons driving each prediction, in plain English
- How long each customer is estimated to stay before leaving
- Concrete actions your team can take to retain them
- A PDF or CSV you can forward to your team today

---

## What you get

| What it does | What that means for you |
|---|---|
| **Risk scoring** | Every customer gets a Low / Medium / High risk label with a churn probability and a confidence indicator |
| **Plain-English explanations** | "Month-to-month contract, high monthly bill, short tenure" — not a black box |
| **Retention duration forecast** | Estimated months remaining per customer, with an 80% confidence range |
| **Smart recommendations** | Specific retention plays based on each customer's actual risk drivers |
| **What Changed tracking** | Save snapshots over time and see which customers moved into higher-risk bands |
| **Customer analytics** | Interactive dashboards that answer "who churns most?" by segment, tenure, spend, and contract type |
| **Industry benchmarks** | Compare your churn rate against 9 industry ranges |
| **Executive reports** | One-click CSV and PDF exports for your team |
| **Per-customer PDF brief** | A polished one-page brief for any individual customer — ready to forward to an account manager |
| **Light and dark themes** | Fully styled in both — comfortable for long working sessions |

---

## Live demo — from upload to answers in under 3 minutes

1. Launch ChurnIQ and open the **Dashboard**
2. Click **"Try the sample dataset"** — loads the bundled Telco Customer Churn data
3. Go to **Churn Predictions** and click **"Train models now"**
4. Explore **Explainable AI** to see why specific customers are flagged
5. Open **Reports** to download your predictions as CSV or PDF

That's the full loop. Now do it with your own data.

---

## Getting started

### Requirements

- Python 3.10, 3.11, or 3.12
- pip

### Install

```bash
git clone https://github.com/Muhammad-11Anas/ChurnIQ.git
cd ChurnIQ

python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

### Run

```bash
streamlit run app.py
```

Opens at **http://localhost:8501**

---

## Deploying to Streamlit Community Cloud

1. Push the repo to GitHub (it's already there at the link above)
2. Go to [streamlit.io/cloud](https://streamlit.io/cloud) → **New app**
3. Point it at your repo, branch `main`, file `app.py`
4. Streamlit Cloud installs `requirements.txt` automatically — no config needed

> **Note:** If SHAP or XGBoost fail to build on the cloud runner, pin them one minor version older in `requirements.txt` (e.g. `shap>=0.43,<0.44`).

---

## Bringing your own data

ChurnIQ works with any CSV or Excel file that has a column indicating whether a customer churned. Accepted values include `Yes/No`, `1/0`, `True/False`, or `Churned/Active`. The column is detected automatically — you can also pick it manually on the Upload page.

**For the richest insights, include:**

- Customer tenure or signup date
- Monthly spend or charges
- Contract or subscription type
- Service usage flags
- Any engagement metric you track

The more context you give it, the more specific the explanations and recommendations become.

---

## How the retention forecast works

ChurnIQ uses a lightweight **exponential survival model** layered on top of the churn predictions:

1. A base hazard rate is derived from the average customer tenure in your data
2. Each customer's hazard is scaled by their personal churn probability
3. The expected remaining lifetime is calculated, along with an 80% confidence interval

This gives a practical "how long will they stay?" estimate without requiring a full survival-analysis setup.

---

## Project structure

```
ChurnIQ/
├── app.py                  # Entry point, top-nav bar, page router
├── config.py               # App constants, risk bands, nav items, model registry
├── requirements.txt
├── README.md
│
├── assets/
│   └── styles.py           # Theme system (light + dark), reusable UI components
│
├── utils/
│   ├── state.py            # Session-state initialization and helpers
│   ├── data.py             # File loading, validation, preprocessing
│   ├── models.py           # Training pipeline, SHAP, retention model
│   ├── viz.py              # Plotly chart builders
│   ├── recommendations.py  # Plain-language driver explanations and actions
│   ├── reports.py          # CSV and PDF export
│   ├── snapshots.py        # Prediction snapshot save and diff logic
│   ├── actions.py          # Per-customer follow-up status tracking
│   └── benchmarks.py       # Industry benchmark data and comparison
│
├── views/                  # One module per page
│   ├── dashboard.py        # Overview, KPIs, results strip, welcome screen
│   ├── upload.py           # File upload and data validation
│   ├── analytics.py        # Segment and feature analysis
│   ├── predictions.py      # Model training, performance, customer risk list
│   ├── retention.py        # Retention duration forecasts
│   ├── explain.py          # SHAP global and per-customer explanations
│   ├── whats_changed.py    # Snapshot comparison and movement tracking
│   ├── reports.py          # CSV and PDF downloads
│   └── settings.py         # Theme toggle, session reset
│
└── data/
    └── WA_Fn-UseC_-Telco-Customer-Churn.csv   # Bundled sample dataset
```

> **Why `views/` and not `pages/`?** Streamlit auto-mounts any top-level `pages/` directory as a multi-page app with its own URL routing. Using `views/` keeps full control of navigation inside the app — one URL, one clean top nav bar.

---

## Technology

| Layer | Libraries |
|---|---|
| App framework | Streamlit |
| Data | Pandas, NumPy, OpenPyXL |
| Machine learning | scikit-learn, XGBoost, imbalanced-learn (SMOTE) |
| Explainability | SHAP |
| Visualisation | Plotly |
| Reports | ReportLab |

---

## Roadmap

- [ ] Team authentication and user accounts
- [ ] In-app AI assistant for natural-language data questions
- [ ] Automated alerts when a high-risk segment crosses a threshold
- [ ] Scheduled re-scoring and trend monitoring across uploads
- [ ] CRM integrations (HubSpot, Salesforce)
- [ ] Multi-workspace support

---

## Contributing

Contributions, bug reports, and feature requests are welcome.

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-idea`
3. Commit your changes
4. Open a pull request

---

## License

Released for educational and internal business use.  
Commercial redistribution requires permission from the project author.

---

<p align="center">
  <strong>ChurnIQ</strong> &nbsp;·&nbsp; Predict. Understand. Retain.
</p>