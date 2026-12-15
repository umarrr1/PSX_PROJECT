"""PSX Insight dashboard (Streamlit).

    streamlit run app.py

What this app does
* Downloads recent PSX prices, computes the same features used in training,
  and shows the ensemble's probability that the price will be higher after
  1 and 7 trading days.
* Shows every prediction NEXT TO its tested track record: walk-forward
  accuracy with a 95% confidence interval and the best simple baseline.
* Explains each prediction (which indicators pushed it UP or DOWN).
* Logs every prediction for later checking, and monitors data drift.

It is an educational tool and not investment advice. The models are trained
by scripts/run_pipeline.py; this file only loads and displays them.
Shared styling lives in ui.py; the other pages in dashboard_pages.py.
"""

from __future__ import annotations

import json
import time
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import dashboard_pages as pages
import ui
from psx_insight import config, data, explain, monitoring
from psx_insight.features import add_indicators
from psx_insight.patterns import detect_patterns, get_pattern_summary
from ui import AMBER, BLUE, GREEN, GREY, RED, VIOLET

FIG_DIR = config.REPORT_DIR / "figures"

# ================================================================ page setup
st.set_page_config(page_title="PSX Insight", page_icon="📈", layout="wide", initial_sidebar_state="expanded")
ui.inject_css()


# ================================================================ loading
@st.cache_resource
def load_artifacts() -> dict:
    """Load the trained model and its metadata for each horizon."""
    out = {}
    for h in config.HORIZONS:
        model_path = config.ARTIFACT_DIR / f"model_h{h}.joblib"
        meta_path = config.ARTIFACT_DIR / f"model_h{h}.json"
        if model_path.exists() and meta_path.exists():
            out[h] = {"model": joblib.load(model_path), "meta": json.loads(meta_path.read_text())}
    return out


@st.cache_data(ttl=900, show_spinner=False)
def _live_prices(ticker: str, days: int) -> pd.DataFrame:
    """Live prices, cached for 15 minutes. Raises when empty so that a failed
    download is never cached. The download time is kept in df.attrs."""
    df = data.fetch_recent(ticker, days=days)
    if df.empty:
        raise LookupError("no data returned")
    df.attrs["fetched_at"] = datetime.now()
    return df


def refresh_prices() -> None:
    """Forget cached prices and any recent failure, so the next load downloads again."""
    _live_prices.clear()
    _source_status()["retry_at"] = 0.0


@st.cache_resource
def _source_status() -> dict:
    """Remembers until when the live source should be left alone."""
    return {"retry_at": 0.0}


def get_prices(ticker: str, days: int = 600) -> tuple[pd.DataFrame, bool]:
    """(prices, is_live): live data, or the saved copy when offline.

    After one failure for a known stock the source is not contacted again for
    five minutes, so a page with 12 stocks does not wait for 12 time-outs.
    """
    status = _source_status()

    def fetch(t: str, d: int) -> pd.DataFrame:
        if t in config.STOCKS and time.time() < status["retry_at"]:
            raise ConnectionError("source failed recently")
        try:
            return _live_prices(t, d)
        except Exception:
            if t in config.STOCKS:
                status["retry_at"] = time.time() + 300
            raise

    return data.load_recent(ticker, days, fetch=fetch)


def p_text(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def beats_baseline(meta: dict) -> bool:
    """True only if the model is better than the best baseline AND the
    difference is statistically significant (paired block bootstrap)."""
    wf = meta["walk_forward"]
    return wf["accuracy"] > wf["baseline_accuracy"] and wf["paired_vs_baseline"]["p_value"] < config.ALPHA


BASELINE_NAMES = {
    "majority": "always predict the most common direction",
    "persistence": "repeat the last move",
    "always_up": "always predict UP",
}
BASELINE_SHORT = {
    "majority": "Most common direction",
    "persistence": "Repeat the last move",
    "always_up": "Always UP",
}


# ================================================================ prediction
def predict(art: dict, feats: pd.DataFrame) -> dict:
    """Ensemble probability, member probabilities and LR explanation."""
    model = art["model"]
    row = feats[config.FEATURES].iloc[[-1]]
    p_up = float(model.predict_proba(row)[0, 1])
    members = {k: float(v[0]) for k, v in model.member_proba(row).items()}
    return {
        "p_up": p_up,
        "members": members,
        "direction": "UP" if p_up >= config.DECISION_THRESHOLD else "DOWN",
        "contrib": explain.lr_contributions(model, row),
    }


AUDIT_DIR = config.REPORT_DIR / "audit"
CONF_NAMES = ["very low", "low", "medium", "high", "highest"]


@st.cache_data(show_spinner=False)
def load_audit() -> dict:
    """Summary tables of every tested prediction (scripts/prediction_audit.py)."""
    if not (AUDIT_DIR / "audit.json").exists():
        return {}
    out = {"json": json.loads((AUDIT_DIR / "audit.json").read_text())}
    for f in AUDIT_DIR.glob("*.csv"):
        out[f.stem] = pd.read_csv(f)
    return out


def confidence_record(h: int, p_up: float) -> dict | None:
    """How often the model was right in testing when it was about this confident."""
    t = load_audit().get(f"confidence_h{h}")
    if t is None:
        return None
    conf = abs(p_up - 0.5)
    i = int(min(np.searchsorted(t["conf_max"].to_numpy(), conf), len(t) - 1))
    r = t.iloc[i]
    return {
        "name": CONF_NAMES[i] if len(t) == 5 else f"group {i + 1}",
        "group": i + 1,
        "groups": len(t),
        "acc": float(r["model"]),
        "n": int(r["n"]),
    }


def stock_record(h: int, ticker: str) -> dict | None:
    t = load_audit().get(f"by_stock_h{h}")
    if t is None or ticker not in set(t["ticker"]):
        return None
    r = t[t["ticker"] == ticker].iloc[0]
    return {"acc": float(r["model"]), "rule": float(r["rule"]), "n": int(r["n"])}


def horizon_card(h: int, pred: dict, meta: dict, price: float, vol20: float, ticker: str = "") -> None:
    """One forecast card: direction, probability, 68% range and the tested track record."""
    wf = meta["walk_forward"]
    up = pred["direction"] == "UP"
    ok = beats_baseline(meta)
    # Colour is a claim: green/red only if the model has been shown to beat the baseline.
    col = (GREEN if up else RED) if ok else GREY
    head = (GREEN if up else RED) if ok else "#E2E8F0"
    band = vol20 * np.sqrt(h)
    lo, hi = price * (1 - band), price * (1 + band)
    verdict = (
        ui.badge(f"Beats the simple rule ({p_text(wf['paired_vs_baseline']['p_value'])})", "good")
        if ok
        else ui.badge("Not shown to beat a simple rule", "warn")
    )
    c = confidence_record(h, pred["p_up"])
    conf_html = (
        ""
        if c is None
        else (
            f"<p class='muted' style='margin:8px 0 0'>Confidence: <b style='color:#E2E8F0'>{c['name']}</b> "
            f"({c['group']} of {c['groups']}). When the model was this confident in testing, it was right "
            f"<b style='color:#E2E8F0'>{c['acc'] * 100:.1f}%</b> of {c['n']:,} times.</p>"
        )
    )
    r = stock_record(h, ticker)
    stock_html = (
        (
            "<div><div class='muted'>This stock</div><b style='color:#fff;font-size:18px'>–</b>"
            "<div class='muted'>not evaluated</div></div>"
        )
        if r is None
        else (
            f"<div><div class='muted'>{ui.esc(ticker.replace('.KA', ''))} in testing</div>"
            f"<b style='color:#fff;font-size:18px'>{r['acc'] * 100:.1f}%</b>"
            f"<div class='muted'>rule {r['rule'] * 100:.1f}% · {r['n']:,}</div></div>"
        )
    )
    st.markdown(
        f"""<div class='card' style='border-color:{col}88'>
      <div style='display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap'>
        <span class='eyebrow' style='color:#94A3B8'>{ui.esc(meta['label'])}</span>{verdict}</div>
      <div style='display:flex;justify-content:space-between;align-items:baseline;margin-top:6px'>
        <span style='font-size:28px;font-weight:700;color:{head}'>Leans {pred['direction']}
          {'▲' if up else '▼'}</span>
        <span style='color:#CBD5E1'><b style='font-size:22px;color:#fff'>{pred['p_up'] * 100:.1f}%</b>
          chance of a rise</span></div>
      {ui.gauge(pred['p_up'], col)}
      <p class='muted' style='margin:10px 0 0'>Typical range (±1σ): <b style='color:#E2E8F0'>
        PKR {lo:,.2f} – {hi:,.2f}</b>. In testing, the price ended inside this range
        {meta['range_coverage']['observed'] * 100:.0f}% of the time.</p>
      {conf_html}
      <hr style='margin:12px 0'>
      <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px'>
        <div><div class='muted'>Tested accuracy</div><b style='color:#fff;font-size:18px'>
          {wf['accuracy'] * 100:.1f}%</b><div class='muted'>all 12 stocks · {wf['test_rows']:,}</div></div>
        {stock_html}
        <div><div class='muted'>Simple rule</div>
          <b style='color:#fff;font-size:18px'>{wf['baseline_accuracy'] * 100:.1f}%</b>
          <div class='muted'>{BASELINE_SHORT[wf['best_baseline']].lower()}</div></div>
      </div></div>""",
        unsafe_allow_html=True,
    )


def explanation_chart(contrib: pd.Series, title: str) -> go.Figure:
    top = contrib.head(8)[::-1]
    fig = go.Figure(
        go.Bar(
            x=top.values,
            y=[config.FEATURE_LABELS[f] for f in top.index],
            orientation="h",
            marker=dict(color=[GREEN if v > 0 else RED for v in top.values], cornerradius=4),
            hovertemplate="%{y}: %{x:+.3f}<extra></extra>",
        )
    )
    fig.update_xaxes(zeroline=True, zerolinecolor="#94A3B8", title="← pushes towards DOWN   ·   pushes towards UP →")
    return ui.style(fig, 340, title)


def plain_reasons(contrib: pd.Series, feats: pd.Series) -> list[str]:
    """Top three reasons in plain words."""
    out = []
    for f in contrib.head(3).index:
        side = "UP" if contrib[f] > 0 else "DOWN"
        out.append(f"**{config.FEATURE_LABELS[f]}** = {feats[f]:.3f} pushes towards **{side}**")
    return out


# ================================================================ charts
def price_chart(df: pd.DataFrame, name: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.76, 0.24])
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Price",
            increasing_line_color=GREEN,
            decreasing_line_color=RED,
            increasing_fillcolor=GREEN,
            decreasing_fillcolor=RED,
        ),
        row=1,
        col=1,
    )
    for col, color in [("SMA_20", AMBER), ("SMA_50", VIOLET)]:
        fig.add_trace(
            go.Scatter(x=df.index, y=df[col], name=col.replace("_", " "), line=dict(color=color, width=1.5)),
            row=1,
            col=1,
        )
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["BB_Upper"],
            line=dict(color=BLUE, width=1, dash="dot"),
            showlegend=False,
            hoverinfo="skip",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["BB_Lower"],
            name="Bollinger bands",
            fill="tonexty",
            fillcolor="rgba(59,130,246,0.07)",
            hoverinfo="skip",
            line=dict(color=BLUE, width=1, dash="dot"),
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df["Volume"],
            name="Volume",
            opacity=0.55,
            showlegend=False,
            marker_color=[GREEN if c >= o else RED for c, o in zip(df["Close"], df["Open"])],
        ),
        row=2,
        col=1,
    )
    fig.update_yaxes(title_text="PKR", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return ui.style(fig, 560, f"{name}: price, moving averages and volume")


def indicator_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        subplot_titles=[
            "RSI (14): above 70 overbought, below 30 oversold",
            "MACD",
            "Stochastic: above 80 overbought, below 20 oversold",
        ],
    )
    fig.add_hrect(y0=30, y1=70, fillcolor="rgba(148,163,184,0.06)", line_width=0, row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["RSI_14"], name="RSI", line=dict(color=VIOLET, width=2)), 1, 1)
    for y, c in [(70, RED), (30, GREEN)]:
        fig.add_hline(y=y, line_dash="dash", line_color=c, opacity=0.7, row=1, col=1)
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df["MACD_Hist"],
            name="Histogram",
            opacity=0.6,
            marker_color=[GREEN if v >= 0 else RED for v in df["MACD_Hist"]],
        ),
        2,
        1,
    )
    fig.add_trace(go.Scatter(x=df.index, y=df["MACD"], name="MACD", line=dict(color=BLUE, width=2)), 2, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["MACD_Signal"], name="Signal", line=dict(color=AMBER)), 2, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["Stoch_K"], name="%K", line=dict(color="#22D3EE")), 3, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["Stoch_D"], name="%D", line=dict(color=AMBER, dash="dash")), 3, 1)
    for y, c in [(80, RED), (20, GREEN)]:
        fig.add_hline(y=y, line_dash="dash", line_color=c, opacity=0.7, row=3, col=1)
    fig.update_yaxes(range=[0, 100], row=1, col=1)
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    fig.update_annotations(font=dict(size=13, color="#CBD5E1"), x=0, xanchor="left")
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    fig = ui.style(fig, 640)
    fig.update_layout(margin=dict(t=40), legend=dict(y=-0.06))
    return fig


def pattern_chart(df: pd.DataFrame, p: dict, name: str) -> go.Figure:
    """Candles for the last 60 days with the pattern's measured levels."""
    pos, sig = p["positions"], p["signal"]
    color = GREEN if sig == "BULLISH" else RED if sig == "BEARISH" else AMBER
    d = df.tail(60)
    fig = go.Figure(
        go.Candlestick(
            x=d.index,
            open=d["Open"],
            high=d["High"],
            low=d["Low"],
            close=d["Close"],
            increasing_line_color=GREEN,
            decreasing_line_color=RED,
            showlegend=False,
        )
    )
    levels = [
        ("resistance", "Resistance", RED, "dash"),
        ("support", "Support", GREEN, "dash"),
        ("neckline", "Neckline", AMBER, "dot"),
        ("target", "Measured-move level", color, "dash"),
        ("stop_loss", "Pattern fails beyond", VIOLET, "dot"),
    ]
    drawn = set()
    for key, label, c, dash in levels:
        v = pos.get(key)
        if v and round(v, 2) not in drawn:
            drawn.add(round(v, 2))
            fig.add_hline(
                y=v,
                line_dash=dash,
                line_color=c,
                annotation_text=f"{label} {v:,.2f}",
                annotation_font_color=c,
            )
    for dk, pk, lbl in [
        ("peak1_date", "peak1_price", "Peak 1"),
        ("peak2_date", "peak2_price", "Peak 2"),
        ("trough1_date", "trough1_price", "Trough 1"),
        ("trough2_date", "trough2_price", "Trough 2"),
        ("left_shoulder_date", "left_shoulder_price", "L shoulder"),
        ("head_date", "head_price", "Head"),
        ("right_shoulder_date", "right_shoulder_price", "R shoulder"),
    ]:
        if dk in pos:
            fig.add_annotation(
                x=pos[dk],
                y=pos[pk],
                text=lbl,
                showarrow=True,
                arrowhead=2,
                arrowcolor=color,
                font=dict(color=color),
                bgcolor=ui.SURFACE2,
            )
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
    return ui.style(fig, 420, f"{name}: {p['name']}")


# ================================================================ stock tabs
def tab_why(results: dict, arts: dict, feats_row: pd.Series) -> None:
    ui.callout(
        "Each chart shows which indicators pushed the <b>Logistic Regression</b> member towards UP "
        "or DOWN, compared with an average day in the training data. The other two members are "
        "shown as votes.",
        "info",
        "🧠",
    )
    names = {"lr": "Logistic Regression", "rf": "Random Forest", "gb": "Gradient Boosting"}
    for h, r in results.items():
        ui.section(config.HORIZONS[h], f"leans {r['direction']} · {r['p_up'] * 100:.1f}% chance of a rise")
        c1, c2 = st.columns([3, 2], gap="large")
        with c1:
            st.plotly_chart(explanation_chart(r["contrib"], "What pushed the forecast"), width="stretch")
        with c2:
            st.markdown("**Top reasons**")
            for line in plain_reasons(r["contrib"], feats_row):
                st.markdown(f"- {line}")
            st.markdown("**How each model voted** (chance of a rise)")
            for k, v in r["members"].items():
                st.progress(
                    min(max(v, 0.0), 1.0),
                    text=f"{names[k]}: {v * 100:.1f}% (weight {config.ENSEMBLE_WEIGHTS[k]:.0%})",
                )
            imp = pd.Series(arts[h]["meta"]["global_importance"]).head(5)
            st.markdown("**Most important features overall**")
            st.markdown(
                " ".join(ui.badge(config.FEATURE_LABELS[f], "info") for f in imp.index),
                unsafe_allow_html=True,
            )


def tab_signals(ind: pd.Series) -> None:
    ui.section("Indicator readings", "textbook rules of thumb, not tested predictions")
    price = ind["Close"]
    rows = [
        (
            "RSI (14)",
            f"{ind['RSI_14']:.1f}",
            "overbought (>70)" if ind["RSI_14"] > 70 else "oversold (<30)" if ind["RSI_14"] < 30 else "neutral",
        ),
        ("MACD", f"{ind['MACD']:.3f}", "above zero (bullish)" if ind["MACD"] > 0 else "below zero (bearish)"),
        (
            "MACD histogram",
            f"{ind['MACD_Hist']:.3f}",
            "rising momentum" if ind["MACD_Hist"] > 0 else "falling momentum",
        ),
        (
            "Bollinger position",
            f"{ind['bb_position']:.2f}",
            "near upper band"
            if ind["bb_position"] > 0.8
            else "near lower band"
            if ind["bb_position"] < 0.2
            else "middle",
        ),
        (
            "Stochastic %K",
            f"{ind['Stoch_K']:.1f}",
            "overbought (>80)" if ind["Stoch_K"] > 80 else "oversold (<20)" if ind["Stoch_K"] < 20 else "neutral",
        ),
        (
            "Volume vs 20-day avg",
            f"{ind['volume_ratio']:.2f}x",
            "high" if ind["volume_ratio"] > 1.5 else "low" if ind["volume_ratio"] < 0.5 else "normal",
        ),
        (
            "Price vs SMA 20",
            f"{price:,.0f} vs {ind['SMA_20']:,.0f}",
            "above" if price > ind["SMA_20"] else "below",
        ),
        (
            "Price vs SMA 50",
            f"{price:,.0f} vs {ind['SMA_50']:,.0f}",
            "above" if price > ind["SMA_50"] else "below",
        ),
        ("ATR (14) / price", f"{ind['atr_norm'] * 100:.2f}%", "daily volatility"),
    ]
    st.dataframe(
        pd.DataFrame(rows, columns=["Indicator", "Value", "Textbook reading"]),
        hide_index=True,
        width="stretch",
    )


def tab_patterns(df: pd.DataFrame, name: str) -> None:
    pats = detect_patterns(df, window=60)
    summ = get_pattern_summary(pats)
    ui.callout(
        "Success rates below are <b>reported in the literature for US stocks</b> (Bulkowski, 2005; "
        "Nison, 1991). This project did not measure them on PSX data. The levels are geometric "
        "measurements, not buy or sell advice.",
        "warn",
        "⚠️",
    )
    st.markdown(f"**{summ['summary_text']}**")
    if not pats:
        st.write("No pattern found in the last 60 trading days.")
    for p in pats:
        ui.section(
            f"{p['icon']} {p['name']}",
            f"{p['type']} · {p['signal'].lower()} · literature rate {p['literature_rate']}",
        )
        st.plotly_chart(pattern_chart(df, p, name), width="stretch")
        st.markdown(f"{p['description']}  \n{p['what_it_means']}  \n*Source: {p['source']}*")


def tab_monitoring(arts: dict, ticker: str, feats: pd.DataFrame) -> None:
    ui.callout(
        "<b>Prediction audit log.</b> Every prediction shown in this app is saved with the model "
        "version. After the horizon passes, it is checked against the real price.",
        "info",
        "🛰️",
    )
    if st.button("Check logged predictions against real prices"):
        log = monitoring.read_log()
        prices = {t: get_prices(t)[0] for t in log["ticker"].dropna().unique()}
        try:
            monitoring.resolve_log(prices)
        except OSError:
            st.warning("The log file is open in another program. Close it and try again.")
    log = monitoring.read_log()
    if log.empty:
        st.write("No predictions logged yet.")
    else:
        done = log.dropna(subset=["correct"])
        items = [
            ("Logged predictions", f"{len(log):,}", "saved on this computer"),
            ("Checked so far", f"{len(done):,}", "horizon has passed"),
        ]
        if len(done):
            items.append(
                (
                    "Live accuracy",
                    f"{done['correct'].astype(float).mean() * 100:.1f}%",
                    f"n = {len(done)}; too few to judge" if len(done) < 100 else f"n = {len(done)}",
                    "warn" if len(done) < 100 else "neutral",
                )
            )
        ui.kpis(items)
        st.dataframe(log.sort_values("logged_utc", ascending=False), hide_index=True, width="stretch", height=280)

    ui.section("Data drift for this stock", "last 60 trading days vs training data")
    st.caption("PSI below 0.10 is stable; above 0.25 is a major shift and a reason to retrain.")
    h0 = next(iter(arts))
    recent = feats[config.FEATURES].dropna().tail(60)
    st.dataframe(
        monitoring.drift_table(arts[h0]["meta"]["drift_edges"], recent).style.format({"psi": "{:.3f}"}),
        hide_index=True,
        width="stretch",
    )


@st.cache_data(show_spinner=False)
def load_wf_predictions(h: int) -> pd.DataFrame:
    """Every walk-forward prediction (local file made by run_pipeline.py; not in git)."""
    path = config.REPORT_DIR / f"wf_predictions_h{h}.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(
        path, parse_dates=["Date"], usecols=["Date", "ticker", "y", "p_up", "pred_model", "Close", "fwd_ret"]
    )


def tab_track(ticker: str, arts: dict, days: int) -> None:
    """How this stock's past predictions turned out."""
    recs = {h: stock_record(h, ticker) for h in arts}
    if not any(recs.values()):
        st.info("This ticker was not part of the evaluation, so it has no track record.")
        return
    items = []
    for h, r in recs.items():
        if r:
            items.append(
                (
                    f"{config.HORIZONS[h]}: right",
                    f"{r['acc'] * 100:.1f}%",
                    f"simple rule {r['rule'] * 100:.1f}% · {r['n']:,} tests",
                    "good" if r["acc"] > r["rule"] else "warn",
                )
            )
    ui.kpis(items)
    wf = load_wf_predictions(1)
    if wf.empty:
        st.info(
            "The day-by-day history needs `reports/wf_predictions_h1.csv`. "
            "Run `python scripts/run_pipeline.py` to create it."
        )
        return
    d = wf[wf["ticker"] == ticker].sort_values("Date").tail(days)
    if d.empty:
        return
    d = d.assign(right=(d["pred_model"] == d["y"]))
    ui.section("Past next-day predictions", f"last {len(d)} tested days · green = right, red = wrong")
    fig = go.Figure(
        go.Scatter(
            x=d["Date"],
            y=d["Close"],
            mode="lines",
            line=dict(color="#475569", width=1.5),
            name="Close",
            hoverinfo="skip",
        )
    )
    for ok, color, name in [(True, GREEN, "Right"), (False, RED, "Wrong")]:
        e = d[d["right"] == ok]
        fig.add_trace(
            go.Scatter(
                x=e["Date"],
                y=e["Close"],
                mode="markers",
                name=name,
                marker=dict(
                    color=color,
                    size=7,
                    symbol=["triangle-up" if v else "triangle-down" for v in e["pred_model"]],
                ),
                customdata=np.c_[e["p_up"] * 100, e["fwd_ret"] * 100],
                hovertemplate="%{x|%d %b %Y}<br>Chance of a rise %{customdata[0]:.1f}%<br>"
                "Next day %{customdata[1]:+.2f}%<extra>" + name + "</extra>",
            )
        )
    fig.update_layout(yaxis_title="PKR")
    st.plotly_chart(ui.style(fig, 400), width="stretch")
    acc = d["right"].mean()
    st.caption(
        f"Triangles point the way the model leaned. Over these {len(d)} days it was right "
        f"{acc * 100:.1f}% of the time. A run of greens or reds this short is normal luck."
    )
    last = d.tail(15).iloc[::-1]
    st.dataframe(
        pd.DataFrame(
            {
                "Date": last["Date"].dt.strftime("%d %b %Y"),
                "Model said": np.where(last["pred_model"] == 1, "▲ UP", "▼ DOWN"),
                "Chance of a rise": (last["p_up"] * 100).round(1).astype(str) + "%",
                "What happened": np.where(last["y"] == 1, "rose", "fell or flat"),
                "Next-day move": (last["fwd_ret"] * 100).map("{:+.2f}%".format),
                "Result": np.where(last["right"], "✅ right", "❌ wrong"),
            }
        ),
        hide_index=True,
        width="stretch",
    )


# ================================================================ project page
def tab_evaluation(arts: dict) -> None:
    ui.callout(
        "These results come from <b>walk-forward validation</b>: the model was retrained every "
        "quarter using only past data and tested on the following quarter, across "
        f"{len(next(iter(arts.values()))['meta']['stocks'])} stocks. It is our best estimate "
        "of how the model would have done in real time.",
        "info",
        "🧪",
    )
    for h, a in arts.items():
        wf = a["meta"]["walk_forward"]
        pv = wf["paired_vs_baseline"]
        ch = wf["paired_vs_chance"]
        sig = pv["p_value"] < config.ALPHA
        ui.section(a["meta"]["label"], f"{wf['test_period'][0]} to {wf['test_period'][1]}")
        ui.kpis(
            [
                (
                    "Model accuracy",
                    f"{wf['accuracy'] * 100:.1f}%",
                    f"95% CI {wf['acc_ci'][0] * 100:.1f}–{wf['acc_ci'][1] * 100:.1f}%",
                ),
                (
                    "Best simple rule",
                    f"{wf['baseline_accuracy'] * 100:.1f}%",
                    BASELINE_SHORT[wf["best_baseline"]],
                ),
                (
                    "Model minus rule",
                    f"{pv['diff'] * 100:+.1f} pts",
                    f"{p_text(pv['p_value'])} · {'significant' if sig else 'not significant'}",
                    "good" if sig and pv["diff"] > 0 else "warn",
                ),
                ("Against a coin flip", f"{ch['diff'] * 100:+.1f} pts", p_text(ch["p_value"])),
            ]
        )
        path = config.REPORT_DIR / f"overall_h{h}.csv"
        if path.exists():
            with st.expander("Full table: every method and metric"):
                t = pd.read_csv(path)
                st.dataframe(
                    t.style.format({c: "{:.3f}" for c in t.columns if t[c].dtype.kind == "f"}),
                    hide_index=True,
                    width="stretch",
                )
    ui.section("Figures from the report")
    figs = [
        ("fig1_accuracy_vs_baselines.png", "Accuracy with 95% confidence intervals"),
        ("fig2_sector_and_period.png", "Results by sector and by year"),
        ("fig3_leakage_experiment.png", "How evaluation mistakes inflate accuracy"),
        ("fig5_calibration.png", "Calibration of predicted probabilities"),
    ]
    cols = st.columns(2)
    for i, (fig, cap) in enumerate(f for f in figs if (FIG_DIR / f[0]).exists()):
        cols[i % 2].image(str(FIG_DIR / fig), caption=cap)


def tab_tuning() -> None:
    path = config.REPORT_DIR / "tuning" / "final_test.csv"
    if not path.exists():
        st.info("Run `python scripts/tuning_experiment.py` to create these results.")
        return
    ui.callout(
        "Can better training make the forecast accurate? 42 model settings per horizon (Logistic "
        "Regression, Random Forest, Gradient Boosting, an LSTM neural network; with and without 7 "
        "market-wide features) were tuned on <b>2010–2019 only</b>, then tested <b>once</b> on "
        "2020–2026.",
        "info",
        "🔬",
    )
    t = pd.read_csv(path)
    names = {
        "tuned_best": "Best tuned model",
        "tuned_ensemble": "Tuned ensemble",
        "lstm": "LSTM neural network",
        "current": "Current project model",
        "persistence": "Repeat the last move",
    }
    for h, g in t.groupby("horizon"):
        g = g.sort_values("accuracy", ascending=True)
        colors = [ui.BRAND if m == "tuned_best" else BLUE if m == "current" else GREY for m in g["model"]]
        # Dots, not bars: bars on a cut axis would exaggerate small differences.
        fig = go.Figure(
            go.Scatter(
                x=g["accuracy"] * 100,
                y=[names[m] for m in g["model"]],
                mode="markers+text",
                marker=dict(color=colors, size=14, line=dict(color=ui.BG, width=2)),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=(g["ci_high"] - g["accuracy"]) * 100,
                    arrayminus=(g["accuracy"] - g["ci_low"]) * 100,
                    color="#64748B",
                    thickness=2,
                ),
                text=[f"{a * 100:.1f}%" for a in g["accuracy"]],
                textposition="top center",
                hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
            )
        )
        fig.add_vline(
            x=50,
            line_dash="dot",
            line_color="#94A3B8",
            annotation_text="coin flip",
            annotation_position="bottom right",
        )
        fig.update_xaxes(range=[46, 56], title="Accuracy on 2020–2026 (%), with 95% interval")
        fig.update_yaxes(range=[-0.6, len(g) - 0.3])
        st.plotly_chart(ui.style(fig, 300, config.HORIZONS[int(h)]), width="stretch")
    best = t[(t["horizon"] == 1) & (t["model"] == "tuned_best")].iloc[0]
    ui.callout(
        f"Next day: the best tuned model reached <b>{best['accuracy'] * 100:.1f}%</b>, "
        f"{best['vs_current_points']:+.1f} points above the current model ({p_text(best['vs_current_p'])}, "
        "not significant). After 0.15% trading costs it still earned less than buy-and-hold. Seven days: "
        "no gain. <b>So the app keeps its current model</b> (decision log, entry 24).",
        "warn",
        "⚖️",
    )


def tab_practice() -> None:
    """How each idea taught in the course shows up in this project."""
    ui.section("The six-step data science process", "Lecture 1: the responsibility at each step")
    st.dataframe(
        pd.DataFrame(
            [
                (
                    "1. Collection",
                    "Legal, ethical, private",
                    "Public prices only; no personal data; download hashed",
                    "docs/DATA_PROTOCOL.md",
                ),
                (
                    "2. Cleaning",
                    "Transparent, no manipulation",
                    "Seven written rules; every change counted",
                    "reports/cleaning_log.csv",
                ),
                (
                    "3. Exploration",
                    "Avoid confirmation bias",
                    "Null hypotheses tested; negative results reported",
                    "reports/robust.json",
                ),
                (
                    "4. Modelling",
                    "Appropriate and explainable",
                    "Simple models; tested only on later, unseen days",
                    "psx_insight/evaluation.py",
                ),
                (
                    "5. Deployment",
                    "Monitored and accountable",
                    "Every prediction logged; drift check; rollback plan",
                    "docs/MONITORING_PLAN.md",
                ),
                (
                    "6. Storytelling",
                    "Clear, never deceptive",
                    "Accuracy and baseline beside every prediction",
                    "This dashboard",
                ),
            ],
            columns=["Step", "Responsibility", "What was done", "Evidence"],
        ),
        hide_index=True,
        width="stretch",
    )
    ui.section("The four areas of professional responsibility")
    st.dataframe(
        pd.DataFrame(
            [
                (
                    "Confidentiality",
                    "No private or client data is used; the prediction log stays on this computer",
                ),
                (
                    "Competence",
                    "Only methods the author can explain; an unexplained deep-learning model was dropped",
                ),
                (
                    "Intellectual property",
                    "Open-source libraries listed; sources cited; price data not republished; MIT licence",
                ),
                ("Computer misuse", "Public endpoints, slow request rate, no bypassing of logins or limits"),
            ],
            columns=["Area", "How it is met"],
        ),
        hide_index=True,
        width="stretch",
    )
    ui.callout(
        "<b>An ethical dilemma, and the decision.</b> The first version showed large BUY and SELL "
        "arrows. They looked impressive, but the models had not been shown to beat a simple rule, so "
        "they could have cost someone money. They were removed. <i>Who is affected?</i> came before "
        "<i>does it look good?</i>",
        "brand",
        "🧭",
    )


def tab_about(arts: dict) -> None:
    meta = next(iter(arts.values()))["meta"]
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown(f"""
**Author.** Umar Qasim (Roll No. 100), individual semester project for Professional Practices
(Data Science), Institute of Management Sciences, Peshawar. Instructor: Sir Arbab Waseem Abbas.

**Purpose.** An educational study of how well PSX price direction can be predicted when the
evaluation is done correctly. **Not investment advice**; do not use it to trade.

**Data.** {config.DATA_SOURCE}. Public market data only; no personal data is collected.
Raw files are kept unchanged with a provenance record; every cleaning step is logged
(`reports/cleaning_log.csv`). Training period {meta['train_period'][0]} to {meta['train_period'][1]},
{len(meta['stocks'])} stocks.
""")
    with c2:
        st.markdown(f"""
**Model.** Weighted ensemble of Logistic Regression ({config.ENSEMBLE_WEIGHTS['lr']:.0%}),
Random Forest ({config.ENSEMBLE_WEIGHTS['rf']:.0%}) and Gradient Boosting
({config.ENSEMBLE_WEIGHTS['gb']:.0%}); threshold fixed at {config.DECISION_THRESHOLD}.
Version `{meta['model_version']}`.

**Known limitations.** Markets are noisy and past patterns may not continue. The accuracy
figures describe the past test period only. Custom tickers outside the 12 studied stocks
were never evaluated. Pattern success rates come from US literature, not PSX tests.

**Documents.** README, model card, data protocol, decision log, ethics checklist, risk
register, monitoring plan, requirements, design and test report are in the `docs/` folder.
""")


def page_project(arts: dict) -> None:
    ui.page_header(
        "📑",
        "Results and method",
        "How the model was tested, what it achieved, the tuning experiment, and how the "
        "course's professional-practice rules were applied.",
    )
    tabs = st.tabs(["🧪 Model results", "🔬 Tuning experiment", "🎓 Professional practice", "ℹ️ About"])
    with tabs[0]:
        tab_evaluation(arts)
    with tabs[1]:
        tab_tuning()
    with tabs[2]:
        tab_practice()
    with tabs[3]:
        tab_about(arts)


# ================================================================ home page
def page_home(arts: dict) -> None:
    w1, w7 = (arts[h]["meta"]["walk_forward"] if h in arts else None for h in (1, 7))
    rows = sum(a["meta"]["walk_forward"]["test_rows"] for a in arts.values())
    ui.hero(
        "Professional Practices · Data Science semester project",
        "Can machine learning predict the Pakistan Stock Exchange?",
        "Forecasts for 12 PSX companies, tested on 2010 to 2026 data. Each one comes with how accurate "
        "the model was in testing, how a simple rule did, and why the model leans that way.",
        [
            ("12 stocks · 5 sectors", "brand"),
            (f"{rows:,} tested predictions", "info"),
            ("Walk-forward testing", "info"),
            ("Explainable", "info"),
            ("Not financial advice", "warn"),
        ],
    )

    ui.section("What the project found")
    items = []
    if w1:
        items.append(
            (
                "Next trading day",
                f"{w1['accuracy'] * 100:.1f}%",
                f"simple rule {w1['baseline_accuracy'] * 100:.1f}% · {p_text(w1['paired_vs_baseline']['p_value'])}",
            )
        )
    if w7:
        items.append(
            (
                "7 trading days",
                f"{w7['accuracy'] * 100:.1f}%",
                f"simple rule {w7['baseline_accuracy'] * 100:.1f}% · {p_text(w7['paired_vs_baseline']['p_value'])}",
            )
        )
    bt = config.REPORT_DIR / "backtest.json"
    if bt.exists():
        b = json.loads(bt.read_text())["by_cost"]["0.0015"]
        items.append(
            (
                "Trading on it, 0.15% cost",
                f"{b['model']['annual'] * 100:+.0f}% / yr",
                f"buy and hold {b['buy_hold']['annual'] * 100:+.0f}% / yr",
                "warn",
            )
        )
    tune = config.REPORT_DIR / "tuning" / "final_test.csv"
    if tune.exists():
        t = pd.read_csv(tune)
        best = t[(t["horizon"] == 1) & (t["model"] == "tuned_best")].iloc[0]
        items.append(
            (
                "Best tuned model",
                f"{best['accuracy'] * 100:.1f}%",
                f"2020–2026 · vs current {p_text(best['vs_current_p'])}",
            )
        )
    ui.kpis(items)
    ui.callout(
        "<b>The answer:</b> price direction is only slightly predictable, and not reliably better "
        "than a one-line rule. Reporting that plainly, with the evidence, is the point of the project.",
        "brand",
        "💡",
    )

    ui.section("How it works")
    ui.steps(
        [
            (
                "Collect and clean",
                "Daily prices from Yahoo Finance, 7 written cleaning rules, share-split errors repaired.",
            ),
            ("Build features", "17 scale-free indicators: returns, RSI, MACD, Bollinger, volume."),
            (
                "Test on the future",
                "Train on the past, test on the next quarter, never shuffle. Compare with simple rules.",
            ),
            ("Explain and monitor", "Show why each forecast leans UP or DOWN, log it, and check it later."),
        ]
    )

    ui.section("Start here")
    c = st.columns(4)
    for col, (label, target, text) in zip(
        c,
        [
            ("🔎 Analyse a stock", "🔎 Stock analysis", "Forecast, reasons and charts for one company"),
            ("🎯 Track record", "🎯 Track record", "How often every prediction was right"),
            ("💸 Backtest", "💸 Backtest", "Would following it have made money?"),
            ("🎮 Play the game", "🎮 Can you beat it?", "Can you predict better than a coin?"),
        ],
    ):
        with col:
            st.button(
                label,
                key=f"go_{target}",
                width="stretch",
                type="primary",
                on_click=lambda t=target: st.session_state.update(nav=t),
            )
            st.caption(text)


# ================================================================ stock page
def page_stock(arts: dict) -> None:
    with st.sidebar:
        ui.nav_label("Stock")
        labels = {f"{t.replace('.KA', '')} · {n}": t for t, (n, _) in config.STOCKS.items()}
        choice = st.selectbox("Select stock", list(labels), key="stock_choice")
        custom = st.text_input("Custom ticker (not evaluated)", placeholder="e.g. TRG.KA")
        chart_days = st.slider("Chart history (trading days)", 30, 400, 180, 30)
        if st.button("🔄 Refresh live prices", width="stretch"):
            refresh_prices()
    ticker = custom.strip().upper() if custom.strip() else labels[choice]
    name = ticker.replace(".KA", "")

    with st.spinner(f"Loading and analysing {name}…"):
        prices, is_live = get_prices(ticker)
    if prices.empty or len(prices) < 80:
        ui.page_header("🔎", name)
        st.error(f"Not enough data for {ticker}. Check the ticker (PSX tickers end in .KA).")
        return
    feats = add_indicators(prices)
    last = feats.iloc[-1]
    if last[config.FEATURES].isna().any():
        st.error("Latest features are incomplete (too little recent data).")
        return

    company, sector = config.STOCKS.get(ticker, ("Custom ticker", "Not evaluated"))
    price, prev = float(last["Close"]), float(feats["Close"].iloc[-2])
    chg = price / prev - 1
    year = feats["Close"].tail(252)
    lo52, hi52 = float(year.min()), float(year.max())
    data_badge = (
        ui.badge(f"Live · last close {feats.index[-1]:%d %b %Y}", "good")
        if is_live
        else ui.badge(f"Saved prices to {feats.index[-1]:%d %b %Y}", "warn")
    )
    st.markdown(
        f"""<div class='card' style='margin-bottom:14px'>
      <div style='display:flex;justify-content:space-between;flex-wrap:wrap;gap:16px;align-items:center'>
        <div><div class='eyebrow'>🔎 Stock analysis</div>
          <div style='font-size:30px;font-weight:700;color:#fff;line-height:1.2'>{ui.esc(name)}
            <span style='font-size:16px;color:#94A3B8;font-weight:500'>{ui.esc(company)}</span></div>
          <div style='margin-top:8px'>{ui.badge(sector, 'info')}{data_badge}</div></div>
        <div style='text-align:right'><div class='muted'>Last close</div>
          <div style='font-size:30px;font-weight:700;color:#fff'>PKR {price:,.2f}</div>
          <div style='color:{GREEN if chg >= 0 else RED};font-weight:600'>
            {'▲' if chg >= 0 else '▼'} {abs(chg) * 100:.2f}% on the day</div></div>
      </div>
      <div style='display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:18px;margin-top:16px'>
        <div><div class='muted'>52-week range</div>{ui.range_bar(lo52, hi52, price)}
          <div class='muted' style='display:flex;justify-content:space-between'><span>{lo52:,.2f}</span>
          <span>{hi52:,.2f}</span></div></div>
        <div><div class='muted'>Volatility (last year)</div><b style='color:#fff;font-size:18px'>
          {year.pct_change().std() * np.sqrt(252) * 100:.0f}%</b></div>
        <div><div class='muted'>RSI (14)</div><b style='color:#fff;font-size:18px'>{last['RSI_14']:.0f}</b></div>
        <div><div class='muted'>Volume vs average</div><b style='color:#fff;font-size:18px'>
          {last['volume_ratio']:.2f}×</b></div>
      </div></div>""",
        unsafe_allow_html=True,
    )

    if ticker not in config.STOCKS:
        st.warning(f"{ticker} is not one of the 12 evaluated stocks. The accuracy figures shown do not apply to it.")
    if is_live:
        fetched = prices.attrs.get("fetched_at", datetime.now())
        ui.callout(
            f"<b>Live data.</b> Prices downloaded from Yahoo Finance at {fetched:%H:%M} on {fetched:%d %b %Y}. "
            f"Latest trading day available: <b>{feats.index[-1]:%d %b %Y}</b>. The forecast below uses these "
            "prices. Yahoo's PSX prices can be 1 to 3 trading days behind the exchange.",
            "good",
            "🟢",
        )
    else:
        ui.callout(
            f"<b>Offline mode.</b> Live prices could not be reached, so saved data up to "
            f"{feats.index[-1]:%d %b %Y} is shown.",
            "warn",
            "📴",
        )

    results = {h: predict(a, feats) for h, a in arts.items()}
    try:
        for h, r in results.items():
            monitoring.log_prediction(
                ticker, h, feats.index[-1], last["Close"], r["p_up"], arts[h]["meta"]["model_version"]
            )
    except OSError:  # e.g. the CSV is open in Excel: warn, do not crash
        st.warning("This prediction could not be logged (is logs/prediction_log.csv open in Excel?).")

    ui.section("Forecast", "probability that the price will be higher, with the model's tested record")
    cols = st.columns(len(results), gap="medium")
    for col, (h, r) in zip(cols, results.items()):
        with col:
            horizon_card(h, r, arts[h]["meta"], price, float(last["vol_20"]), ticker)
    if not all(beats_baseline(a["meta"]) for a in arts.values()):
        st.caption(
            "Grey means the model did no better than a simple rule in testing. Treat its direction "
            "as an experiment, not a signal."
        )
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button(
        "⬇️ Report (PDF)",
        pages.pdf_report(name, feats, results, arts),
        f"{name}_report.pdf",
        "application/pdf",
        width="stretch",
    )
    c2.download_button(
        "⬇️ Data (CSV)",
        feats.tail(chart_days).to_csv().encode(),
        f"{name}_data.csv",
        "text/csv",
        width="stretch",
    )

    st.write("")
    tabs = st.tabs(["🧠 Why", "🎯 Track record", "📊 Price chart", "📉 Indicators", "🔍 Patterns", "🛰️ Monitoring"])
    view = feats.tail(chart_days)
    with tabs[0]:
        tab_why(results, arts, last)
    with tabs[1]:
        tab_track(ticker, arts, chart_days)
    with tabs[2]:
        st.plotly_chart(price_chart(view, name), width="stretch")
    with tabs[3]:
        st.plotly_chart(indicator_chart(view), width="stretch")
        tab_signals(last)
    with tabs[4]:
        tab_patterns(feats, name)
    with tabs[5]:
        tab_monitoring(arts, ticker, feats)


# ================================================================ main
PAGES = [
    "🏠 Home",
    "🔎 Stock analysis",
    "🌐 Market overview",
    "⚖️ Compare and risk",
    "🎯 Track record",
    "💸 Backtest",
    "📑 Results and method",
    "🎮 Can you beat it?",
    "📚 Learn",
]
SLUGS = {
    "home": 0,
    "stock": 1,
    "overview": 2,
    "compare": 3,
    "track": 4,
    "backtest": 5,
    "results": 6,
    "game": 7,
    "learn": 8,
}


def main() -> None:
    arts = load_artifacts()
    if not arts:
        st.error("No trained models found. Run `python scripts/run_pipeline.py` first.")
        st.stop()
    meta0 = next(iter(arts.values()))["meta"]
    st.session_state["acc7"] = f"{arts[7]['meta']['walk_forward']['accuracy'] * 100:.1f}%" if 7 in arts else "-"
    if "nav" not in st.session_state:  # direct links such as ?page=backtest
        st.session_state["nav"] = PAGES[SLUGS.get(st.query_params.get("page", "home"), 0)]

    with st.sidebar:
        ui.sidebar_brand("Pakistan Stock Exchange forecasts")
        ui.nav_label("Menu")
        page = st.radio("Menu", PAGES, key="nav", label_visibility="collapsed")

    if page == "🏠 Home":
        page_home(arts)
    elif page == "🔎 Stock analysis":
        page_stock(arts)
    elif page == "🌐 Market overview":
        pages.page_overview(get_prices, arts)
    elif page == "⚖️ Compare and risk":
        pages.page_compare(get_prices)
    elif page == "🎯 Track record":
        pages.page_track(load_audit(), config.HORIZONS)
    elif page == "💸 Backtest":
        pages.page_backtest()
    elif page == "📑 Results and method":
        page_project(arts)
    elif page == "🎮 Can you beat it?":
        pages.page_game(get_prices)
    else:
        pages.page_learn()

    with st.sidebar:
        ui.nav_label("Model")
        st.markdown(
            f"<div class='muted'>Version <b style='color:#E2E8F0'>{meta0['model_version']}</b><br>"
            f"Trained on {meta0['train_period'][0]} – {meta0['train_period'][1]}<br>"
            "Ensemble: LR + RF + GB, fixed weights</div>",
            unsafe_allow_html=True,
        )
        st.write("")
        ui.callout("Educational project. <b>Not financial advice.</b>", "warn", "⚠️")
    ui.footer(meta0["model_version"])


if __name__ == "__main__":
    main()
