"""Shared look of the dashboard: colours, page styling, chart template and
small building blocks (page headers, KPI cards, badges, call-outs).

Keeping these in one place means every page looks the same, and a colour is
changed once. Colour meanings are fixed: green = up, red = down,
amber = caution, grey = no proven signal.
"""

from __future__ import annotations

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------- palette
BG, SURFACE, SURFACE2, BORDER = "#0B1220", "#131C2E", "#1A2540", "#25324D"
TEXT, MUTED = "#E2E8F0", "#94A3B8"
BRAND = "#10B981"  # emerald: the project's accent colour
GREEN, RED, AMBER, BLUE, VIOLET, GREY = "#22C55E", "#EF4444", "#F59E0B", "#3B82F6", "#A78BFA", "#64748B"
SERIES = [BLUE, AMBER, BRAND, VIOLET, RED, "#22D3EE", "#F472B6", "#EAB308"]
FONT = "'Segoe UI', 'Inter', system-ui, -apple-system, sans-serif"
TONES = {"good": GREEN, "bad": RED, "warn": AMBER, "info": BLUE, "neutral": MUTED, "brand": BRAND}

# ---------------------------------------------------------------- charts
pio.templates["psx"] = go.layout.Template(
    layout=dict(
        font=dict(family=FONT, color="#CBD5E1", size=13),
        title=dict(font=dict(size=15, color=TEXT), x=0, xanchor="left", pad=dict(l=4)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=SERIES,
        xaxis=dict(gridcolor="#1E293B", linecolor=BORDER, zerolinecolor=BORDER),
        yaxis=dict(gridcolor="#1E293B", linecolor=BORDER, zerolinecolor=BORDER),
        legend=dict(orientation="h", yanchor="top", y=-0.12, x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=SURFACE2, bordercolor=BORDER, font=dict(family=FONT, color=TEXT)),
        margin=dict(l=10, r=10, t=56, b=30),
    )
)


def style(fig: go.Figure, height: int, title: str | None = None) -> go.Figure:
    """Apply the dashboard chart style."""
    fig.update_layout(template="psx", height=height, xaxis_rangeslider_visible=False)
    if title:
        fig.update_layout(title=title)
    return fig


# ---------------------------------------------------------------- page CSS
CSS = f"""
<style>
html, body, [class*="css"], .stMarkdown, .stText {{ font-family: {FONT}; }}
.stApp {{ background: radial-gradient(1200px 500px at 85% -10%, rgba(16,185,129,.08), transparent 60%),
          radial-gradient(900px 400px at -10% 10%, rgba(59,130,246,.07), transparent 60%), {BG}; }}
.block-container {{ padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ letter-spacing: -.01em; }}

/* sidebar and navigation */
[data-testid="stSidebar"] {{ background: #0E1627; border-right: 1px solid {BORDER}; }}
[data-testid="stSidebar"] [role="radiogroup"] {{ gap: 2px; width: 100%; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]),
[data-testid="stSidebar"] [data-testid="stRadio"] {{ width: 100% !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
  width: 100%; max-width: 100%; display: flex; padding: 8px 12px; border-radius: 10px; margin: 0;
  transition: background .15s; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: {SURFACE2}; }}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div > div:first-child {{ display: none; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
  background: linear-gradient(90deg, rgba(16,185,129,.22), rgba(16,185,129,.05));
  box-shadow: inset 3px 0 0 {BRAND}; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color: #fff; font-weight: 600; }}
.nav-label {{ font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: {MUTED};
  margin: 14px 0 6px 4px; }}

/* streamlit widgets */
[data-testid="stMetric"] {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px;
  padding: 14px 16px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 4px; background: {SURFACE}; border: 1px solid {BORDER};
  border-radius: 12px; padding: 4px; overflow-x: auto; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 9px; padding: 6px 14px; height: auto; }}
.stTabs [aria-selected="true"] {{ background: rgba(16,185,129,.16); }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
  border-radius: 10px; font-weight: 600; border: 1px solid {BORDER}; transition: all .15s; }}
.stButton button[kind="primary"], .stFormSubmitButton button {{
  background: linear-gradient(135deg, #059669, {BRAND}); border: none; color: #fff; }}
.stButton button:hover, .stDownloadButton button:hover {{ border-color: {BRAND}; color: #fff; }}
[data-testid="stPlotlyChart"], [data-testid="stImage"] {{ background: {SURFACE}; border: 1px solid {BORDER};
  border-radius: 14px; padding: 6px; }}
[data-testid="stDataFrame"] {{ border: 1px solid {BORDER}; border-radius: 12px; overflow: hidden; }}
[data-testid="stExpander"] {{ border: 1px solid {BORDER}; border-radius: 12px; background: {SURFACE}; }}
[data-testid="stAlert"] {{ border-radius: 12px; }}
hr {{ border-color: {BORDER} !important; }}

/* custom blocks */
.hero {{ position: relative; padding: 30px 34px; border-radius: 20px; border: 1px solid {BORDER};
  background: linear-gradient(135deg, rgba(16,185,129,.16), rgba(59,130,246,.10) 55%, rgba(19,28,46,.9));
  overflow: hidden; margin-bottom: 18px; }}
.hero h1 {{ font-size: 34px; margin: 6px 0 8px; color: #fff; line-height: 1.15; }}
.hero p {{ color: #CBD5E1; font-size: 16px; max-width: 760px; margin: 0; }}
.eyebrow {{ font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: {BRAND}; font-weight: 700; }}
.page-head {{ margin: 0 0 16px; }}
.page-head h2 {{ margin: 2px 0 4px; font-size: 28px; color: #fff; }}
.page-head p {{ margin: 0; color: {MUTED}; font-size: 15px; max-width: 820px; }}
.section {{ display: flex; align-items: baseline; gap: 10px; margin: 26px 0 10px; }}
.section h3 {{ margin: 0; padding: 0; font-size: 21px; font-weight: 700; color: #fff; }}
.section .note {{ color: {MUTED}; font-size: 13.5px; }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin: 4px 0 6px; }}
.kpi {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; padding: 14px 16px; }}
.kpi .l {{ color: {MUTED}; font-size: 12.5px; text-transform: uppercase; letter-spacing: .06em; }}
.kpi .v {{ color: #fff; font-size: 26px; font-weight: 700; margin: 4px 0 2px; line-height: 1.15; }}
.kpi .s {{ font-size: 13px; color: {MUTED}; }}
.card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 16px; padding: 18px 20px; height: 100%; }}
.badge {{ display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600;
  border: 1px solid; margin: 0 6px 6px 0; white-space: nowrap; }}
.callout {{ border-radius: 12px; padding: 12px 16px; border: 1px solid; margin: 10px 0; font-size: 14.5px; }}
.steps {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; }}
.step {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; padding: 16px; }}
.step .n {{ width: 30px; height: 30px; border-radius: 50%; background: rgba(16,185,129,.18); color: {BRAND};
  display: flex; align-items: center; justify-content: center; font-weight: 700; margin-bottom: 8px; }}
.step b {{ color: #fff; }} .step p {{ color: {MUTED}; font-size: 13.5px; margin: 4px 0 0; }}
.gauge {{ position: relative; height: 10px; border-radius: 999px; background: #1E293B; margin: 12px 0 6px; }}
.gauge .fill {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; }}
.gauge .mid {{ position: absolute; left: 50%; top: -4px; bottom: -4px; width: 2px; background: {MUTED}; }}
.gauge-scale {{ display: flex; justify-content: space-between; font-size: 11px; color: {MUTED}; }}
.range {{ position: relative; height: 6px; border-radius: 999px;
  background: linear-gradient(90deg, {RED}, {AMBER}, {GREEN}); opacity: .85; margin: 10px 0 4px; }}
.range .dot {{ position: absolute; top: -5px; width: 16px; height: 16px; border-radius: 50%; background: #fff;
  border: 3px solid {BG}; transform: translateX(-50%); }}
.muted {{ color: {MUTED}; font-size: 13px; }}
.footer {{ margin-top: 40px; padding-top: 14px; border-top: 1px solid {BORDER}; color: {MUTED}; font-size: 12.5px;
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }}
.brand {{ display: flex; align-items: center; gap: 10px; padding: 4px 4px 10px; }}
.brand .logo {{ width: 38px; height: 38px; border-radius: 11px; display: flex; align-items: center;
  justify-content: center; background: linear-gradient(135deg, #059669, {BLUE}); font-size: 20px; }}
.brand b {{ color: #fff; font-size: 17px; }} .brand span {{ color: {MUTED}; font-size: 12px; display: block; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- blocks
def esc(x) -> str:
    return html.escape(str(x))


def badge(text: str, tone: str = "neutral") -> str:
    c = TONES.get(tone, tone)
    return f"<span class='badge' style='color:{c};border-color:{c}55;background:{c}14'>{esc(text)}</span>"


def hero(eyebrow: str, title: str, text: str, badges: list[tuple[str, str]] = ()) -> None:
    b = "".join(badge(t, tone) for t, tone in badges)
    st.markdown(
        f"<div class='hero'><div class='eyebrow'>{esc(eyebrow)}</div><h1>{esc(title)}</h1>"
        f"<p>{text}</p><div style='margin-top:14px'>{b}</div></div>",
        unsafe_allow_html=True,
    )


def page_header(icon: str, title: str, text: str = "") -> None:
    st.markdown(
        f"<div class='page-head'><div class='eyebrow'>{icon}&nbsp; PSX Insight</div>"
        f"<h2>{esc(title)}</h2><p>{text}</p></div>",
        unsafe_allow_html=True,
    )


def section(title: str, note: str = "") -> None:
    st.markdown(
        f"<div class='section'><h3>{esc(title)}</h3><span class='note'>{esc(note)}</span></div>",
        unsafe_allow_html=True,
    )


def kpis(items: list[tuple]) -> None:
    """Row of KPI cards. Each item: (label, value, sub-text[, tone of sub-text])."""
    cards = []
    for it in items:
        label, value, sub = it[:3]
        c = TONES.get(it[3], MUTED) if len(it) > 3 else MUTED
        cards.append(
            f"<div class='kpi'><div class='l'>{esc(label)}</div><div class='v'>{esc(value)}</div>"
            f"<div class='s' style='color:{c}'>{esc(sub)}</div></div>"
        )
    st.markdown(f"<div class='kpis'>{''.join(cards)}</div>", unsafe_allow_html=True)


def callout(text: str, tone: str = "info", icon: str = "ℹ️") -> None:
    c = TONES.get(tone, tone)
    st.markdown(
        f"<div class='callout' style='border-color:{c}55;background:{c}12'>{icon}&nbsp; {text}</div>",
        unsafe_allow_html=True,
    )


def steps(items: list[tuple[str, str]]) -> None:
    body = "".join(
        f"<div class='step'><div class='n'>{i}</div><b>{esc(t)}</b><p>{esc(d)}</p></div>"
        for i, (t, d) in enumerate(items, 1)
    )
    st.markdown(f"<div class='steps'>{body}</div>", unsafe_allow_html=True)


def gauge(p: float, color: str) -> str:
    """Horizontal bar for a probability, with a marker at 50%."""
    return (
        f"<div class='gauge'><div class='fill' style='width:{p * 100:.1f}%;background:{color}'></div>"
        f"<div class='mid'></div></div><div class='gauge-scale'><span>0% · DOWN</span><span>50%</span>"
        f"<span>UP · 100%</span></div>"
    )


def range_bar(lo: float, hi: float, now: float) -> str:
    pos = 50 if hi <= lo else min(max((now - lo) / (hi - lo) * 100, 0), 100)
    return f"<div class='range'><div class='dot' style='left:{pos:.1f}%'></div></div>"


def sidebar_brand(sub: str) -> None:
    st.markdown(
        f"<div class='brand'><div class='logo'>📈</div><div><b>PSX Insight</b><span>{esc(sub)}</span></div></div>",
        unsafe_allow_html=True,
    )


def nav_label(text: str) -> None:
    st.markdown(f"<div class='nav-label'>{esc(text)}</div>", unsafe_allow_html=True)


def footer(version: str) -> None:
    st.markdown(
        f"<div class='footer'><span>PSX Insight · Umar Qasim (Roll No. 100) · Professional Practices "
        f"(Data Science), IMS Peshawar · Instructor: Dr. Arbab Waseem Abbas</span>"
        f"<span>Model {esc(version)} · Educational use only, not financial advice</span></div>",
        unsafe_allow_html=True,
    )
