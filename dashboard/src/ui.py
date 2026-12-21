"""Apple-inspired luminous design system, motion tokens, and progressive disclosure UI components."""
import base64
from html import escape
from pathlib import Path
import streamlit as st

from src.config import COLORS, SEMANTIC
from src.icons import brand_mark_svg, icon_svg

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


@st.cache_data(show_spinner=False)
def load_asset_data_uri(filename: str) -> str:
    path = ASSETS_DIR / filename
    if not path.exists():
        return ""
    mime = "image/webp" if path.suffix.lower() == ".webp" else "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def inject_global_css() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {{
            --sq-bg: {COLORS["bg"]};
            --sq-surface: {COLORS["surface"]};
            --sq-soft: {COLORS["surface_soft"]};
            --sq-border: {COLORS["border"]};
            --sq-text: {COLORS["text"]};
            --sq-muted: {COLORS["muted"]};
            --sq-green: {COLORS["green"]};
            --sq-sage: {COLORS["sage"]};
            --sq-gold: {COLORS["gold"]};
            --sq-radius: 20px;
            --sq-radius-sm: 14px;
            --sq-shadow: 0 2px 10px rgba(24, 34, 26, 0.04);
            --sq-shadow-hover: 0 10px 26px rgba(24, 34, 26, 0.08);
            --sq-ease: cubic-bezier(0.22, 1, 0.36, 1);
        }}

        html, body, [class*="css"] {{
            font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Segoe UI", Roboto, sans-serif;
            font-variant-numeric: tabular-nums;
            color: var(--sq-text);
            -webkit-font-smoothing: antialiased;
        }}

        /* Warm luminous alabaster canvas with whisper-soft sage top wash */
        .stApp {{
            background:
                radial-gradient(ellipse 75% 360px at 14% 0%, rgba(215, 232, 213, 0.58) 0%, rgba(244, 245, 240, 0) 68%),
                radial-gradient(ellipse 45% 280px at 88% 2%, rgba(247, 234, 195, 0.32) 0%, rgba(244, 245, 240, 0) 65%),
                var(--sq-bg);
            color: var(--sq-text);
        }}

        /* Hide sidebar & default Streamlit chrome for clean commercial top-nav experience */
        section[data-testid="stSidebar"],
        [data-testid="collapsedControl"],
        [data-testid="stSidebarCollapsedControl"],
        #MainMenu, footer,
        [data-testid="stAppDeployButton"],
        .stAppDeployButton,
        header[data-testid="stHeader"] {{
            display: none !important;
        }}

        .block-container {{
            padding-top: 1.25rem !important;
            padding-bottom: 3rem !important;
            padding-left: 2.4rem !important;
            padding-right: 2.4rem !important;
            max-width: 1380px !important;
        }}

        /* Smooth subtle entrance for main view content */
        @keyframes sqFadeUp {{
            from {{ opacity: 0; transform: translateY(6px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes sqModalIn {{
            from {{ opacity: 0; transform: scale(0.975) translateY(8px); }}
            to {{ opacity: 1; transform: scale(1) translateY(0); }}
        }}

        /* Accessible keyboard focus ring (WCAG 2.2 AA) */
        button:focus-visible,
        [role="button"]:focus-visible,
        select:focus-visible,
        input:focus-visible,
        [tabindex]:focus-visible {{
            outline: 2px solid var(--sq-green) !important;
            outline-offset: 2px !important;
        }}

        /* Apple-style modal dialog polish */
        div[data-testid="stDialog"] div[role="dialog"] {{
            background: var(--sq-surface) !important;
            border-radius: 22px !important;
            border: 1px solid var(--sq-border) !important;
            box-shadow: 0 24px 64px rgba(20, 30, 22, 0.18) !important;
            padding: 1.25rem 1.4rem !important;
            animation: sqModalIn 240ms var(--sq-ease);
        }}
        div[data-testid="stDialog"] {{
            backdrop-filter: blur(5px);
        }}

        /* Refined Streamlit Segmented Controls (Apple pill track) */
        div[data-testid="stSegmentedControl"] [data-baseweb="button-group"] {{
            background: #E8ECE4 !important;
            padding: 4px !important;
            border-radius: 999px !important;
            gap: 3px !important;
            border: 1px solid rgba(28, 34, 30, 0.05) !important;
        }}
        div[data-testid="stSegmentedControl"] button {{
            border-radius: 999px !important;
            border: none !important;
            background: transparent !important;
            color: var(--sq-muted) !important;
            font-weight: 500 !important;
            font-size: 0.86rem !important;
            padding: 0.42rem 1rem !important;
            min-height: 36px !important;
            transition: background 160ms var(--sq-ease), color 160ms var(--sq-ease), box-shadow 160ms var(--sq-ease), transform 110ms var(--sq-ease) !important;
        }}
        div[data-testid="stSegmentedControl"] button:hover {{
            color: var(--sq-text) !important;
            background: rgba(255, 255, 255, 0.55) !important;
        }}
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
        div[data-testid="stSegmentedControl"] button[kind="segmented_controlActive"] {{
            background: var(--sq-surface) !important;
            color: var(--sq-text) !important;
            font-weight: 600 !important;
            box-shadow: 0 2px 8px rgba(24, 34, 26, 0.09) !important;
        }}

        /* Refined Buttons */
        .stButton > button {{
            border-radius: 12px !important;
            border: 1px solid var(--sq-border) !important;
            background: var(--sq-surface) !important;
            color: var(--sq-text) !important;
            font-weight: 500 !important;
            font-size: 0.87rem !important;
            min-height: 38px !important;
            padding: 0.42rem 0.95rem !important;
            box-shadow: 0 1px 3px rgba(24, 34, 26, 0.04) !important;
            transition: background 150ms var(--sq-ease), border-color 150ms var(--sq-ease), box-shadow 160ms var(--sq-ease), transform 100ms var(--sq-ease) !important;
        }}
        .stButton > button:hover {{
            background: #FAFBFA !important;
            border-color: var(--sq-border-strong, #CDD5C9) !important;
            box-shadow: 0 4px 12px rgba(24, 34, 26, 0.07) !important;
            transform: translateY(-1px);
        }}
        .stButton > button:active {{
            transform: scale(0.985) !important;
        }}
        .stButton > button[kind="primary"] {{
            background: var(--sq-green) !important;
            border-color: var(--sq-green) !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 14px rgba(47, 102, 75, 0.22) !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background: #26543D !important;
            border-color: #26543D !important;
            box-shadow: 0 6px 18px rgba(47, 102, 75, 0.28) !important;
        }}

        /* Popover button subtle style */
        div[data-testid="stPopover"] > button {{
            border-radius: 999px !important;
            border: 1px solid var(--sq-border) !important;
            background: rgba(255, 255, 255, 0.82) !important;
            color: var(--sq-muted) !important;
            font-size: 0.82rem !important;
            font-weight: 500 !important;
            min-height: 36px !important;
            padding: 0.32rem 0.85rem !important;
            transition: all 150ms var(--sq-ease) !important;
        }}
        div[data-testid="stPopover"] > button:hover {{
            background: var(--sq-surface) !important;
            color: var(--sq-text) !important;
            border-color: #CDD5C9 !important;
        }}

        /* Interactive Streamlit bordered cards (equal height inside columns, generous Apple padding) */
        div[data-testid="stHorizontalBlock"] {{
            align-items: stretch !important;
        }}
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {{
            height: 100%;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"] {{
            background: var(--sq-surface) !important;
            border: 1px solid rgba(28, 34, 30, 0.065) !important;
            border-radius: var(--sq-radius) !important;
            box-shadow: var(--sq-shadow) !important;
            padding: 1.2rem 1.35rem !important;
            height: 100%;
            box-sizing: border-box;
            transition: transform 170ms var(--sq-ease), box-shadow 180ms var(--sq-ease), border-color 160ms var(--sq-ease) !important;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"] > div {{
            height: 100%;
            display: flex;
            flex-direction: column;
        }}
        div[data-testid="stVerticalBlockBorderWrapper"]:has(button):hover {{
            transform: translateY(-2px);
            box-shadow: var(--sq-shadow-hover) !important;
            border-color: rgba(47, 102, 75, 0.24) !important;
        }}

        /* Clean Expander (Level 3 scientific deep-dives) */
        details[data-testid="stExpander"] {{
            background: var(--sq-surface) !important;
            border: 1px solid var(--sq-border) !important;
            border-radius: 16px !important;
            box-shadow: 0 1px 4px rgba(24, 34, 26, 0.03) !important;
            overflow: hidden;
            margin-bottom: 0.65rem;
        }}
        details[data-testid="stExpander"] summary {{
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            color: var(--sq-text) !important;
            padding: 0.78rem 1.1rem !important;
        }}

        /* Tabs */
        button[data-baseweb="tab"] {{
            font-weight: 500 !important;
            font-size: 0.9rem !important;
            color: var(--sq-muted) !important;
            padding: 0.55rem 1.1rem !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: var(--sq-green) !important;
            font-weight: 600 !important;
            border-bottom-color: var(--sq-green) !important;
        }}

        /* Selectbox & Inputs */
        div[data-baseweb="select"] > div {{
            background: var(--sq-surface) !important;
            border-color: var(--sq-border) !important;
            border-radius: 12px !important;
            min-height: 38px !important;
        }}

        /* Dataframes */
        div[data-testid="stDataFrame"] {{
            border: 1px solid var(--sq-border);
            border-radius: 14px;
            overflow: hidden;
            background: var(--sq-surface);
        }}

        /* Custom Brand & Header Styles */
        .sq-brand-wrap {{
            display: flex;
            align-items: center;
            gap: 0.6rem;
            padding: 0.15rem 0;
        }}
        .sq-brand-name {{
            font-size: 1.2rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            color: var(--sq-text);
            line-height: 1.1;
        }}
        .sq-page-head {{
            margin: 0.55rem 0 1.25rem 0;
            animation: sqFadeUp 220ms var(--sq-ease);
        }}
        .sq-page-title {{
            font-size: 2rem;
            font-weight: 600;
            letter-spacing: -0.025em;
            color: var(--sq-text);
            margin: 0;
            line-height: 1.16;
        }}
        .sq-page-sub {{
            font-size: 0.93rem;
            color: var(--sq-muted);
            margin-top: 0.3rem;
            font-weight: 400;
            line-height: 1.4;
        }}

        /* Section Title (clean whitespace separation, no heavy bars) */
        .sq-sec {{
            margin: 1.75rem 0 0.7rem 0;
        }}
        .sq-sec-h {{
            font-size: 1.18rem;
            font-weight: 600;
            letter-spacing: -0.015em;
            color: var(--sq-text);
            margin: 0;
        }}
        .sq-sec-p {{
            font-size: 0.87rem;
            color: var(--sq-muted);
            margin-top: 0.2rem;
            line-height: 1.42;
        }}

        /* Photographic Hero Card (Page 1) */
        .sq-hero {{
            position: relative;
            border-radius: 24px;
            overflow: hidden;
            background: var(--sq-surface);
            border: 1px solid rgba(28, 34, 30, 0.06);
            box-shadow: 0 6px 26px rgba(24, 34, 26, 0.055);
            min-height: 224px;
            display: flex;
            align-items: center;
            margin: 0.35rem 0 1.35rem 0;
            animation: sqFadeUp 240ms var(--sq-ease);
        }}
        .sq-hero-bg {{
            position: absolute;
            inset: 0;
            background-size: cover;
            background-position: right center;
            z-index: 0;
        }}
        .sq-hero-scrim {{
            position: absolute;
            inset: 0;
            background: linear-gradient(
                96deg,
                #FFFFFF 0%,
                #FFFFFF 36%,
                rgba(255, 255, 255, 0.92) 48%,
                rgba(255, 255, 255, 0.36) 66%,
                rgba(255, 255, 255, 0.04) 100%
            );
            z-index: 1;
        }}
        .sq-hero-body {{
            position: relative;
            z-index: 2;
            padding: 1.85rem 2.2rem;
            max-width: 58%;
        }}
        .sq-hero-eyebrow {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.78rem;
            font-weight: 500;
            color: var(--sq-green);
            background: var(--sq-sage);
            padding: 0.24rem 0.72rem;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }}
        .sq-hero-title {{
            font-size: 2.15rem;
            font-weight: 600;
            letter-spacing: -0.028em;
            color: var(--sq-text);
            margin: 0 0 0.42rem 0;
            line-height: 1.12;
        }}
        .sq-hero-desc {{
            font-size: 0.95rem;
            color: var(--sq-muted);
            line-height: 1.48;
            margin: 0;
        }}
        .sq-hero-meta {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem 1.25rem;
            margin-top: 1.05rem;
            font-size: 0.83rem;
            color: var(--sq-muted);
        }}
        .sq-hero-meta strong {{
            color: var(--sq-text);
            font-weight: 600;
        }}
        .sq-hero-credit {{
            position: absolute;
            right: 14px;
            bottom: 10px;
            z-index: 2;
            font-size: 0.7rem;
            color: rgba(255, 255, 255, 0.92);
            background: rgba(28, 34, 30, 0.45);
            backdrop-filter: blur(6px);
            padding: 0.16rem 0.55rem;
            border-radius: 999px;
        }}

        /* KPI inner typography (clean light Suntrix / Apple proportions) */
        .sq-kpi-head {{
            display: flex;
            align-items: center;
            gap: 0.55rem;
            margin-bottom: 0.65rem;
        }}
        .sq-kpi-ico {{
            width: 34px;
            height: 34px;
            border-radius: 11px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .sq-kpi-lbl {{
            font-size: 0.84rem;
            font-weight: 500;
            color: var(--sq-muted);
            line-height: 1.25;
        }}
        .sq-kpi-num {{
            font-size: 2rem;
            font-weight: 500;
            letter-spacing: -0.025em;
            color: var(--sq-text);
            line-height: 1.1;
            margin: 0.1rem 0 0.35rem 0;
        }}
        .sq-kpi-unit {{
            font-size: 1rem;
            font-weight: 400;
            color: var(--sq-muted);
            margin-left: 0.18rem;
        }}
        .sq-kpi-foot {{
            font-size: 0.8rem;
            color: var(--sq-muted);
            line-height: 1.38;
            min-height: 2.2rem;
            margin-bottom: 0.35rem;
        }}

        /* Subtle pill badge */
        .sq-pill {{
            display: inline-flex;
            align-items: center;
            gap: 0.36rem;
            padding: 0.24rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 500;
            white-space: nowrap;
        }}

        /* Driver factor rows (Page 3) */
        .sq-factor {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.85rem;
            padding: 0.72rem 0.9rem;
            border-radius: 14px;
            background: var(--sq-bg);
            margin-bottom: 0.55rem;
        }}
        .sq-factor-title {{
            font-size: 0.89rem;
            font-weight: 500;
            color: var(--sq-text);
            line-height: 1.3;
        }}
        .sq-factor-sub {{
            font-size: 0.78rem;
            color: var(--sq-muted);
            margin-top: 0.14rem;
        }}

        /* Clean soft callout */
        .sq-note {{
            border-radius: 16px;
            padding: 0.9rem 1.1rem;
            font-size: 0.88rem;
            line-height: 1.48;
            border: 1px solid;
            margin: 0.65rem 0;
        }}

        /* Reveal card animation */
        .sq-reveal-card {{
            background: var(--sq-surface);
            border: 1px solid var(--sq-border);
            border-radius: 22px;
            padding: 1.3rem 1.5rem;
            box-shadow: 0 8px 28px rgba(24, 34, 26, 0.06);
            margin-top: 0.85rem;
            animation: sqModalIn 250ms var(--sq-ease);
        }}

        /* Respect user reduced-motion preference (WCAG 2.2) */
        @media (prefers-reduced-motion: reduce) {{
            *, *::before, *::after {{
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                transition-duration: 0.01ms !important;
            }}
        }}

        @media (max-width: 1180px) {{
            .block-container {{
                padding-left: 1.35rem !important;
                padding-right: 1.35rem !important;
            }}
            .sq-hero-body {{
                max-width: 68%;
            }}
            .sq-hero-title {{
                font-size: 1.85rem;
            }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_top_nav(pages: list[tuple[str, str]], active_key: str) -> str:
    """Compact Apple/Suntrix-inspired top navigation bar replacing the wide sidebar."""
    keys = [k for k, _ in pages]
    labels = dict(pages)

    c_brand, c_nav, c_meta = st.columns([1.35, 3.85, 1.35], vertical_alignment="center")
    with c_brand:
        st.markdown(
            f'<div class="sq-brand-wrap">{brand_mark_svg(30)}'
            f'<div><div class="sq-brand-name">SolarIQ</div>'
            f'<div style="font-size:0.72rem;color:{COLORS["muted"]};">987,3 kWp · ISBI C2</div></div></div>',
            unsafe_allow_html=True,
        )
    with c_nav:
        selected = st.segmented_control(
            "Navigazione",
            options=keys,
            format_func=lambda k: labels[k],
            default=active_key,
            selection_mode="single",
            label_visibility="collapsed",
            key="top_nav_control",
        )
        if selected is None:
            selected = active_key
    with c_meta:
        c_tag, c_info = st.columns([1.5, 0.8], vertical_alignment="center")
        with c_tag:
            st.markdown(
                f'<div style="text-align:right;"><span class="sq-pill" '
                f'style="background:{COLORS["sage"]};color:{COLORS["green"]};">'
                f'Analisi storica</span></div>',
                unsafe_allow_html=True,
            )
        with c_info:
            with st.popover("Info", width="stretch"):
                st.markdown("**SolarIQ · Analisi storica offline**")
                st.caption(
                    "Applicazione di monitoraggio storico e simulazione Day-Ahead basata sugli artefatti "
                    "pre-esportati da `ISBI_C2_Notebook_Estivo (1).ipynb` (regressione logistica L2 a 14 variabili, "
                    "training Estate 2025, benchmark retrospettivo Estate 2026). Non è collegata in tempo reale all'impianto."
                )
    return selected


def page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="sq-page-head">'
        f'<h1 class="sq-page-title">{escape(title)}</h1>'
        f'<div class="sq-page-sub">{escape(subtitle)}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def section_title(title: str, subtitle: str = "") -> None:
    sub = f'<div class="sq-sec-p">{escape(subtitle)}</div>' if subtitle else ""
    st.markdown(f'<div class="sq-sec"><div class="sq-sec-h">{escape(title)}</div>{sub}</div>', unsafe_allow_html=True)


def render_plant_hero(
    eyebrow: str,
    title: str,
    description: str,
    meta_items: list[tuple[str, str]],
    image_filename: str = "hero_solar_plant.webp",
) -> None:
    uri = load_asset_data_uri(image_filename)
    bg_style = f"background-image:url('{uri}');" if uri else f"background:linear-gradient(125deg, {COLORS['sage']} 0%, {COLORS['gold_soft']} 100%);"
    meta_html = "".join(f'<span>{escape(k)} <strong>{escape(v)}</strong></span>' for k, v in meta_items)
    credit = '<div class="sq-hero-credit">Immagine illustrativa · Impianto fotovoltaico industriale</div>' if uri else ""
    html = (
        f'<div class="sq-hero">'
        f'<div class="sq-hero-bg" style="{bg_style}"></div>'
        f'<div class="sq-hero-scrim"></div>'
        f'<div class="sq-hero-body">'
        f'<div class="sq-hero-eyebrow">{icon_svg("sun", COLORS["green"], 14)}<span>{escape(eyebrow)}</span></div>'
        f'<h1 class="sq-hero-title">{escape(title)}</h1>'
        f'<p class="sq-hero-desc">{escape(description)}</p>'
        f'<div class="sq-hero-meta">{meta_html}</div>'
        f'</div>{credit}</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def kpi_card_content(
    label: str,
    value: str,
    unit: str = "",
    foot: str = "",
    icon: str = "sun",
    tone: str = "green",
) -> None:
    tones = {
        "green": (COLORS["green"], COLORS["sage"]),
        "gold": (COLORS["gold_text"], COLORS["gold_soft"]),
        "blue": (COLORS["blue"], COLORS["blue_soft"]),
        "amber": (COLORS["amber_text"], COLORS["amber_soft"]),
        "red": (COLORS["red_text"], COLORS["red_soft"]),
        "slate": (COLORS["muted"], COLORS["slate_soft"]),
    }
    fg, bg = tones.get(tone, tones["green"])
    unit_html = f'<span class="sq-kpi-unit">{escape(unit)}</span>' if unit else ""
    foot_html = f'<div class="sq-kpi-foot">{escape(foot)}</div>' if foot else ""
    html = (
        f'<div class="sq-kpi-head">'
        f'<span class="sq-kpi-ico" style="background:{bg};">{icon_svg(icon, fg, 17)}</span>'
        f'<span class="sq-kpi-lbl">{escape(label)}</span>'
        f'</div>'
        f'<div class="sq-kpi-num">{escape(value)}{unit_html}</div>'
        f'{foot_html}'
    )
    st.markdown(html, unsafe_allow_html=True)


def pill_html(text: str, tone: str = "green", icon: str | None = None) -> str:
    tones = {
        "green": (COLORS["green"], COLORS["sage"]),
        "amber": (COLORS["amber_text"], COLORS["amber_soft"]),
        "red": (COLORS["red_text"], COLORS["red_soft"]),
        "blue": (COLORS["blue"], COLORS["blue_soft"]),
        "slate": (COLORS["muted"], COLORS["slate_soft"]),
        "gold": (COLORS["gold_text"], COLORS["gold_soft"]),
    }
    fg, bg = tones.get(tone, tones["green"])
    ico = icon_svg(icon, fg, 13) if icon else ""
    return f'<span class="sq-pill" style="background:{bg};color:{fg};">{ico}{escape(text)}</span>'


def soft_note(kind: str, title: str, body: str) -> None:
    tones = {
        "green": (COLORS["green"], "#F2F7F3", "#D2E3D5"),
        "amber": (COLORS["amber_text"], "#FFF9EE", "#F3DFB5"),
        "red": (COLORS["red_text"], "#FDF4F4", "#F2CACA"),
        "blue": (COLORS["blue"], "#F3F8FC", "#CEE0EE"),
        "neutral": (COLORS["text"], "#F8F9F6", COLORS["border"]),
    }
    fg, bg, bd = tones.get(kind, tones["neutral"])
    html = (
        f'<div class="sq-note" style="background:{bg};border-color:{bd};color:{COLORS["text"]};">'
        f'<div style="font-weight:600;color:{fg};margin-bottom:0.2rem;">{escape(title)}</div>'
        f'<div style="color:{COLORS["muted"]};">{escape(body)}</div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def outcome_pill_html(code: str) -> str:
    cfg = {
        "TP": ("Anomalia anticipata", "green", "check"),
        "FP": ("Falso allarme", "amber", "alert"),
        "FN": ("Anomalia mancata", "red", "alert"),
        "TN": ("Giornata normale confermata", "slate", "check"),
    }
    lbl, tone, ico = cfg.get(code, (code, "slate", "check"))
    return pill_html(lbl, tone, ico)
