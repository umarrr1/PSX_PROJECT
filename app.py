"""PSX Insight dashboard (Streamlit).

    streamlit run app.py

What this app does
* Downloads recent PSX prices, computes the same features used in training,
  and shows the ensemble's probability that the price will be higher after
  1 and 7 trading days.
* Shows every prediction NEXT TO its honest track record: walk-forward
  accuracy with a 95% confidence interval and the best simple baseline.
* Explains each prediction (which indicators pushed it UP or DOWN).
* Logs every prediction for later checking, and monitors data drift.

It is an educational tool and not investment advice. The models are trained
by scripts/run_pipeline.py; this file only loads and displays them.
"""

from __future__ import annotations

import json
import time
from datetime import date

import joblib
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import dashboard_pages as pages
from psx_insight import config, data, explain, monitoring
from psx_insight.features import add_indicators
from psx_insight.patterns import detect_patterns, get_pattern_summary

GREEN, RED, AMBER, BLUE, GREY = "#2ea043", "#f85149", "#f0883e", "#388bfd", "#8b949e"
FIG_DIR = config.REPORT_DIR / "figures"

# ================================================================ page setup
st.set_page_config(page_title="PSX Insight", page_icon="📈", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("""
<style>
.stApp{background-color:#0e1117;}
[data-testid="stSidebar"]{background-color:#161b22;border-right:1px solid #30363d;}
[data-testid="stMetric"]{background-color:#161b22;border:1px solid #30363d;border-radius:12px;padding:12px;}
.stTabs [data-baseweb="tab-list"]{background-color:#161b22;border-radius:8px;padding:4px;}
.stTabs [aria-selected="true"]{background-color:#1f6feb;color:#ffffff;}
.stButton button,.stDownloadButton button{background:linear-gradient(135deg,#1f6feb,#388bfd);color:white;border:none;
  border-radius:8px;font-weight:600;}
.card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:18px;}
.muted{color:#8b949e;font-size:12px;}
</style>""", unsafe_allow_html=True)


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


@st.cache_data(ttl=3600, show_spinner=False)
def _live_prices(ticker: str, days: int) -> pd.DataFrame:
    """Live prices, cached for one hour. Raises when empty so that a failed
    download is never cached."""
    df = data.fetch_recent(ticker, days=days)
    if df.empty:
        raise LookupError("no data returned")
    return df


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
    return (wf["accuracy"] > wf["baseline_accuracy"]
            and wf["paired_vs_baseline"]["p_value"] < config.ALPHA)


BASELINE_NAMES = {"majority": "always predict the most common direction",
                  "persistence": "repeat the last move", "always_up": "always predict UP"}


# ================================================================ prediction
def predict(art: dict, feats: pd.DataFrame) -> dict:
    """Ensemble probability, member probabilities and LR explanation."""
    model = art["model"]
    row = feats[config.FEATURES].iloc[[-1]]
    p_up = float(model.predict_proba(row)[0, 1])
    members = {k: float(v[0]) for k, v in model.member_proba(row).items()}
    return {"p_up": p_up, "members": members,
            "direction": "UP" if p_up >= config.DECISION_THRESHOLD else "DOWN",
            "contrib": explain.lr_contributions(model, row)}


def horizon_card(h: int, pred: dict, meta: dict, price: float, vol20: float) -> None:
    """One card: direction, probability, 68% range and the honest track record."""
    wf = meta["walk_forward"]
    up = pred["direction"] == "UP"
    ok = beats_baseline(meta)
    # Colour is a claim: green/red only if the model has been shown to beat the baseline.
    col = (GREEN if up else RED) if ok else GREY
    band = vol20 * np.sqrt(h)
    lo, hi = price * (1 - band), price * (1 + band)
    verdict = (f"<span style='color:{GREEN}'>beats baseline ({p_text(wf['paired_vs_baseline']['p_value'])})</span>"
               if ok else
               f"<span style='color:{AMBER}'>NOT shown to beat the baseline</span>")
    st.markdown(f"""<div class='card' style='border:1px solid {col};'>
      <p class='muted' style='margin:0;text-transform:uppercase;'>{meta['label']}</p>
      <h2 style='color:{col if ok else "#e6edf3"};margin:6px 0;'>Leans {pred['direction']}</h2>
      <p style='color:#fff;margin:0;font-size:15px;'>Probability of UP: <b>{pred['p_up']*100:.1f}%</b></p>
      <p class='muted' style='margin:8px 0 0;'>Typical range (±1 σ, 68%): PKR {lo:,.2f} – {hi:,.2f}<br>
      In testing, the real price fell inside this range {meta['range_coverage']['observed']*100:.0f}% of the time.</p>
      <hr style='border-color:#30363d;margin:10px 0;'>
      <p class='muted' style='margin:0;'><b style='color:#fff'>Track record</b> (walk-forward,
      {wf['test_period'][0]} to {wf['test_period'][1]}, {wf['test_rows']:,} predictions)<br>
      Accuracy {wf['accuracy']*100:.1f}% (95% CI {wf['acc_ci'][0]*100:.1f}–{wf['acc_ci'][1]*100:.1f}%)<br>
      Best baseline ({BASELINE_NAMES[wf['best_baseline']]}): {wf['baseline_accuracy']*100:.1f}%<br>
      {verdict}</p></div>""", unsafe_allow_html=True)


def explanation_chart(contrib: pd.Series, title: str) -> go.Figure:
    top = contrib.head(8)[::-1]
    fig = go.Figure(go.Bar(
        x=top.values, y=[config.FEATURE_LABELS[f] for f in top.index], orientation="h",
        marker_color=[GREEN if v > 0 else RED for v in top.values]))
    fig.update_layout(title=title, height=330, paper_bgcolor="#0e1117", plot_bgcolor="#0e1117",
                      font=dict(color=GREY), margin=dict(l=10, r=10, t=40, b=10),
                      xaxis_title="Push towards DOWN (−) or UP (+), log-odds")
    fig.update_xaxes(gridcolor="#21262d", zeroline=True, zerolinecolor="#8b949e")
    return fig


def plain_reasons(contrib: pd.Series, feats: pd.Series) -> list[str]:
    """Top three reasons in plain words."""
    out = []
    for f in contrib.head(3).index:
        side = "UP" if contrib[f] > 0 else "DOWN"
        out.append(f"**{config.FEATURE_LABELS[f]}** = {feats[f]:.3f} pushes towards **{side}**")
    return out


# ================================================================ charts
def dark(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(paper_bgcolor="#0e1117", plot_bgcolor="#0e1117", font=dict(color=GREY),
                      height=height, margin=dict(l=10, r=10, t=50, b=10),
                      xaxis_rangeslider_visible=False,
                      legend=dict(bgcolor="#161b22", bordercolor="#30363d", borderwidth=1))
    fig.update_xaxes(gridcolor="#21262d")
    fig.update_yaxes(gridcolor="#21262d")
    return fig


def price_chart(df: pd.DataFrame, name: str) -> go.Figure:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                        row_heights=[0.75, 0.25])
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"],
                                 close=df["Close"], name="Price", increasing_line_color=GREEN,
                                 decreasing_line_color=RED), row=1, col=1)
    for col, color in [("SMA_20", AMBER), ("SMA_50", "#a371f7")]:
        fig.add_trace(go.Scatter(x=df.index, y=df[col], name=col.replace("_", " "),
                                 line=dict(color=color, width=1.2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["BB_Upper"], line=dict(color=BLUE, width=1, dash="dot"),
                             showlegend=False), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["BB_Lower"], name="Bollinger bands", fill="tonexty",
                             fillcolor="rgba(56,139,253,0.05)",
                             line=dict(color=BLUE, width=1, dash="dot")), row=1, col=1)
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", opacity=0.6,
                         marker_color=[GREEN if c >= o else RED for c, o in zip(df["Close"], df["Open"])]),
                  row=2, col=1)
    fig.update_layout(title=f"{name}: price, moving averages and volume")
    return dark(fig, 550)


def indicator_chart(df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=["RSI (14)", "MACD", "Stochastic"])
    fig.add_trace(go.Scatter(x=df.index, y=df["RSI_14"], name="RSI", line=dict(color="#a371f7")), 1, 1)
    for y, c in [(70, RED), (30, GREEN)]:
        fig.add_hline(y=y, line_dash="dash", line_color=c, row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["MACD"], name="MACD", line=dict(color=BLUE)), 2, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["MACD_Signal"], name="Signal", line=dict(color=AMBER)), 2, 1)
    fig.add_trace(go.Bar(x=df.index, y=df["MACD_Hist"], name="Histogram", opacity=0.7,
                         marker_color=[GREEN if v >= 0 else RED for v in df["MACD_Hist"]]), 2, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["Stoch_K"], name="%K", line=dict(color="#58a6ff")), 3, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df["Stoch_D"], name="%D", line=dict(color=AMBER, dash="dash")), 3, 1)
    for y, c in [(80, RED), (20, GREEN)]:
        fig.add_hline(y=y, line_dash="dash", line_color=c, row=3, col=1)
    fig.update_yaxes(range=[0, 100], row=1, col=1)
    fig.update_yaxes(range=[0, 100], row=3, col=1)
    return dark(fig, 600)


def pattern_chart(df: pd.DataFrame, p: dict, name: str) -> go.Figure:
    """Candles for the last 60 days with the pattern's measured levels."""
    pos, sig = p["positions"], p["signal"]
    color = GREEN if sig == "BULLISH" else RED if sig == "BEARISH" else AMBER
    d = df.tail(60)
    fig = go.Figure(go.Candlestick(x=d.index, open=d["Open"], high=d["High"], low=d["Low"],
                                   close=d["Close"], increasing_line_color=GREEN,
                                   decreasing_line_color=RED, showlegend=False))
    levels = [("resistance", "Resistance", RED, "dash"), ("support", "Support", GREEN, "dash"),
              ("neckline", "Neckline", AMBER, "dot"), ("target", "Measured-move level", color, "dash"),
              ("stop_loss", "Pattern fails beyond", "#a371f7", "dot")]
    drawn = set()
    for key, label, c, dash in levels:
        v = pos.get(key)
        if v and round(v, 2) not in drawn:
            drawn.add(round(v, 2))
            fig.add_hline(y=v, line_dash=dash, line_color=c, annotation_text=f"{label} {v:,.2f}",
                          annotation_font_color=c)
    for dk, pk, lbl in [("peak1_date", "peak1_price", "Peak 1"), ("peak2_date", "peak2_price", "Peak 2"),
                        ("trough1_date", "trough1_price", "Trough 1"),
                        ("trough2_date", "trough2_price", "Trough 2"),
                        ("left_shoulder_date", "left_shoulder_price", "L shoulder"),
                        ("head_date", "head_price", "Head"),
                        ("right_shoulder_date", "right_shoulder_price", "R shoulder")]:
        if dk in pos:
            fig.add_annotation(x=pos[dk], y=pos[pk], text=lbl, showarrow=True, arrowhead=2,
                               arrowcolor=color, font=dict(color=color), bgcolor="#1c2128")
    fig.update_layout(title=f"{name}: {p['name']}")
    return dark(fig, 420)


# ================================================================ tabs
def tab_why(results: dict, arts: dict, feats_row: pd.Series) -> None:
    st.markdown("Each chart shows which indicators pushed the **Logistic Regression** member "
                "towards UP or DOWN, compared with an average day in the training data. "
                "The other two members (Random Forest, Gradient Boosting) are shown as votes.")
    for h, r in results.items():
        st.markdown(f"#### {config.HORIZONS[h]}")
        c1, c2 = st.columns([3, 2])
        with c1:
            st.plotly_chart(explanation_chart(r["contrib"], "Why the model leans this way"),
                            width="stretch")
        with c2:
            st.markdown("**Top reasons**")
            for line in plain_reasons(r["contrib"], feats_row):
                st.markdown(f"- {line}")
            st.markdown("**Member votes (probability of UP)**")
            names = {"lr": "Logistic Regression", "rf": "Random Forest", "gb": "Gradient Boosting"}
            for k, v in r["members"].items():
                st.progress(min(max(v, 0.0), 1.0), text=f"{names[k]}: {v*100:.1f}% "
                            f"(weight {config.ENSEMBLE_WEIGHTS[k]:.0%})")
            imp = pd.Series(arts[h]["meta"]["global_importance"]).head(5)
            st.markdown("**Most important features overall** (permutation importance)")
            st.markdown(", ".join(config.FEATURE_LABELS[f] for f in imp.index))


def tab_signals(ind: pd.Series) -> None:
    st.caption("Textbook readings of each indicator. These are rules of thumb, not tested "
               "predictions; the model above is what was evaluated.")
    price = ind["Close"]
    rows = [
        ("RSI (14)", f"{ind['RSI_14']:.1f}",
         "overbought (>70)" if ind["RSI_14"] > 70 else "oversold (<30)" if ind["RSI_14"] < 30 else "neutral"),
        ("MACD", f"{ind['MACD']:.3f}", "above zero (bullish)" if ind["MACD"] > 0 else "below zero (bearish)"),
        ("MACD histogram", f"{ind['MACD_Hist']:.3f}", "rising momentum" if ind["MACD_Hist"] > 0 else "falling momentum"),
        ("Bollinger position", f"{ind['bb_position']:.2f}",
         "near upper band" if ind["bb_position"] > 0.8 else "near lower band" if ind["bb_position"] < 0.2 else "middle"),
        ("Stochastic %K", f"{ind['Stoch_K']:.1f}",
         "overbought (>80)" if ind["Stoch_K"] > 80 else "oversold (<20)" if ind["Stoch_K"] < 20 else "neutral"),
        ("Volume vs 20-day avg", f"{ind['volume_ratio']:.2f}x",
         "high" if ind["volume_ratio"] > 1.5 else "low" if ind["volume_ratio"] < 0.5 else "normal"),
        ("Price vs SMA 20", f"{price:,.0f} vs {ind['SMA_20']:,.0f}", "above" if price > ind["SMA_20"] else "below"),
        ("Price vs SMA 50", f"{price:,.0f} vs {ind['SMA_50']:,.0f}", "above" if price > ind["SMA_50"] else "below"),
        ("ATR (14) / price", f"{ind['atr_norm']*100:.2f}%", "daily volatility"),
    ]
    st.dataframe(pd.DataFrame(rows, columns=["Indicator", "Value", "Textbook reading"]),
                 hide_index=True, width="stretch")


def tab_patterns(df: pd.DataFrame, name: str) -> None:
    pats = detect_patterns(df, window=60)
    summ = get_pattern_summary(pats)
    st.info("Success rates shown below are **reported in the literature for US stocks** "
            "(Bulkowski, 2005; Nison, 1991). This project did not measure them on PSX data. "
            "The levels are geometric measurements, not buy or sell advice.")
    st.markdown(f"**{summ['summary_text']}**")
    if not pats:
        st.write("No pattern found in the last 60 trading days.")
    for p in pats:
        st.markdown(f"#### {p['icon']} {p['name']} · {p['type']} · {p['signal'].lower()} "
                    f"· literature rate {p['literature_rate']}")
        st.plotly_chart(pattern_chart(df, p, name), width="stretch")
        st.markdown(f"{p['description']}  \n{p['what_it_means']}  \n*Source: {p['source']}*")


def tab_evaluation(arts: dict) -> None:
    st.markdown("These results come from **walk-forward validation**: the model was retrained every "
                "quarter using only past data and tested on the following quarter, across "
                f"{len(next(iter(arts.values()))['meta']['stocks'])} stocks. It is the honest "
                "estimate of how the model would have done in real time.")
    for h, a in arts.items():
        wf = a["meta"]["walk_forward"]
        pv = wf["paired_vs_baseline"]
        st.markdown(f"#### {a['meta']['label']}")
        c = st.columns(4)
        c[0].metric("Model accuracy", f"{wf['accuracy']*100:.1f}%",
                    f"95% CI {wf['acc_ci'][0]*100:.1f}–{wf['acc_ci'][1]*100:.1f}", delta_color="off", delta_arrow="off")
        c[1].metric("Best baseline", f"{wf['baseline_accuracy']*100:.1f}%", wf["best_baseline"],
                    delta_color="off", delta_arrow="off")
        c[2].metric("Balanced accuracy", f"{wf['balanced_accuracy']*100:.1f}%")
        c[3].metric("Model minus baseline", f"{pv['diff']*100:+.1f} points",
                    f"95% CI {pv['ci'][0]*100:+.1f} to {pv['ci'][1]*100:+.1f}", delta_color="off", delta_arrow="off")
        sig = "significant" if pv["p_value"] < config.ALPHA else "not statistically significant"
        ch = wf["paired_vs_chance"]
        st.caption(f"Against the best baseline the difference is {sig} ({p_text(pv['p_value'])}). "
                   f"Against a coin flip the model is {ch['diff']*100:+.1f} points ({p_text(ch['p_value'])}).")
        path = config.REPORT_DIR / f"overall_h{h}.csv"
        if path.exists():
            t = pd.read_csv(path)
            st.dataframe(t.style.format({c: "{:.3f}" for c in t.columns if t[c].dtype.kind == "f"}),
                         hide_index=True, width="stretch")
    for fig, cap in [("fig1_accuracy_vs_baselines.png", "Accuracy with 95% confidence intervals"),
                     ("fig2_sector_and_period.png", "Results by sector and by year"),
                     ("fig3_leakage_experiment.png", "How evaluation mistakes inflate accuracy"),
                     ("fig5_calibration.png", "Calibration of predicted probabilities")]:
        if (FIG_DIR / fig).exists():
            st.image(str(FIG_DIR / fig), caption=cap)


def tab_monitoring(arts: dict, ticker: str, feats: pd.DataFrame) -> None:
    st.markdown("**Prediction audit log.** Every prediction shown in this app is saved with the "
                "model version. After the horizon passes, it is checked against the real price.")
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
        c = st.columns(3)
        c[0].metric("Logged predictions", len(log))
        c[1].metric("Checked so far", len(done))
        if len(done):
            c[2].metric("Live accuracy", f"{done['correct'].astype(float).mean()*100:.1f}%",
                        f"n={len(done)}; too few to judge" if len(done) < 100 else f"n={len(done)}",
                        delta_color="off", delta_arrow="off")
        st.dataframe(log.sort_values("logged_utc", ascending=False), hide_index=True, width="stretch")

    st.markdown("**Data drift** for this stock (last 60 trading days vs training data). "
                "PSI below 0.10 is stable; above 0.25 is a major shift and a reason to retrain.")
    h0 = next(iter(arts))
    recent = feats[config.FEATURES].dropna().tail(60)
    st.dataframe(monitoring.drift_table(arts[h0]["meta"]["drift_edges"], recent)
                 .style.format({"psi": "{:.3f}"}), hide_index=True, width="stretch")


def tab_practice() -> None:
    """How each idea taught in the course shows up in this project."""
    st.markdown("**The six-step data science process** (Lecture 1): the responsibility at each step, "
                "what this project does about it, and the file that proves it.")
    st.dataframe(pd.DataFrame([
        ("1. Collection", "Legal, ethical, private", "Public prices only; no personal data; download hashed", "docs/DATA_PROTOCOL.md"),
        ("2. Cleaning", "Transparent, no manipulation", "Seven written rules; every change counted", "reports/cleaning_log.csv"),
        ("3. Exploration", "Avoid confirmation bias", "Null hypotheses tested; negative results reported", "reports/robust.json"),
        ("4. Modelling", "Appropriate and explainable", "Simple models; tested only on later, unseen days", "psx_insight/evaluation.py"),
        ("5. Deployment", "Monitored and accountable", "Every prediction logged; drift check; rollback plan", "docs/MONITORING_PLAN.md"),
        ("6. Storytelling", "Clear, never deceptive", "Accuracy and baseline beside every prediction", "This dashboard"),
    ], columns=["Step", "Responsibility", "What was done", "Evidence"]), hide_index=True, width="stretch")
    st.markdown("**The four areas of professional responsibility**")
    st.dataframe(pd.DataFrame([
        ("Confidentiality", "No private or client data is used; the prediction log stays on this computer"),
        ("Competence", "Only methods the author can explain; an unexplained deep-learning model was dropped"),
        ("Intellectual property", "Open-source libraries listed; sources cited; price data not republished; MIT licence"),
        ("Computer misuse", "Public endpoints, slow request rate, no bypassing of logins or limits"),
    ], columns=["Area", "How it is met"]), hide_index=True, width="stretch")
    st.markdown("**An ethical dilemma, and the decision.** The first version showed large BUY and SELL arrows. "
                "They looked impressive, but the models had not been shown to beat a simple rule, so they could "
                "have cost someone money. They were removed. *Who is affected?* came before *does it look good?*")


def tab_about(arts: dict) -> None:
    meta = next(iter(arts.values()))["meta"]
    st.markdown(f"""
**Author.** Umar Qasim (Roll No. 100), individual semester project for Professional Practices
(Data Science), Institute of Management Sciences, Peshawar. Instructor: Sir Arbab Waseem Abbas.

**Purpose.** An educational study of how well PSX price direction can be predicted when the
evaluation is done correctly. **Not investment advice**; do not use it to trade.

**Data.** {config.DATA_SOURCE}. Public market data only; no personal data is collected.
Raw files are kept unchanged with a provenance record; every cleaning step is logged
(`reports/cleaning_log.csv`). Training period {meta['train_period'][0]} to {meta['train_period'][1]},
{len(meta['stocks'])} stocks.

**Model.** Weighted ensemble of Logistic Regression ({config.ENSEMBLE_WEIGHTS['lr']:.0%}),
Random Forest ({config.ENSEMBLE_WEIGHTS['rf']:.0%}) and Gradient Boosting
({config.ENSEMBLE_WEIGHTS['gb']:.0%}); threshold fixed at {config.DECISION_THRESHOLD}.
Version `{meta['model_version']}`.

**Known limitations.** Markets are noisy and past patterns may not continue. The accuracy
figures describe the past test period only. Custom tickers outside the 12 studied stocks
were never evaluated. Pattern success rates come from US literature, not PSX tests.

**Documents.** README, model card (`docs/MODEL_CARD.md`), data protocol, decision log,
ethics checklist, risk register and monitoring plan are in the `docs/` folder.
""")


# ================================================================ main
def main() -> None:
    st.markdown("<h1 style='color:#fff;margin:0;font-size:28px;'>📈 PSX Insight</h1>"
                "<p class='muted' style='font-size:14px;margin:2px 0 0;'>Pakistan Stock Exchange · "
                "explainable, honestly evaluated direction forecasts (next day and 7 days)</p>",
                unsafe_allow_html=True)
    st.markdown("---")

    arts = load_artifacts()
    if not arts:
        st.error("No trained models found. Run `python scripts/run_pipeline.py` first.")
        st.stop()
    meta0 = next(iter(arts.values()))["meta"]

    st.session_state["acc7"] = f"{arts[7]['meta']['walk_forward']['accuracy']*100:.1f}%" if 7 in arts else "-"
    with st.sidebar:
        page = st.radio("Go to", ["🔎 Stock analysis", "🌐 Market overview", "⚖️ Compare and risk",
                                  "💸 Backtest", "🎮 Can you beat it?", "📚 Learn"])
    if page != "🔎 Stock analysis":
        with st.sidebar:
            st.warning("Educational project. Not financial advice.")
        if page == "🌐 Market overview":
            pages.page_overview(get_prices, arts)
        elif page == "⚖️ Compare and risk":
            pages.page_compare(get_prices)
        elif page == "💸 Backtest":
            pages.page_backtest()
        elif page == "🎮 Can you beat it?":
            pages.page_game(get_prices)
        else:
            pages.page_learn()
        return

    with st.sidebar:
        st.markdown("---")
        st.markdown("### Stock")
        labels = {f"{t.replace('.KA', '')} — {n}": t for t, (n, _) in config.STOCKS.items()}
        choice = st.selectbox("Select stock", list(labels))
        custom = st.text_input("Custom ticker (not evaluated)", placeholder="e.g. TRG.KA")
        ticker = custom.strip().upper() if custom.strip() else labels[choice]
        name = ticker.replace(".KA", "")
        chart_days = st.slider("Chart history (trading days)", 30, 400, 180, 30)
        go_btn = st.button("Analyze", width="stretch")
        st.markdown("---")
        st.markdown(f"<p class='muted'><b style='color:#fff'>Model</b> {meta0['model_version']}<br>"
                    f"Trained on {meta0['train_period'][0]} – {meta0['train_period'][1]}<br>"
                    f"Ensemble: LR + RF + GB, fixed weights</p>", unsafe_allow_html=True)
        st.warning("Educational project. Not financial advice.")

    if not go_btn and "ticker" not in st.session_state:
        st.markdown("""<div style='text-align:center;padding:40px 0;'>
            <h2 style='color:#fff;'>Choose a stock and press Analyze</h2>
            <p class='muted' style='font-size:15px;max-width:620px;margin:auto;'>
            You will see the model's probability that the price rises over the next trading day and
            over the next 7 trading days, <b>next to its tested accuracy and a simple baseline</b>,
            with the reasons behind it.</p></div>""", unsafe_allow_html=True)
        st.markdown("#### What this project found")
        for h, a in arts.items():
            wf = a["meta"]["walk_forward"]
            c = st.columns(4)
            c[0].metric(a["meta"]["label"], f"{wf['accuracy']*100:.1f}%", "model accuracy", delta_color="off", delta_arrow="off")
            c[1].metric("Best simple rule", f"{wf['baseline_accuracy']*100:.1f}%", wf["best_baseline"], delta_color="off", delta_arrow="off")
            c[2].metric("Difference", f"{wf['paired_vs_baseline']['diff']*100:+.1f} points",
                        p_text(wf["paired_vs_baseline"]["p_value"]), delta_color="off", delta_arrow="off")
            c[3].metric("Test predictions", f"{wf['test_rows']:,}", "never seen in training", delta_color="off", delta_arrow="off")
        st.caption("Neither model reliably beats a one-line rule. Reporting that plainly, with the evidence, "
                   "is the point of the project.")
        return
    if go_btn:
        st.session_state["ticker"] = ticker
    ticker = st.session_state["ticker"]
    name = ticker.replace(".KA", "")

    with st.spinner(f"Downloading and analysing {name}…"):
        prices, is_live = get_prices(ticker)
    if prices.empty or len(prices) < 80:
        st.error(f"Not enough data for {ticker}. Check the ticker (PSX tickers end in .KA).")
        return
    feats = add_indicators(prices)
    last = feats.iloc[-1]
    if last[config.FEATURES].isna().any():
        st.error("Latest features are incomplete (too little recent data).")
        return
    if ticker not in config.STOCKS:
        st.warning(f"{ticker} is not one of the 12 evaluated stocks. The accuracy figures shown "
                   "do not apply to it.")

    results = {h: predict(a, feats) for h, a in arts.items()}
    try:
        for h, r in results.items():
            monitoring.log_prediction(ticker, h, feats.index[-1], last["Close"], r["p_up"],
                                      arts[h]["meta"]["model_version"])
    except OSError:   # e.g. the CSV is open in Excel: warn, do not crash
        st.warning("This prediction could not be logged (is logs/prediction_log.csv open in Excel?).")
    if not is_live:
        st.warning(f"**Offline mode.** Live prices could not be reached, so saved data up to "
                   f"{feats.index[-1]:%d %b %Y} is shown.")

    price, prev = float(last["Close"]), float(feats["Close"].iloc[-2])
    chg = price / prev - 1
    st.markdown(f"<p class='muted' style='margin:0'>{name} · data up to "
                f"{feats.index[-1]:%d %b %Y} · {'live, ' + format(date.today(), '%d %b %Y') if is_live else 'saved copy'}</p>"
                f"<h2 style='color:#fff;margin:2px 0 12px;'>PKR {price:,.2f} "
                f"<span style='font-size:16px;color:{GREEN if chg >= 0 else RED}'>"
                f"{'▲' if chg >= 0 else '▼'} {abs(chg)*100:.2f}%</span></h2>", unsafe_allow_html=True)

    cols = st.columns(len(results))
    for col, (h, r) in zip(cols, results.items()):
        with col:
            horizon_card(h, r, arts[h]["meta"], price, float(last["vol_20"]))
    if not all(beats_baseline(a["meta"]) for a in arts.values()):
        st.caption("A horizon marked 'NOT shown to beat the baseline' did no better than a simple "
                   "rule in testing. Treat its direction as an experiment, not a signal.")
    c1, c2, _ = st.columns([1, 1, 2])
    c1.download_button("Download report (PDF)", pages.pdf_report(name, feats, results, arts),
                       f"{name}_report.pdf", "application/pdf", width="stretch")
    c2.download_button("Download data (CSV)", feats.tail(chart_days).to_csv().encode(),
                       f"{name}_data.csv", "text/csv", width="stretch")
    st.markdown("---")

    tabs = st.tabs(["🧠 Why", "📊 Price chart", "📉 Indicators", "🔍 Patterns",
                    "🧪 Model evaluation", "🛰️ Monitoring", "🎓 Professional practice", "ℹ️ About"])
    view = feats.tail(chart_days)
    with tabs[0]:
        tab_why(results, arts, last)
    with tabs[1]:
        st.plotly_chart(price_chart(view, name), width="stretch")
    with tabs[2]:
        st.plotly_chart(indicator_chart(view), width="stretch")
        tab_signals(last)
    with tabs[3]:
        tab_patterns(feats, name)
    with tabs[4]:
        tab_evaluation(arts)
    with tabs[5]:
        tab_monitoring(arts, ticker, feats)
    with tabs[6]:
        tab_practice()
    with tabs[7]:
        tab_about(arts)


if __name__ == "__main__":
    main()
