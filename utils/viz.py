"""
ChurnIQ — Visualization helpers
===============================
All charts use Plotly so they're interactive in the browser
and theme-aware via the active palette.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from assets.styles import get_theme


# FIX BUG-001..014: stable, descriptive keys for every st.plotly_chart call.
# Streamlit auto-generates element IDs by hashing the figure spec, so two
# structurally identical charts collide (StreamlitDuplicateElementId). Passing
# an explicit, unique key= prevents that. Keys are deterministic (not uuid/
# timestamp) so they stay stable across reruns.
def _chart_key(*parts: str) -> str:
    return "chart_" + "_".join(
        str(p).lower().replace(" ", "_") for p in parts
    )


# ────────────────────────────────────────────────────────────────────────────
# COMMON LAYOUT
# ────────────────────────────────────────────────────────────────────────────
def _apply_theme(fig: go.Figure, title: str | None = None, height: int = 380) -> go.Figure:
    """Apply the active theme to a Plotly figure."""
    t = get_theme()
    fig.update_layout(
        title={"text": title, "x": 0.01, "xanchor": "left",
               "font": {"size": 16, "color": t["text"], "family": "Inter"}}
              if title else None,
        paper_bgcolor=t["plot_bg"],
        plot_bgcolor=t["plot_bg"],
        font={"color": t["text"], "family": "Inter", "size": 12},
        margin={"l": 40, "r": 20, "t": 50 if title else 20, "b": 40},
        height=height,
        legend={"bgcolor": "rgba(0,0,0,0)",
                "bordercolor": t["border"], "borderwidth": 0,
                "font": {"color": t["text"]}},
        hoverlabel={"bgcolor": t["surface"], "font_color": t["text"],
                    "bordercolor": t["border"]},
    )
    fig.update_xaxes(gridcolor=t["plot_grid"], zerolinecolor=t["plot_grid"],
                     linecolor=t["border"], color=t["text"])
    fig.update_yaxes(gridcolor=t["plot_grid"], zerolinecolor=t["plot_grid"],
                     linecolor=t["border"], color=t["text"])
    return fig


# ────────────────────────────────────────────────────────────────────────────
# DISTRIBUTION CHARTS
# ────────────────────────────────────────────────────────────────────────────
def churn_donut(churn_rate: float) -> go.Figure:
    """Donut chart showing churned vs retained share."""
    t = get_theme()
    churned = churn_rate
    retained = 1 - churned
    fig = go.Figure(go.Pie(
        labels=["Likely to leave", "Likely to stay"],
        values=[churned, retained],
        hole=0.65,
        marker={"colors": [t["danger"], t["success"]],
                "line": {"color": t["plot_bg"], "width": 3}},
        textinfo="label+percent",
        textfont={"size": 13, "color": t["text"]},
    ))
    fig.update_layout(
        annotations=[{
            "text": f"<b>{churned*100:.1f}%</b><br><span style='font-size:11px;color:{t['text_muted']}'>Churn Rate</span>",
            "x": 0.5, "y": 0.5, "showarrow": False,
            "font": {"size": 22, "color": t["text"]},
        }],
        showlegend=True, legend={"orientation": "h", "y": -0.1},
    )
    return _apply_theme(fig, height=340)


def churn_by_category(
    df: pd.DataFrame, col: str, target: str, target_pos_label=1
) -> go.Figure:
    """Bar chart showing churn rate per category in `col`."""
    grouped = (
        df.assign(_t=(df[target] == target_pos_label).astype(int))
          .groupby(col)["_t"].mean()
          .sort_values(ascending=False)
          .reset_index()
          .rename(columns={"_t": "Churn Rate"})
    )
    grouped["Churn Rate"] *= 100
    t = get_theme()
    fig = px.bar(
        grouped, x=col, y="Churn Rate",
        color="Churn Rate",
        color_continuous_scale=[[0, t["success"]], [0.5, t["warning"]], [1, t["danger"]]],
    )
    fig.update_traces(hovertemplate="<b>%{x}</b><br>Churn rate: %{y:.1f}%<extra></extra>")
    fig.update_layout(coloraxis_showscale=False, yaxis_title="Churn Rate (%)")
    return _apply_theme(fig, title=f"Churn rate by {col}")


def numeric_distribution(df: pd.DataFrame, col: str, target: str) -> go.Figure:
    """Overlaid histograms showing how a numeric feature differs by churn."""
    t = get_theme()
    fig = go.Figure()
    for label, val, color in [("Stayed", 0, t["success"]),
                              ("Churned", 1, t["danger"])]:
        sub = df.loc[df[target] == val, col]
        fig.add_trace(go.Histogram(
            x=sub, name=label, opacity=0.7,
            marker={"color": color, "line": {"width": 0}},
            nbinsx=30,
        ))
    fig.update_layout(barmode="overlay",
                      xaxis_title=col, yaxis_title="Customers")
    return _apply_theme(fig, title=f"{col} — distribution by outcome")


# ────────────────────────────────────────────────────────────────────────────
# MODEL EVALUATION CHARTS
# ────────────────────────────────────────────────────────────────────────────
def roc_curves(roc_data: dict[str, dict]) -> go.Figure:
    """Compare ROC curves across models.

    roc_data: { model_name: {"fpr": .., "tpr": .., "auc": ..} }
    """
    t = get_theme()
    fig = go.Figure()
    colors = t["chart_palette"]
    for i, (name, d) in enumerate(roc_data.items()):
        fig.add_trace(go.Scatter(
            x=d["fpr"], y=d["tpr"], mode="lines",
            name=f"{name} (AUC {d['auc']:.3f})",
            line={"color": colors[i % len(colors)], "width": 2.5},
        ))
    fig.add_trace(go.Scatter(
        x=[0, 1], y=[0, 1], mode="lines",
        line={"color": t["text_dim"], "dash": "dash", "width": 1},
        name="Random",
    ))
    fig.update_layout(xaxis_title="False positive rate",
                      yaxis_title="True positive rate")
    return _apply_theme(fig, title="Model accuracy comparison", height=400)


def metric_comparison(metrics_df: pd.DataFrame) -> go.Figure:
    """Side-by-side metric bars for each trained model."""
    t = get_theme()
    fig = px.bar(metrics_df, x="Model", y="Score", color="Metric",
                 barmode="group",
                 color_discrete_sequence=t["chart_palette"])
    fig.update_traces(marker={"line": {"width": 0}})
    fig.update_layout(yaxis_range=[0, 1])
    return _apply_theme(fig, title="Performance across all metrics", height=400)


def confusion_heatmap(cm: np.ndarray, model_name: str) -> go.Figure:
    t = get_theme()
    fig = px.imshow(
        cm,
        labels=dict(x="Predicted", y="Actual", color="Customers"),
        x=["Stayed", "Churned"], y=["Stayed", "Churned"],
        text_auto=True, aspect="auto",
        color_continuous_scale=[[0, t["surface"]], [1, t["brand"]]],
    )
    fig.update_traces(textfont={"size": 16, "color": t["text"]})
    return _apply_theme(fig, title=f"{model_name} — outcomes breakdown", height=340)


# ────────────────────────────────────────────────────────────────────────────
# SHAP-RELATED CHARTS (via plotly so they match the theme)
# ────────────────────────────────────────────────────────────────────────────
def _humanize(name: str) -> str:
    """Turn a raw model feature name into something a business user reads."""
    s = str(name)
    # one-hot encoded columns look like "Contract_Month-to-month"
    if "_" in s:
        base, _, val = s.partition("_")
        base = base.replace("_", " ").strip().title()
        val = val.replace("_", " ").strip()
        return f"{base}: {val}" if val else base
    return s.replace("_", " ").strip().title()


def feature_importance_bar(importance_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar of global feature importance, business-friendly."""
    t = get_theme()
    df = importance_df.sort_values("importance").copy()
    df["label"] = df["feature"].map(_humanize)
    # normalize to a 0-100 "relative influence" scale that reads more clearly
    mx = df["importance"].max() or 1.0
    df["influence"] = (df["importance"] / mx * 100).round(0)
    fig = px.bar(
        df, x="influence", y="label", orientation="h",
        color="influence",
        color_continuous_scale=[[0, t["brand_alt"]], [1, t["brand"]]],
    )
    fig.update_traces(
        hovertemplate="<b>%{y}</b><br>Relative influence: %{x:.0f} / 100<extra></extra>",
        marker={"line": {"width": 0}},
        text=df["influence"].map(lambda v: f"{v:.0f}"),
        textposition="outside",
        cliponaxis=False,
    )
    fig.update_layout(
        xaxis_title="Relative influence on churn (100 = strongest)",
        yaxis_title="",
        coloraxis_showscale=False,
        margin={"r": 40},
    )
    return _apply_theme(fig, title="What matters most when predicting churn",
                        height=max(360, 30 * len(df)))


def waterfall_explain(row: pd.DataFrame) -> go.Figure:
    """Per-customer waterfall: how each factor pushes the prediction."""
    t = get_theme()
    data = row.copy()
    data["label"] = data["feature"].map(_humanize)
    # order so the biggest pushes sit at the top
    data = data.reindex(data["impact"].abs().sort_values().index)
    fig = go.Figure(go.Waterfall(
        orientation="h",
        measure=["relative"] * len(data),
        y=data["label"].tolist(),
        x=data["impact"].tolist(),
        text=[("Raises risk " if v > 0 else "Lowers risk ") + f"{abs(v):.2f}"
              for v in data["impact"]],
        textposition="outside",
        decreasing={"marker": {"color": t["success"]}},
        increasing={"marker": {"color": t["danger"]}},
        connector={"line": {"color": t["border_strong"], "width": 1}},
    ))
    fig.update_layout(
        showlegend=False,
        xaxis_title="← Lowers churn risk        Raises churn risk →",
        margin={"r": 60},
    )
    return _apply_theme(fig, title="Why this customer scored the way they did",
                        height=400)


# ────────────────────────────────────────────────────────────────────────────
# RISK / RETENTION
# ────────────────────────────────────────────────────────────────────────────
def risk_distribution(probabilities: np.ndarray) -> go.Figure:
    """Histogram of churn-probability scores across the customer base."""
    t = get_theme()
    fig = go.Figure(go.Histogram(
        x=probabilities * 100, nbinsx=30,
        marker={"color": t["brand"], "line": {"width": 0}},
    ))
    fig.update_layout(xaxis_title="Churn probability (%)",
                      yaxis_title="Customers")
    return _apply_theme(fig, title="How risk is spread across your customer base",
                        height=340)


def risk_band_breakdown(counts: dict[str, int]) -> go.Figure:
    """Donut showing how many customers fall into each risk band."""
    t = get_theme()
    color_map = {"Low Risk":    t["risk_low"],
                 "Medium Risk": t["risk_medium"],
                 "High Risk":   t["risk_high"]}
    fig = go.Figure(go.Pie(
        labels=list(counts.keys()),
        values=list(counts.values()),
        hole=0.55,
        marker={"colors": [color_map[k] for k in counts.keys()],
                "line": {"color": t["plot_bg"], "width": 3}},
        textinfo="label+value",
        textfont={"color": t["text"]},
    ))
    fig.update_layout(showlegend=True,
                      legend={"orientation": "h", "y": -0.1})
    return _apply_theme(fig, height=340)


def retention_timeline(df: pd.DataFrame) -> go.Figure:
    """Bar chart of estimated customer lifetime by risk band."""
    t = get_theme()
    color_map = {"Low Risk":    t["risk_low"],
                 "Medium Risk": t["risk_medium"],
                 "High Risk":   t["risk_high"]}
    fig = px.bar(
        df, x="Risk Band", y="Average Months",
        color="Risk Band", color_discrete_map=color_map,
    )
    fig.update_traces(
        hovertemplate="<b>%{x}</b><br>Avg expected: %{y:.1f} months<extra></extra>",
        marker={"line": {"width": 0}},
    )
    fig.update_layout(showlegend=False, yaxis_title="Expected months active")
    return _apply_theme(fig, title="Expected customer lifetime by risk band",
                        height=340)
