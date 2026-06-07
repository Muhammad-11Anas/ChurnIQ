# ChurnIQ

### Predict. Understand. Retain.

ChurnIQ is a modern, business-friendly AI platform that transforms raw customer data into clear answers about **who is likely to leave, why, when, and what to do about it** — without requiring users to write a single line of code.

Designed for business owners, marketing teams, customer-success managers, analysts, and decision-makers, ChurnIQ combines machine learning, explainable AI, customer analytics, and retention forecasting into a single intuitive experience.

---

## Repository

**GitHub Repository**

https://github.com/Muhammad-11Anas/ChurnIQ

Clone the project locally:

```bash
git clone https://github.com/Muhammad-11Anas/ChurnIQ.git
cd ChurnIQ
```

---

## Features

| Capability                        | What you get                                                                               |
| --------------------------------- | ------------------------------------------------------------------------------------------ |
| **Drag-and-drop upload**          | Import CSV or Excel files with automatic column detection and target-variable suggestions. |
| **Automatic data cleaning**       | Missing values, duplicates, encoding, and scaling handled automatically.                   |
| **Customer analytics**            | Interactive dashboards with plain-English business insights.                               |
| **Industry benchmark comparison** | Compare your churn rate against common industry benchmarks.                                |
| **Automatic model selection**     | Logistic Regression, Random Forest, and XGBoost are evaluated automatically.               |
| **Class imbalance handling**      | Uses SMOTE when available and intelligent class-weighting as a fallback.                   |
| **Risk segmentation**             | Categorizes customers into Low, Medium, and High churn-risk groups.                        |
| **Confidence scoring**            | Displays prediction confidence alongside churn probabilities.                              |
| **Retention forecasting**         | Estimates how long customers are likely to remain active.                                  |
| **Explainable AI (SHAP)**         | Understand exactly why a prediction was made.                                              |
| **Personalized recommendations**  | Provides targeted retention strategies based on churn drivers.                             |
| **Prediction tracking**           | Compare snapshots over time and identify customers moving into higher-risk segments.       |
| **PDF customer briefs**           | Generate polished one-page reports for individual customers.                               |
| **Executive reporting**           | Export CSV prediction lists and PDF summaries.                                             |
| **Modern UI**                     | Clean interface with support for both light and dark themes.                               |

---

## Project Structure

```text
ChurnIQ/
├── app.py                  # Application entry point
├── config.py               # Constants, risk bands, model registry
├── requirements.txt
├── README.md
│
├── assets/
│   └── styles.py           # Theme system and UI styling
│
├── utils/
│   ├── state.py            # Session-state management
│   ├── data.py             # Loading, validation, preprocessing
│   ├── models.py           # Training pipeline and retention model
│   ├── viz.py              # Visualization helpers
│   ├── recommendations.py  # Retention recommendations
│   └── reports.py          # CSV and PDF generation
│
├── views/
│   ├── dashboard.py
│   ├── upload.py
│   ├── analytics.py
│   ├── predictions.py
│   ├── retention.py
│   ├── explain.py
│   ├── reports.py
│   └── settings.py
│
├── data/                   # Sample datasets
├── models/                 # Stored model artifacts
└── reports/                # Generated reports
```

> **Why `views/` instead of `pages/`?**
> Streamlit automatically mounts a top-level `pages/` directory as a multi-page application. Using `views/` allows ChurnIQ to maintain complete control over navigation and routing.

---

## Getting Started

### Prerequisites

* Python 3.10 – 3.12
* pip

### Installation

```bash
git clone https://github.com/Muhammad-11Anas/ChurnIQ.git
cd ChurnIQ

python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### Run the Application

```bash
streamlit run app.py
```

The application will launch locally at:

```text
http://localhost:8501
```

---

## Quick Start

To explore the application immediately:

1. Launch ChurnIQ.
2. Open the **Upload Data** page.
3. Click **Try a Sample Dataset**.
4. Load the bundled Telco Customer Churn dataset.
5. Train the prediction models.
6. Explore analytics, explanations, retention forecasts, and recommendations.

---

## Bring Your Own Data

ChurnIQ supports both CSV and Excel files.

The dataset should contain a churn indicator column such as:

* Yes / No
* True / False
* 1 / 0
* Churned / Active

The application attempts to detect the churn column automatically, although users can manually select it if necessary.

### Recommended Columns

For richer insights, include:

* Customer tenure
* Signup date
* Monthly spend
* Subscription type
* Service usage metrics
* Engagement indicators
* Customer demographics (where appropriate)

---

## How Retention Forecasting Works

ChurnIQ uses a lightweight exponential survival-model approach layered on top of churn predictions.

### Process

1. Calculate a baseline hazard rate from customer tenure.
2. Adjust hazard rates using predicted churn probabilities.
3. Estimate expected remaining lifetime.
4. Generate an 80% confidence interval.

This provides a practical estimate of how long a customer is likely to remain active without requiring a full survival-analysis workflow.

---

## Technology Stack

### Core Framework

* Python
* Streamlit

### Data Processing

* Pandas
* NumPy

### Machine Learning

* Scikit-learn
* XGBoost
* Imbalanced-learn (SMOTE)

### Explainability

* SHAP

### Visualization

* Plotly

### Reporting

* ReportLab
* OpenPyXL

---

## Use Cases

ChurnIQ can be used by:

* Subscription businesses
* SaaS companies
* Telecommunications providers
* E-commerce platforms
* Financial services organizations
* Membership programs
* Customer-success teams
* Marketing and retention departments

---

## Roadmap

Future enhancements may include:

* User authentication
* Team collaboration
* AI-powered data assistant
* Natural-language customer queries
* Automated churn alerts
* Multi-workspace support
* Historical trend monitoring
* CRM integrations
* Scheduled reporting

---

## Contributing

Contributions, bug reports, feature requests, and improvements are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Submit a pull request.

---

## License

This project is provided for learning, experimentation, and business use.

Users are welcome to clone, modify, and run the software for their own purposes. Attribution to the original project is appreciated.

---

<p align="center">
  <strong>ChurnIQ</strong><br>
  Predict. Understand. Retain.
</p>
