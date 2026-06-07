"""
ChurnIQ — Styling
=================
Two carefully tuned themes (light & dark) with a SaaS-grade
visual system: soft surfaces, generous spacing, modern typography.
"""

import streamlit as st


# ────────────────────────────────────────────────────────────────────────────
# THEME PALETTES
# ────────────────────────────────────────────────────────────────────────────
THEMES = {
    "light": {
        # Surfaces
        "bg":            "#F7F8FB",   # page background
        "surface":       "#FFFFFF",   # cards
        "surface_alt":   "#F1F3F8",   # sub-surfaces
        "sidebar_bg":    "#FFFFFF",
        "border":        "#E5E7EB",
        "border_strong": "#D1D5DB",

        # Text
        "text":          "#0F172A",
        "text_muted":    "#475569",
        "text_dim":      "#94A3B8",

        # Brand / status
        "brand":         "#4F46E5",   # indigo
        "brand_alt":     "#7C3AED",   # violet
        "accent":        "#06B6D4",   # cyan
        "success":       "#10B981",
        "warning":       "#F59E0B",
        "danger":        "#EF4444",

        # Risk colors
        "risk_low":      "#10B981",
        "risk_medium":   "#F59E0B",
        "risk_high":     "#EF4444",

        # Charts
        "plot_bg":       "#FFFFFF",
        "plot_grid":     "#E5E7EB",
        "chart_palette": ["#4F46E5", "#06B6D4", "#10B981", "#F59E0B",
                          "#EF4444", "#8B5CF6", "#EC4899", "#14B8A6"],
    },
    "dark": {
        "bg":            "#0B1220",
        "surface":       "#111827",
        "surface_alt":   "#1F2937",
        "sidebar_bg":    "#0F172A",
        "border":        "#1F2937",
        "border_strong": "#374151",

        "text":          "#F1F5F9",
        "text_muted":    "#94A3B8",
        "text_dim":      "#64748B",

        "brand":         "#818CF8",
        "brand_alt":     "#A78BFA",
        "accent":        "#22D3EE",
        "success":       "#34D399",
        "warning":       "#FBBF24",
        "danger":        "#F87171",

        "risk_low":      "#34D399",
        "risk_medium":   "#FBBF24",
        "risk_high":     "#F87171",

        "plot_bg":       "#111827",
        "plot_grid":     "#1F2937",
        "chart_palette": ["#818CF8", "#22D3EE", "#34D399", "#FBBF24",
                          "#F87171", "#A78BFA", "#F472B6", "#2DD4BF"],
    },
}


def get_theme() -> dict:
    """Return the active theme palette (default: light)."""
    mode = st.session_state.get("theme_mode", "light")
    return THEMES[mode]


# ────────────────────────────────────────────────────────────────────────────
# CSS — one self-contained sheet built from the active palette
# ────────────────────────────────────────────────────────────────────────────
def inject_css() -> None:
    """Inject the global CSS for the current theme."""
    t = get_theme()
    st.markdown(
        f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* hide Streamlit's default chrome BUT keep the top header + sidebar expand
   control fully visible and clickable */
#MainMenu, footer {{ visibility: hidden; }}
/* Deploy button + toolbar only — never the whole header */
.stDeployButton,
[data-testid="stToolbar"],
[data-testid="stToolbarActions"],
[data-testid="stDeployButton"],
.stAppDeployButton,
[data-testid="stStatusWidget"] {{
    display: none !important;
}}
/* Keep the header bar minimal — Streamlit chrome hidden, sidebar removed */
header[data-testid="stHeader"] {{
    background: transparent !important;
    height: auto !important;
    min-height: 0 !important;
}}

/* base */
html, body, [class*="css"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: {t['text']};
}}
/* Override Streamlit's own theme CSS variables so EVERY native widget
   (including ones we don't target individually) inherits the active theme.
   This is what fixes the "input box stays light in dark mode" problem at
   the root, since native widgets read these variables. */
:root, .stApp {{
    --background-color: {t['bg']};
    --secondary-background-color: {t['surface']};
    --text-color: {t['text']};
    --primary-color: {t['brand']};
    --font: 'Inter', sans-serif;
}}
.stApp {{ background: {t['bg']} !important; color: {t['text']}; }}
.main .block-container {{
    padding: 1.2rem 2.5rem 4rem 2.5rem;
    max-width: 1400px;
}}

/* typography */
h1, h2, h3, h4, h5 {{
    color: {t['text']} !important;
    font-weight: 700;
    letter-spacing: -0.01em;
}}
h1 {{ font-size: 2rem; }}
h2 {{ font-size: 1.4rem; margin-top: 1.4rem; }}
h3 {{ font-size: 1.1rem; }}
p, li, label, span {{ color: {t['text']}; line-height: 1.6; }}

/* PAGE TITLE BLOCK */
.page-title {{
    font-size: 1.85rem;
    font-weight: 700;
    color: {t['text']};
    margin: 0 0 0.35rem 0;
    letter-spacing: -0.02em;
}}
.page-sub {{
    color: {t['text_muted']};
    font-size: 1rem;
    margin: 0 0 1.5rem 0;
}}

/* CARDS */
.card {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 14px;
    padding: 1.4rem 1.5rem;
    margin: 0.6rem 0;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
}}
.card-tight {{ padding: 1rem 1.2rem; }}
.card h3 {{ margin-top: 0; }}
.card-title {{
    font-weight: 600;
    font-size: 0.95rem;
    color: {t['text']};
    margin: 0 0 0.4rem 0;
}}
.card-sub {{
    color: {t['text_muted']};
    font-size: 0.88rem;
    margin: 0;
}}

/* KPI METRICS */
[data-testid="stMetric"] {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 14px;
    padding: 1.1rem 1.2rem;
    box-shadow: 0 1px 2px rgba(15,23,42,0.04);
    transition: transform .15s ease, box-shadow .15s ease, border-color .15s ease;
}}
[data-testid="stMetric"]:hover {{
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(15,23,42,0.08);
    border-color: {t['brand']};
}}
[data-testid="stMetricLabel"] {{
    color: {t['text_muted']} !important;
    font-size: 0.78rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}}
[data-testid="stMetricValue"] {{
    color: {t['text']} !important;
    font-size: 1.75rem;
    font-weight: 700;
}}
[data-testid="stMetricDelta"] {{ font-size: 0.8rem; }}

/* BUTTONS */
.stButton > button {{
    background: linear-gradient(135deg, {t['brand']} 0%, {t['brand_alt']} 100%);
    color: #ffffff !important;
    border: none;
    border-radius: 10px;
    padding: 0.55rem 1.4rem;
    font-weight: 600;
    font-size: 0.9rem;
    transition: transform .12s ease, box-shadow .12s ease;
    box-shadow: 0 1px 2px rgba(79,70,229,0.25);
}}
.stButton > button:hover {{
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(79,70,229,0.30);
}}
.stDownloadButton > button {{
    background: {t['surface']};
    color: {t['text']} !important;
    border: 1px solid {t['border_strong']};
    border-radius: 10px;
    padding: 0.5rem 1.2rem;
    font-weight: 500;
}}

/* SIDEBAR — fully removed from the UI (navigation is now the top bar) */
section[data-testid="stSidebar"] {{
    display: none !important;
}}

/* ===================================================================
   TOP NAVIGATION BAR
   =================================================================== */
.topbar-brand {{
    display: flex;
    align-items: baseline;
    gap: 0.6rem;
    padding-top: 0.2rem;
}}
.topbar-logo {{
    font-size: 1.5rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    background: linear-gradient(135deg, {t['brand']} 0%, {t['brand_alt']} 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}}
.topbar-tag {{
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: {t['text_dim']};
}}
.topbar-status-row {{
    display: flex;
    gap: 1.2rem;
    justify-content: flex-end;
    align-items: center;
    padding-top: 0.5rem;
}}
.topbar-status {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.8rem;
    color: {t['text_muted']};
    font-weight: 500;
}}
.topbar-dot {{
    width: 8px; height: 8px; border-radius: 50%;
    display: inline-block;
}}
.topbar-divider {{
    height: 1px;
    background: {t['border']};
    margin: 0.4rem 0 1.5rem 0;
}}

/* Horizontal nav radio styled as a segmented tab bar */
.stRadio[role="radiogroup"], div[data-testid="stHorizontalBlock"] .stRadio {{
    margin-top: 0.4rem;
}}
/* the horizontal radio row */
div.stRadio > div[role="radiogroup"] {{
    gap: 0.3rem !important;
    flex-wrap: wrap !important;
}}
div.stRadio > div[role="radiogroup"] > label {{
    padding: 0.45rem 1rem !important;
    border-radius: 9px !important;
    border: 1px solid transparent !important;
    transition: background .15s, color .15s, border-color .15s !important;
    color: {t['text_muted']} !important;
    font-weight: 500 !important;
    margin: 0 !important;
    cursor: pointer !important;
}}
div.stRadio > div[role="radiogroup"] > label:hover {{
    background: {t['surface_alt']} !important;
    color: {t['text']} !important;
}}
/* active tab */
div.stRadio > div[role="radiogroup"] > label:has(input:checked) {{
    background: linear-gradient(135deg, {t['brand']} 0%, {t['brand_alt']} 100%) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px {t['brand']}40 !important;
}}
div.stRadio > div[role="radiogroup"] > label:has(input:checked) * {{
    color: #FFFFFF !important;
}}
/* hide the radio dot — the pill highlight is the indicator */
div.stRadio > div[role="radiogroup"] > label > div:first-child {{
    display: none !important;
}}
/* keep the navigation radio above the status buttons visually distinct */
section[data-testid="stSidebar"] button[kind] p {{
    font-size: 0.8rem !important;
    font-weight: 500 !important;
}}

/* SIDEBAR NAV (custom button-style) */
.nav-item {{
    display: flex;
    align-items: center;
    gap: 0.7rem;
    padding: 0.65rem 0.85rem;
    border-radius: 9px;
    color: {t['text_muted']};
    font-weight: 500;
    font-size: 0.92rem;
    margin: 0.18rem 0;
    cursor: pointer;
    transition: background .12s, color .12s;
}}
.nav-item:hover {{
    background: {t['surface_alt']};
    color: {t['text']};
}}
.nav-item.active {{
    background: linear-gradient(135deg,
        {t['brand']}1f 0%, {t['brand_alt']}1f 100%);
    color: {t['brand']};
    font-weight: 600;
}}

/* BRAND LOGO BLOCK */
.brand-block {{
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
    padding: 0.5rem 0.25rem 1.3rem 0.25rem;
    border-bottom: 1px solid {t['border']};
    margin-bottom: 1rem;
}}
.brand-logo {{
    font-size: 1.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, {t['brand']} 0%, {t['brand_alt']} 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
    letter-spacing: -0.02em;
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
}}
.brand-logo::before {{
    content: "";
    display: inline-block;
    width: 24px;
    height: 24px;
    border-radius: 7px;
    background: linear-gradient(135deg, {t['brand']} 0%, {t['brand_alt']} 100%);
    box-shadow: 0 2px 6px {t['brand']}40;
    flex-shrink: 0;
}}
.brand-tag {{
    color: {t['text_muted']};
    font-size: 0.78rem;
    font-weight: 500;
    letter-spacing: 0.04em;
}}

/* RISK BADGES */
.risk-badge {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.3rem 0.8rem;
    border-radius: 999px;
    font-weight: 600;
    font-size: 0.82rem;
}}
.risk-low    {{ background: {t['risk_low']}1f;    color: {t['risk_low']}; }}
.risk-medium {{ background: {t['risk_medium']}1f; color: {t['risk_medium']}; }}
.risk-high   {{ background: {t['risk_high']}1f;   color: {t['risk_high']}; }}

/* CONFIDENCE PILLS — traffic-light style */
.confidence-pill {{
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-weight: 600;
    font-size: 0.75rem;
    letter-spacing: 0.01em;
}}
.confidence-pill::before {{
    content: "";
    display: inline-block;
    width: 6px; height: 6px;
    border-radius: 50%;
    background: currentColor;
}}
.conf-low    {{ background: {t['risk_low']}1f;    color: {t['risk_low']}; }}
.conf-medium {{ background: {t['risk_medium']}1f; color: {t['risk_medium']}; }}
.conf-high   {{ background: {t['risk_high']}1f;   color: {t['risk_high']}; }}

/* INSIGHT CALLOUT */
.insight {{
    background: linear-gradient(135deg,
        {t['brand']}10 0%, {t['accent']}10 100%);
    border-left: 3px solid {t['brand']};
    border-radius: 10px;
    padding: 0.85rem 1.1rem;
    margin: 0.6rem 0;
    color: {t['text']};
    font-size: 0.92rem;
    display: flex;
    align-items: flex-start;
    gap: 0.85rem;
}}
.insight strong {{ color: {t['brand']}; }}
.insight-label {{
    color: {t['brand']};
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.18rem 0.55rem;
    background: {t['brand']}1c;
    border-radius: 999px;
    flex-shrink: 0;
    line-height: 1.6;
}}
.insight-body {{ flex: 1; line-height: 1.55; }}

/* RECOMMENDATION CARD */
.rec-card {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-left: 4px solid {t['brand']};
    border-radius: 12px;
    padding: 1.1rem 1.3rem;
    margin: 0.7rem 0;
}}
.rec-card-title {{
    font-weight: 700;
    color: {t['text']};
    font-size: 1rem;
    margin: 0 0 0.4rem 0;
}}
.rec-card-body {{
    color: {t['text_muted']};
    font-size: 0.9rem;
    margin: 0;
}}
.rec-card.high   {{ border-left-color: {t['risk_high']}; }}
.rec-card.medium {{ border-left-color: {t['risk_medium']}; }}
.rec-card.low    {{ border-left-color: {t['risk_low']}; }}

/* TABS */
.stTabs [data-baseweb="tab-list"] {{
    gap: 4px;
    border-bottom: 1px solid {t['border']};
    background: transparent;
}}
.stTabs [data-baseweb="tab"] {{
    background: transparent;
    color: {t['text_muted']};
    font-weight: 500;
    font-size: 0.92rem;
    padding: 0.65rem 1.1rem;
    border: none;
}}
.stTabs [aria-selected="true"] {{
    color: {t['brand']} !important;
    border-bottom: 2px solid {t['brand']};
}}

/* ===================================================================
   FORM CONTROLS — full dark-mode coverage
   Streamlit wraps every input in nested BaseWeb divs that carry their
   own background. Targeting only `input` leaves the wrapper light, so
   we paint EVERY layer: the BaseWeb container, the base-input, and the
   raw <input>/<textarea> element itself.
   =================================================================== */

/* Text / number / date / password inputs — all wrapper layers */
.stTextInput div[data-baseweb="input"],
.stTextInput div[data-baseweb="base-input"],
.stNumberInput div[data-baseweb="input"],
.stNumberInput div[data-baseweb="base-input"],
.stDateInput div[data-baseweb="input"],
.stTextArea div[data-baseweb="base-input"],
.stTextArea div[data-baseweb="textarea"] {{
    background: {t['surface']} !important;
    border-color: {t['border_strong']} !important;
}}

/* The actual editable element */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea {{
    background: {t['surface']} !important;
    color: {t['text']} !important;
    -webkit-text-fill-color: {t['text']} !important;
    caret-color: {t['text']} !important;
    border-radius: 8px !important;
}}

/* outer field border */
.stTextInput > div > div,
.stNumberInput > div > div,
.stDateInput > div > div {{
    border-radius: 8px !important;
}}

/* number-input +/- stepper buttons */
.stNumberInput button {{
    background: {t['surface_alt']} !important;
    color: {t['text']} !important;
    border-color: {t['border_strong']} !important;
}}

/* placeholders — readable in both themes */
.stTextInput input::placeholder,
.stNumberInput input::placeholder,
.stTextArea textarea::placeholder {{
    color: {t['text_dim']} !important;
    opacity: 1 !important;
    -webkit-text-fill-color: {t['text_dim']} !important;
}}

/* Select / multiselect closed control — every wrapper layer */
.stSelectbox div[data-baseweb="select"] > div,
.stMultiSelect div[data-baseweb="select"] > div,
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {{
    background: {t['surface']} !important;
    border-color: {t['border_strong']} !important;
    color: {t['text']} !important;
}}
.stSelectbox div[data-baseweb="select"] *,
.stMultiSelect div[data-baseweb="select"] * {{
    color: {t['text']} !important;
}}
/* the select's dropdown chevron icon */
.stSelectbox svg, .stMultiSelect svg {{
    fill: {t['text_muted']} !important;
}}

/* DROPDOWN POPOVERS / MENUS — these render in a detached layer that
   Streamlit's theme engine controls, so without this they show a
   light-themed menu while the app is dark (invisible / clashing text). */
[data-baseweb="popover"],
[data-baseweb="popover"] [role="listbox"],
[data-baseweb="menu"],
[data-baseweb="popover"] ul {{
    background: {t['surface']} !important;
    border: 1px solid {t['border']} !important;
    border-radius: 10px !important;
}}
[data-baseweb="popover"] [role="option"],
[data-baseweb="menu"] li,
[data-baseweb="popover"] li {{
    background: {t['surface']} !important;
    color: {t['text']} !important;
}}
[data-baseweb="popover"] [role="option"]:hover,
[data-baseweb="menu"] li:hover,
[data-baseweb="popover"] li:hover,
[data-baseweb="popover"] [aria-selected="true"] {{
    background: {t['surface_alt']} !important;
    color: {t['brand']} !important;
}}
/* multiselect chips/tags */
.stMultiSelect [data-baseweb="tag"] {{
    background: {t['brand']}26 !important;
    color: {t['text']} !important;
}}
.stMultiSelect [data-baseweb="tag"] span {{
    color: {t['text']} !important;
}}

/* DATAFRAME / TABLE — the grid interior is canvas-rendered and reads the
   Streamlit base theme. Force surface + text + header colors so rows are
   legible in dark mode. */
[data-testid="stDataFrame"] [data-testid="stTable"],
[data-testid="stDataFrame"] div[role="grid"],
[data-testid="stDataFrame"] {{
    background: {t['surface']} !important;
    color: {t['text']} !important;
}}
[data-testid="stDataFrame"] [role="columnheader"] {{
    background: {t['surface_alt']} !important;
    color: {t['text']} !important;
}}
[data-testid="stDataFrame"] [role="gridcell"] {{
    color: {t['text']} !important;
}}

/* TOOLTIPS */
[data-baseweb="tooltip"] {{
    background: {t['text']} !important;
    color: {t['surface']} !important;
    border-radius: 6px !important;
    font-size: 0.8rem !important;
}}

/* CAPTIONS & HELP TEXT */
[data-testid="stCaptionContainer"],
.stCaption, small {{
    color: {t['text_muted']} !important;
}}

/* Reusable themed micro-labels for custom st.markdown blocks */
.field-label {{
    font-size: 0.78rem;
    color: {t['text_dim']};
    text-transform: uppercase;
    letter-spacing: 0.06em;
}}
.field-hint {{
    font-size: 0.7rem;
    color: {t['text_dim']};
    padding-top: 0.4rem;
}}
.muted-note {{
    color: {t['text_dim']};
    font-size: 0.85rem;
}}

/* RADIO / CHECKBOX labels in the main pane */
.stRadio label, .stCheckbox label {{
    color: {t['text']} !important;
}}

/* EXPANDER header + body */
[data-testid="stExpander"] summary {{
    color: {t['text']} !important;
    background: {t['surface']} !important;
}}
[data-testid="stExpander"] {{
    border: 1px solid {t['border']} !important;
    border-radius: 10px !important;
}}

/* FILE UPLOADER */
[data-testid="stFileUploader"] section {{
    background: {t['surface']} !important;
    border: 2px dashed {t['border_strong']} !important;
    border-radius: 14px;
    padding: 1.5rem;
    transition: border-color .15s, background .15s;
}}
[data-testid="stFileUploader"] section:hover {{
    border-color: {t['brand']} !important;
    background: {t['surface_alt']} !important;
}}
/* dropzone instruction text ("Drag and drop file here", size limit) */
[data-testid="stFileUploader"] section > div,
[data-testid="stFileUploader"] section span,
[data-testid="stFileUploaderDropzoneInstructions"],
[data-testid="stFileUploaderDropzoneInstructions"] * {{
    color: {t['text_muted']} !important;
}}
/* the "Browse files" button — was rendering as a black box with invisible
   text. Force a clear bordered button that reads in both themes. */
[data-testid="stFileUploader"] button,
[data-testid="stBaseButton-secondary"] {{
    background: {t['brand']} !important;
    background-image: none !important;
    color: #FFFFFF !important;
    border: 1px solid {t['brand']} !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    box-shadow: none !important;
    padding: 0.4rem 1rem !important;
}}
[data-testid="stFileUploader"] button:hover {{
    background: {t['brand_alt']} !important;
    border-color: {t['brand_alt']} !important;
    color: #FFFFFF !important;
}}
[data-testid="stFileUploader"] button p,
[data-testid="stFileUploader"] button span {{
    color: #FFFFFF !important;
}}
/* uploaded-file pill (filename + size + remove icon) */
[data-testid="stFileUploaderFile"],
[data-testid="stFileUploaderFile"] * {{
    color: {t['text']} !important;
}}

/* DATAFRAMES */
[data-testid="stDataFrame"] {{
    border-radius: 12px;
    overflow: hidden;
    border: 1px solid {t['border']};
}}

/* PROGRESS BAR */
.stProgress > div > div {{
    background: linear-gradient(90deg, {t['brand']} 0%, {t['brand_alt']} 100%);
}}

/* ALERTS */
.stAlert {{
    background: {t['surface']};
    border: 1px solid {t['border']};
    border-radius: 10px;
}}

/* EMPTY STATE */
.empty-state {{
    text-align: center;
    padding: 3rem 1.5rem;
    background: {t['surface']};
    border: 1px dashed {t['border_strong']};
    border-radius: 16px;
    margin: 1rem 0;
}}
.empty-title {{
    font-size: 1.15rem;
    font-weight: 600;
    color: {t['text']};
    margin: 0 0 0.5rem 0;
    letter-spacing: -0.01em;
}}
.empty-text {{
    color: {t['text_muted']};
    font-size: 0.94rem;
    max-width: 460px;
    margin: 0 auto;
    line-height: 1.6;
}}

/* SECTION DIVIDER */
.section-divider {{
    height: 1px;
    background: {t['border']};
    margin: 1.6rem 0;
}}

/* WELCOME EYEBROW (replaces rocket emoji) */
.welcome-eyebrow {{
    display: inline-block;
    color: {t['brand']};
    background: {t['brand']}18;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    padding: 0.32rem 0.85rem;
    border-radius: 999px;
    margin-bottom: 0.3rem;
}}

/* DRIVER ARROWS (replaces unicode arrows in cards) */
.driver-arrow {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 1.3rem;
    height: 1.3rem;
    border-radius: 6px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-right: 0.45rem;
    vertical-align: middle;
}}
.driver-arrow.high {{
    background: {t['risk_high']}22;
    color: {t['risk_high']};
}}
.driver-arrow.low {{
    background: {t['risk_low']}22;
    color: {t['risk_low']};
}}

/* RESPONSIVE */
@media (max-width: 768px) {{
    .main .block-container {{ padding: 1rem; }}
    .page-title {{ font-size: 1.5rem; }}
    [data-testid="stMetricValue"] {{ font-size: 1.4rem; }}
}}
</style>
        """,
        unsafe_allow_html=True,
    )


# ────────────────────────────────────────────────────────────────────────────
# REUSABLE UI HELPERS
# ────────────────────────────────────────────────────────────────────────────
def page_header(title: str, subtitle: str = "") -> None:
    """Render a styled page title + subtitle block."""
    sub_html = f'<p class="page-sub">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f'<div class="page-title">{title}</div>{sub_html}',
        unsafe_allow_html=True,
    )


def insight(text: str) -> None:
    """Render a soft business insight callout."""
    st.markdown(
        f'<div class="insight"><span class="insight-label">Insight</span>'
        f'<span class="insight-body">{text}</span></div>',
        unsafe_allow_html=True,
    )


def risk_badge(label: str, key: str) -> str:
    """Return HTML for a colored risk badge."""
    return f'<span class="risk-badge risk-{key}">{label}</span>'


def empty_state(title: str, text: str) -> None:
    """Render a friendly empty-state block."""
    st.markdown(
        f'''
        <div class="empty-state">
            <div class="empty-title">{title}</div>
            <div class="empty-text">{text}</div>
        </div>
        ''',
        unsafe_allow_html=True,
    )


def confidence_pill(score: float, with_score: bool = True) -> str:
    """Return HTML for a colour-coded confidence pill (green / amber / red).

    Used inline anywhere a model confidence score is surfaced. The colour
    mapping is:
      85+  Green   "High"      - trustworthy
      70-84 Amber  "Medium"    - usable, but watch
      <70  Red    "Exploratory" - treat with caution
    """
    if score >= 85:
        key, label = "low", "High"
    elif score >= 70:
        key, label = "medium", "Medium"
    else:
        key, label = "high", "Exploratory"
    body = f"{label} ({score:.0f})" if with_score else label
    return f'<span class="confidence-pill conf-{key}">{body}</span>'


def divider() -> None:
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
