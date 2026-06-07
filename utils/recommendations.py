"""
ChurnIQ — Recommendation engine
================================
Translates a customer's risk score and top SHAP drivers into
plain-language business actions a non-technical user can act on.
"""

from __future__ import annotations

import pandas as pd


# ────────────────────────────────────────────────────────────────────────────
# DRIVER → ACTION RULES
# ────────────────────────────────────────────────────────────────────────────
# Maps fragments commonly seen in churn datasets to a human-friendly
# explanation and a concrete suggested action.
DRIVER_RULES: list[tuple[tuple[str, ...], str, str]] = [
    # (matchers, friendly explanation, suggested action)
    (("contract", "month-to-month"),
     "Customer is on a month-to-month contract, which is the highest-churn segment.",
     "Offer a discount in exchange for upgrading to a 1- or 2-year plan."),
    (("contract",),
     "Contract terms are influencing this customer's loyalty.",
     "Review the customer's contract length and explore longer-term offers."),
    (("tenure",),
     "Customer tenure (how long they've been with you) is shaping risk.",
     "Reach out at key tenure milestones — first 30/60/90 days are critical."),
    (("monthly", "charges"), # MonthlyCharges
     "Monthly charges are higher than average for this customer profile.",
     "Consider a loyalty discount or showcase the value being received."),
    (("total", "charges"),
     "Total spend history is influencing predicted behavior.",
     "Personalize offers based on lifetime value already contributed."),
    (("paperlessbilling", "paperless"),
     "Paperless billing customers churn at a higher rate in this dataset.",
     "Send proactive billing summaries and value-recap emails."),
    (("payment", "electronic"),
     "Electronic-check payers are an at-risk segment.",
     "Encourage auto-pay or card payment with a small incentive."),
    (("techsupport",),
     "Lack of technical support coverage is increasing churn risk.",
     "Bundle in a free trial of premium support."),
    (("onlinesecurity",),
     "Customer doesn't have online security add-ons.",
     "Offer a free trial of security services as a retention hook."),
    (("internet", "fiber"),
     "Fiber-internet customers churn more often (often pricing-related).",
     "Audit pricing vs. competitors in this customer's market."),
    (("seniorcitizen", "senior"),
     "Senior customers have specific support and pricing needs.",
     "Provide dedicated, simpler onboarding and human support."),
    (("partner",),
     "Customer is single (no partner on plan).",
     "Highlight family or referral benefits to deepen engagement."),
    (("dependents",),
     "Customer has no dependents on plan.",
     "Offer family add-on incentives to grow the relationship."),
    (("streaming",),
     "Streaming-service usage is affecting churn likelihood.",
     "Promote complementary content or bundle deals."),
    (("multiplelines",),
     "Phone-line setup is a contributing factor.",
     "Audit phone-line plan vs. typical usage for upsell/right-size."),
    (("balance",),
     "Account balance pattern signals risk.",
     "Review balance trends and offer relevant financial products."),
    (("credit",),
     "Credit/score patterns are influencing risk.",
     "Engage with credit-tier-appropriate offers."),
    (("active",),
     "Customer activity level is impacting risk.",
     "Trigger a re-engagement campaign with a personalised offer."),
    (("usage",),
     "Product usage levels indicate disengagement risk.",
     "Send a usage tips email or in-app guided tour."),
]


def explain_driver(feature_name: str) -> tuple[str, str]:
    """Find a friendly explanation + action for a feature name.

    Falls back to generic text if no rule matches.
    """
    lower = feature_name.lower().replace("_", " ").replace("-", " ")
    for matchers, why, action in DRIVER_RULES:
        if all(m in lower for m in matchers):
            return why, action

    # Fallback
    return (
        f"The '{feature_name}' attribute is influencing this customer's risk.",
        f"Review the '{feature_name}' value with your team and consider targeted outreach.",
    )


# ────────────────────────────────────────────────────────────────────────────
# RISK-LEVEL PLAYBOOKS
# ────────────────────────────────────────────────────────────────────────────
RISK_PLAYBOOKS: dict[str, list[tuple[str, str]]] = {
    "high": [
        ("Immediate personal outreach",
         "Have an account manager personally call this customer in the next 24 hours."),
        ("Retention offer",
         "Offer a meaningful incentive — 15–25% discount, plan upgrade, or service credit."),
        ("Pause-and-save option",
         "Give the customer a 'pause subscription' alternative before cancellation."),
    ],
    "medium": [
        ("Proactive check-in",
         "Send a personalized 'how can we help?' email within the next week."),
        ("Targeted loyalty offer",
         "Send a 5–10% loyalty discount tied to next-month engagement."),
        ("Onboarding refresher",
         "Highlight underused features they have already paid for."),
    ],
    "low": [
        ("Cross-sell or upsell",
         "Customer is loyal — explore relevant upgrades or add-ons."),
        ("Referral invitation",
         "Invite the customer to a referral program with rewards."),
        ("Advocacy moment",
         "Ask for a review or testimonial — they're a strong advocate."),
    ],
}


# ────────────────────────────────────────────────────────────────────────────
# PUBLIC API
# ────────────────────────────────────────────────────────────────────────────
def recommendations_for_customer(
    risk_key: str,
    top_drivers: pd.DataFrame | None = None,
) -> list[dict]:
    """Produce a structured list of recommendations.

    Each item: {title, body, severity}.
    """
    cards: list[dict] = []

    # Playbook actions for the risk level
    for title, body in RISK_PLAYBOOKS.get(risk_key, []):
        cards.append({"title": title, "body": body, "severity": risk_key})

    # Driver-specific guidance
    if top_drivers is not None and len(top_drivers) > 0:
        # Only use drivers that push toward churn
        push_churn = top_drivers[top_drivers["impact"] > 0].head(3)
        for _, drv in push_churn.iterrows():
            why, action = explain_driver(drv["feature"])
            cards.append({
                "title":    f"Driver: {_pretty_name(drv['feature'])}",
                "body":     f"{why} **Suggested action:** {action}",
                "severity": risk_key,
            })
    return cards


def fleet_recommendations(
    risk_counts: dict[str, int],
    top_drivers_global: pd.DataFrame | None = None,
) -> list[dict]:
    """High-level recommendations for the whole customer base."""
    cards: list[dict] = []
    total = sum(risk_counts.values()) or 1

    high = risk_counts.get("High Risk", 0)
    med = risk_counts.get("Medium Risk", 0)

    if high / total > 0.20:
        cards.append({
            "title": "High-risk customers exceed 20% of your base",
            "body": (
                "This is a strong warning signal. Prioritize a "
                "company-wide retention sprint focused on the high-risk segment."
            ),
            "severity": "high",
        })
    elif high / total > 0.10:
        cards.append({
            "title": "High-risk customers need urgent attention",
            "body": (
                f"{high:,} customers are at high risk of leaving. Assign "
                "account managers to begin outreach this week."
            ),
            "severity": "high",
        })

    if med / total > 0.30:
        cards.append({
            "title": "A large medium-risk segment exists",
            "body": (
                "Many customers sit on the fence. Run a loyalty campaign "
                "(small discount or feature unlock) to nudge them back."
            ),
            "severity": "medium",
        })

    # Driver-level fleet recommendations
    if top_drivers_global is not None and len(top_drivers_global) > 0:
        for _, drv in top_drivers_global.head(3).iterrows():
            why, action = explain_driver(drv["feature"])
            cards.append({
                "title": f"Across your base: {_pretty_name(drv['feature'])}",
                "body":  f"{why} {action}",
                "severity": "medium",
            })

    if not cards:
        cards.append({
            "title": "Your customer base looks healthy",
            "body": "Most customers are predicted to stay. Maintain current "
                    "service quality and look for upsell opportunities.",
            "severity": "low",
        })
    return cards


def _pretty_name(feature: str) -> str:
    """Turn an encoded feature name into something readable."""
    return (feature.replace("_", " ")
                   .replace("  ", " ")
                   .strip()
                   .title())
