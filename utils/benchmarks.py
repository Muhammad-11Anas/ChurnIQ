"""
ChurnIQ — Industry benchmarks
=============================
Reference churn rates by industry, with comparison helpers.

The numbers below are reasonable widely-cited industry ranges. They are
deliberately conservative and presented as ranges rather than single
points, so users understand the comparison is contextual.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Benchmark:
    industry: str
    typical_min: float   # percent
    typical_max: float
    notes: str


# Industry benchmarks — monthly churn for B2C, annual for B2B/enterprise
INDUSTRY_BENCHMARKS: list[Benchmark] = [
    Benchmark("Telecom & ISP",                       18.0, 35.0,
              "Highly competitive market with low switching costs."),
    Benchmark("SaaS — SMB",                          5.0,  7.0,
              "Smaller customers churn faster than enterprise."),
    Benchmark("SaaS — Mid-market",                   3.0,  5.0,
              "Annual contracts dampen churn."),
    Benchmark("SaaS — Enterprise",                   1.0,  3.0,
              "Multi-year contracts and high switching cost."),
    Benchmark("Streaming / media",                  20.0, 45.0,
              "Content cycles drive seasonal churn."),
    Benchmark("Banking / financial services",       12.0, 25.0,
              "Sticky once trust is established."),
    Benchmark("E-commerce subscription",            10.0, 20.0,
              "Box-of-the-month models see high attrition."),
    Benchmark("Health & fitness apps",              25.0, 50.0,
              "Most cancel within the first 3 months."),
    Benchmark("Education / learning",                8.0, 15.0,
              "Cohort completion drives natural attrition."),
]


def closest_benchmark(industry_hint: str = "Telecom & ISP") -> Benchmark:
    """Return the named benchmark, falling back to Telecom for the bundled sample."""
    for b in INDUSTRY_BENCHMARKS:
        if b.industry.lower() == industry_hint.lower():
            return b
    return INDUSTRY_BENCHMARKS[0]


def compare_to_benchmark(your_rate_pct: float, benchmark: Benchmark) -> dict:
    """Compare a customer's churn rate to a benchmark and return a friendly
    verdict structure ready for the dashboard.

    Returns
    -------
    dict with keys:
      - status:   'below' | 'within' | 'above'
      - headline: short status line
      - detail:   one-sentence elaboration
      - delta_pp: percentage-points difference from band edge (0 if within)
    """
    if your_rate_pct < benchmark.typical_min:
        delta = benchmark.typical_min - your_rate_pct
        return {
            "status":   "below",
            "headline": "Below industry range",
            "detail":   (f"Your churn rate is {your_rate_pct:.1f}%, which is "
                         f"{delta:.1f} percentage points below the typical "
                         f"{benchmark.industry} range of "
                         f"{benchmark.typical_min:.0f}–{benchmark.typical_max:.0f}%. "
                         f"You are doing better than most."),
            "delta_pp": -delta,
        }
    if your_rate_pct > benchmark.typical_max:
        delta = your_rate_pct - benchmark.typical_max
        return {
            "status":   "above",
            "headline": "Above industry range",
            "detail":   (f"Your churn rate is {your_rate_pct:.1f}%, which is "
                         f"{delta:.1f} percentage points above the typical "
                         f"{benchmark.industry} range of "
                         f"{benchmark.typical_min:.0f}–{benchmark.typical_max:.0f}%. "
                         f"There is significant room for improvement."),
            "delta_pp": delta,
        }
    return {
        "status":   "within",
        "headline": "Within industry range",
        "detail":   (f"Your churn rate of {your_rate_pct:.1f}% falls within the "
                     f"typical {benchmark.industry} range of "
                     f"{benchmark.typical_min:.0f}–{benchmark.typical_max:.0f}%. "
                     f"You are performing in line with peers."),
        "delta_pp": 0.0,
    }
