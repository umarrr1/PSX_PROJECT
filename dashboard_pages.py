"""Extra dashboard pages: market overview, comparison, backtest, practice game,
learning page and the one-page PDF report.

Each page is one function called by app.py. Calculations live in
psx_insight/analytics.py so that they can be tested without the interface.
"""

from __future__ import annotations

import io

import matplotlib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import ui
from psx_insight import analytics, config
from psx_insight.features import add_indicators
from ui import AMBER, BLUE, GREEN, GREY, RED

matplotlib.use("Agg")
from matplotlib.figure import Figure  # noqa: E402  (thread-safe, unlike pyplot)

NAMES = {t: t.replace(".KA", "") for t in config.STOCKS}


def load_all(get_prices, days: int = 600) -> tuple[dict, bool]:
    """Prices of all studied stocks, and whether all of them are live."""
    frames, live = {}, True
    for t in config.STOCKS:
        df, ok = get_prices(t, days)
        if len(df) >= 80:
            frames[t] = df
            live = live and ok
    return frames, live


def freshness(frames: dict, live: bool) -> None:
    last = max(f.index[-1] for f in frames.values())
    if live:
        st.markdown(ui.badge(f"Live data up to {last:%d %b %Y}", "good"), unsafe_allow_html=True)
    else:
        ui.callout(f"<b>Offline mode.</b> Saved prices up to {last:%d %b %Y} are shown.", "warn", "📴")


# ================================================================ overview
def page_overview(get_prices, arts: dict) -> None:
    ui.page_header(
        "🌐",
        "Market overview",
        "All 12 studied stocks on one screen: how they moved, where they stand, and what the model says.",
    )
    with st.spinner("Loading 12 stocks…"):
        frames, live = load_all(get_prices)
    if not frames:
        st.error("No price data is available. Connect to the internet and try again.")
        return
    freshness(frames, live)
    _overview_rest(overview_table(frames, arts))


@st.cache_data(ttl=900, show_spinner=False)
def overview_table(frames: dict, _arts: dict) -> pd.DataFrame:
    """One row per stock. Cached for 15 minutes: the same prices give the same table."""
    rows = []
    for t, df in frames.items():
        f = add_indicators(df)
        last = f.iloc[-1]
        row = {
            "Stock": NAMES[t],
            "Company": config.STOCKS[t][0],
            "Sector": config.STOCKS[t][1],
            "Price (PKR)": last["Close"],
            "1 day %": last["ret_1"] * 100,
            "1 month %": last["ret_20"] * 100,
            "RSI": last["RSI_14"],
            "Last 60 days": f["Close"].tail(60).round(2).tolist(),
            "Trend": "above 50-day avg" if last["Close"] > last["SMA_50"] else "below 50-day avg",
        }
        for h, a in _arts.items():
            ok = not last[config.FEATURES].isna().any()
            row[f"P(up) {h}d %"] = a["model"].predict_proba(f[config.FEATURES].iloc[[-1]])[0, 1] * 100 if ok else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def _overview_rest(t: pd.DataFrame) -> None:
    best, worst = t.loc[t["1 day %"].idxmax()], t.loc[t["1 day %"].idxmin()]
    avg = t["1 day %"].mean()
    tone = lambda v: "good" if v >= 0 else "bad"  # noqa: E731
    ui.kpis(
        [
            ("Rose on the last day", f"{(t['1 day %'] > 0).sum()} of {len(t)}", "stocks up"),
            ("Average change", f"{avg:+.2f}%", "equal weight", tone(avg)),
            ("Largest rise", best["Stock"], f"{best['1 day %']:+.2f}%", tone(best["1 day %"])),
            ("Largest fall", worst["Stock"], f"{worst['1 day %']:+.2f}%", tone(worst["1 day %"])),
        ]
    )

    t = t.assign(**{"1 month": [f"{v:+.1f}%" for v in t["1 month %"]]})
    fig = px.treemap(
        t,
        path=[px.Constant("12 stocks"), "Sector", "Stock"],
        values=[1] * len(t),
        color="1 month %",
        color_continuous_scale=[RED, "#1E293B", GREEN],
        color_continuous_midpoint=0,
        custom_data=["1 month"],
    )
    fig.update_traces(
        hovertemplate="%{label}<br>1 month: %{customdata[0]}<extra></extra>",
        texttemplate="<b>%{label}</b><br>%{customdata[0]}",
        root_color=ui.SURFACE,
        marker=dict(line=dict(color=ui.BG, width=2)),
    )
    fig.update_layout(coloraxis_colorbar=dict(title="1 month %", thickness=12))
    st.plotly_chart(ui.style(fig, 400, "Change over the last 20 trading days, by sector"), width="stretch")

    ui.section("All stocks", "price, recent moves and the model's probability of a rise")
    num = st.column_config.NumberColumn
    st.dataframe(
        t.drop(columns="1 month"),
        hide_index=True,
        width="stretch",
        height=470,
        column_config={
            "Price (PKR)": num(format="%.2f"),
            "1 day %": num(format="%+.2f%%"),
            "1 month %": num(format="%+.1f%%"),
            "RSI": num(format="%.0f"),
            "P(up) 1d %": num("P(up) next day", format="%.1f%%"),
            "P(up) 7d %": num("P(up) 7 days", format="%.1f%%"),
            "Last 60 days": st.column_config.LineChartColumn("Last 60 days", width="medium"),
        },
    )
    st.caption(
        "P(up) is the model's probability of a rise. The stocks are not ranked by it on purpose: "
        "in testing the model did not reliably beat a simple rule, so a ranking would be "
        "a recommendation the evidence does not support."
    )
    st.download_button(
        "⬇️ Download this table (CSV)",
        t.drop(columns=["Last 60 days", "1 month"]).to_csv(index=False).encode(),
        "psx_overview.csv",
        "text/csv",
    )


# ================================================================ compare
def page_compare(get_prices) -> None:
    ui.page_header(
        "⚖️",
        "Compare stocks and risk",
        "Pick two to six stocks to compare growth, risk and how closely they move together.",
    )
    picks = st.multiselect("Stocks", list(NAMES.values()), default=["OGDC", "HBL", "LUCK", "SYS"], max_selections=6)
    days = st.select_slider("Period (calendar days)", [180, 365, 600], value=365)
    if len(picks) < 2:
        st.info("Choose at least two stocks.")
        return
    frames, live = {}, True
    for n in picks:
        df, ok = get_prices(f"{n}.KA", 600)
        if len(df) >= 80:
            frames[n] = df[df.index >= df.index[-1] - pd.Timedelta(days=days)]
            live = live and ok
    if len(frames) < 2:
        st.error("Not enough price data for these stocks.")
        return
    freshness(frames, live)
    closes = analytics.close_table(frames)
    fig = go.Figure()
    for n in closes:
        fig.add_trace(go.Scatter(x=closes.index, y=analytics.rebased(closes)[n], name=n))
    fig.update_layout(yaxis_title="PKR", hovermode="x unified")
    st.plotly_chart(ui.style(fig, 430, "Growth of PKR 100"), width="stretch")

    rets = closes.pct_change().dropna()
    risk = pd.DataFrame({n: analytics.performance(rets[n]) for n in closes}).T
    show = pd.DataFrame(
        {
            "Stock": risk.index,
            "Total return %": risk["total"] * 100,
            "Yearly volatility %": risk["volatility"] * 100,
            "Largest fall %": risk["max_drawdown"] * 100,
            "Worst day %": risk["worst_day"] * 100,
            "1-day VaR 95% (%)": risk["var95"] * 100,
            "Days up %": risk["up_days"] * 100,
        }
    )
    ui.section("Risk table", "measured over the chosen period")
    st.dataframe(show.style.format({c: "{:.1f}" for c in show.columns[1:]}), hide_index=True, width="stretch")
    st.caption(
        "**Volatility:** how much the price swings. **Largest fall:** the worst drop from a high. "
        "**VaR 95%:** on 95% of these days the loss was smaller than this."
    )

    c1, c2 = st.columns(2)
    with c1:
        hm = px.imshow(rets.corr(), text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale=[RED, ui.SURFACE2, BLUE])
        st.plotly_chart(ui.style(hm, 400, "Do they move together? (correlation)"), width="stretch")
    with c2:
        dd = go.Figure()
        for n in closes:
            dd.add_trace(go.Scatter(x=closes.index, y=analytics.drawdown(closes[n]) * 100, name=n))
        st.plotly_chart(ui.style(dd, 400, "Fall from the highest point so far (%)"), width="stretch")
    st.caption(
        "1 means two stocks always move together, 0 means they are unrelated. These figures describe the past only."
    )


# ================================================================ backtest
def page_backtest() -> None:
    ui.page_header(
        "💸",
        "Would it have made money?",
        "Accuracy is not profit. This replays the model's next-day predictions on days it had never seen.",
    )
    if not analytics.BACKTEST_PATH.exists():
        st.error("Run `python scripts/run_backtest.py` first.")
        return
    daily = pd.read_csv(analytics.BACKTEST_PATH, index_col="Date", parse_dates=True)
    ui.callout(
        "Rule: hold a stock when the model says UP, hold cash when it says DOWN, with money spread "
        "equally over the stocks. Move the sliders to see what trading costs and the period do.",
        "info",
        "📐",
    )
    years = (int(daily.index[0].year), int(daily.index[-1].year))
    s1, s2 = st.columns(2, gap="large")
    cost_pct = s1.slider(
        "Cost of each trade (%)",
        0.0,
        0.5,
        0.15,
        0.01,
        help="Commission, taxes and price slippage, each time you buy or sell. Set your own estimate.",
    )
    y0, y1 = s2.slider("Years", years[0], years[1], years)
    d = daily[(daily.index.year >= y0) & (daily.index.year <= y1)]
    names = {
        "model": ("Follow the model", BLUE),
        "persistence": ("Repeat the last move", AMBER),
        "buy_hold": ("Buy and hold", GREY),
    }
    fig, cards = go.Figure(), []
    nets = {n: analytics.net_returns(d, n, cost_pct / 100) for n in names}
    for n, (label, color) in names.items():
        p = analytics.performance(nets[n])
        cards.append((label, f"{p['annual'] * 100:+.1f}% / yr", f"largest fall {p['max_drawdown'] * 100:.0f}%"))
        fig.add_trace(
            go.Scatter(x=d.index, y=100 * (1 + nets[n]).cumprod(), name=label, line=dict(color=color, width=2.2))
        )
    ui.kpis(cards)
    fig.update_layout(yaxis=dict(type="log", dtick=1, tickformat=","), hovermode="x unified")
    st.plotly_chart(ui.style(fig, 470, "Growth of PKR 100 (log scale)"), width="stretch")

    be = analytics.break_even_cost(d, "model") * 100
    trades = d["model_turnover"].mean() * analytics.DAYS_PER_YEAR
    gap = analytics.performance(nets["model"])["annual"] - analytics.performance(nets["buy_hold"])["annual"]
    ui.callout(
        f"At {cost_pct:.2f}% per trade, following the model gave <b>{gap * 100:+.1f} points a year</b> "
        f"against buy and hold. It trades each stock about <b>{trades:.0f} times a year</b>. Its average "
        "daily return "
        + (
            f"falls below buy and hold once a trade costs more than about <b>{be:.3f}%</b>."
            if be > 0
            else "is below buy and hold <b>even when trading is free</b>."
        ),
        "good" if gap >= 0 else "warn",
        "💡",
    )
    with st.expander("What this test leaves out"):
        st.markdown(
            "- It assumes you can trade at the same closing price the prediction used, which is "
            "**too generous** to the model.\n- Cash earns nothing and dividends are in the adjusted "
            "prices.\n- Buy and hold is rebalanced daily without cost, which is slightly generous "
            "to buy and hold.\n- All 12 companies survived until today (survivorship bias), which "
            "flatters **every** line.\n- It is a study of the past, not advice."
        )


# ================================================================ game
def _new_round(get_prices) -> dict:
    """Pick a random stock and day, keeping the answer for later."""
    rng = np.random.default_rng()
    for _ in range(20):
        t = str(rng.choice(list(config.STOCKS)))
        df = get_prices(t, 600)[0]
        if len(df) > 100:
            i = int(rng.integers(60, len(df) - 8))
            past = df.iloc[i - 60 : i + 1]["Close"]
            up = bool(df["Close"].iloc[i + 7] > df["Close"].iloc[i])
            return {
                "prices": (past / past.iloc[0] * 100).tolist(),
                "up": up,
                "stock": NAMES[t],
                "date": f"{df.index[i]:%d %b %Y}",
                "change": float(df["Close"].iloc[i + 7] / df["Close"].iloc[i] - 1),
            }
    return {}


def page_game(get_prices) -> None:
    ui.page_header(
        "🎮",
        "Can you beat the market?",
        "You see 60 real trading days of a hidden stock. "
        "<b>Will it be higher 7 trading days later?</b> Try 10 rounds: it shows how hard the "
        "problem is.",
    )
    s = st.session_state
    s.setdefault("game", {"right": 0, "played": 0, "answered": None, "round": None})
    g = s["game"]
    if g["round"] is None:
        g["round"] = _new_round(get_prices)
    r = g["round"]
    if not r:
        st.error("Price data is needed to play.")
        return

    def answer(up: bool) -> None:
        g["played"] += 1
        g["right"] += int(up == r["up"])
        g["answered"] = up

    def next_round() -> None:
        g["round"], g["answered"] = None, None

    share = f"{g['right'] / g['played'] * 100:.0f}% right" if g["played"] else "no rounds yet"
    ui.kpis(
        [
            ("Your score", f"{g['right']} / {g['played']}", share),
            ("A coin flip", "50%", "pure chance"),
            ("My 7-day model", st.session_state.get("acc7", "-"), "in testing"),
        ]
    )
    fig = go.Figure(
        go.Scatter(
            y=r["prices"],
            x=list(range(-60, 1)),
            line=dict(color=BLUE, width=2.5),
            fill="tozeroy",
            fillcolor="rgba(59,130,246,0.08)",
        )
    )
    fig.add_vline(x=0, line_dash="dot", line_color=AMBER, annotation_text="today", annotation_position="top left")
    fig.update_layout(
        xaxis_title="Trading days before today",
        yaxis=dict(range=[min(r["prices"]) * 0.97, max(r["prices"]) * 1.03]),
    )
    st.plotly_chart(ui.style(fig, 360, "Hidden stock (start = 100)"), width="stretch")
    if g["answered"] is None:
        a, b = st.columns(2)
        a.button("📈 Higher", width="stretch", type="primary", on_click=answer, args=(True,))
        b.button("📉 Not higher", width="stretch", on_click=answer, args=(False,))
    else:
        good = g["answered"] == r["up"]
        (st.success if good else st.error)(
            f"{'Correct' if good else 'Wrong'}. It was **{r['stock']}** on {r['date']}: "
            f"{r['change'] * 100:+.1f}% after 7 trading days."
        )
        st.button("Next round", on_click=next_round, width="stretch")
    if g["played"] >= 10:
        st.caption(
            "Even 8 out of 10 can be luck: a coin gets 8 or more about 5% of the time. "
            "That is why the project uses over 39,000 predictions."
        )


# ================================================================ learn
QUIZ = [
    (
        "A model is 90% accurate on data it was trained on. What do you know about tomorrow?",
        ["It will be 90% accurate", "Very little: it must be tested on unseen data", "It will be above 50%"],
        1,
        "A model can memorise its training data. Only unseen data shows what it has learned.",
    ),
    (
        "Why is a random train/test split wrong for share prices?",
        ["It is too slow", "It puts future days into training", "It removes outliers"],
        1,
        "Training on days after the test day lets the model see the future. That is data leakage.",
    ),
    (
        "60% of days are UP. A model that always says UP is 60% accurate. Is it useful?",
        ["Yes", "No, it learned nothing"],
        1,
        "This is why every accuracy needs a baseline beside it.",
    ),
    (
        "A result has p = 0.36. What can you claim?",
        ["The model is better", "The model is worse", "No clear difference was found"],
        2,
        "Luck alone would often give a gap this large.",
    ),
    (
        "The Mars Climate Orbiter was lost because of...",
        ["A hacker", "Mismatched units", "A weak battery"],
        1,
        "Lecture 1: one team used pounds, the other newtons.",
    ),
    (
        "Your manager asks you to leave a poor result out of a report. The professional response is to...",
        ["Leave it out", "Report it and explain why it matters", "Change the data"],
        1,
        "Leaving it out could mislead whoever relies on the report. Who could be harmed if they don't know?",
    ),
]
GLOSSARY = {
    "Accuracy": "The share of predictions that were right.",
    "Baseline": "A simple rule a model must beat to be worth using.",
    "Backtest": "Replaying a rule on past data to see what would have happened.",
    "Bias (survivorship)": "Studying only companies that still exist, which makes the past look better.",
    "Confidence interval": "A range that shows how uncertain a measured number is.",
    "Data leakage": "When a model learns from information it would not really have.",
    "Drift": "When new data no longer looks like the training data.",
    "Ensemble": "Several models combined into one prediction.",
    "Purge gap": "Training days removed because their answers overlap the test period.",
    "RSI": "A 0 to 100 score of how strongly a price has risen or fallen recently.",
    "Volatility": "How much a price swings up and down.",
    "Walk-forward": "Train on the past, test on the next period, move forward and repeat.",
}


def page_learn() -> None:
    ui.page_header(
        "📚",
        "Learn",
        "Six questions on doing data science properly, and a glossary of the terms used in this app.",
    )
    t1, t2 = st.tabs(["Quiz", "Glossary"])
    with t1:
        with st.form("quiz"):
            picks = [st.radio(f"**{i}. {q}**", opts, index=None) for i, (q, opts, _, _) in enumerate(QUIZ, 1)]
            sent = st.form_submit_button("Check my answers")
        if sent:
            right = sum(p == opts[k] for p, (_, opts, k, _) in zip(picks, QUIZ))
            st.metric("Score", f"{right} / {len(QUIZ)}")
            for i, (p, (_, opts, k, why)) in enumerate(zip(picks, QUIZ), 1):
                st.markdown(f"{'✅' if p == opts[k] else '❌'} **{i}. {opts[k]}.** {why}")
    with t2:
        find = st.text_input("Search the glossary")
        for term, text in GLOSSARY.items():
            if find.lower() in (term + text).lower():
                st.markdown(f"**{term}.** {text}")


# ================================================================ PDF
def pdf_report(name: str, feats: pd.DataFrame, results: dict, arts: dict) -> bytes:
    """One-page PDF summary of the stock on screen."""
    last = feats.iloc[-1]
    fig = Figure(figsize=(8.27, 11.69))
    fig.text(0.08, 0.95, f"PSX Insight: {name}", fontsize=20, weight="bold", color="#0B3D2E")
    fig.text(
        0.08,
        0.93,
        f"Data up to {feats.index[-1]:%d %b %Y}. Close PKR {last['Close']:,.2f}. "
        "Educational use only; not financial advice.",
        fontsize=9,
        color="#555555",
    )
    ax = fig.add_axes([0.1, 0.63, 0.82, 0.26])
    view = feats.tail(180)
    ax.plot(view.index, view["Close"], color="#1F4E9C", lw=1.4, label="Close")
    ax.plot(view.index, view["SMA_50"], color="#D4A017", lw=1, label="50-day average")
    ax.legend(frameon=False, fontsize=8)
    ax.set_ylabel("PKR")
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    y = 0.57
    for h, r in results.items():
        wf = arts[h]["meta"]["walk_forward"]
        pv = wf["paired_vs_baseline"]
        fig.text(0.08, y, config.HORIZONS[h], fontsize=13, weight="bold", color="#0B6E4F")
        reasons = "; ".join(
            f"{config.FEATURE_LABELS[f]} ({'up' if r['contrib'][f] > 0 else 'down'})"
            for f in r["contrib"].head(3).index
        )
        fig.text(
            0.08,
            y - 0.085,
            f"Model leans {r['direction']}, probability of a rise {r['p_up']:.1%}\n"
            f"Main reasons: {reasons}\n"
            f"Tested accuracy {wf['accuracy']:.1%}; best simple rule {wf['baseline_accuracy']:.1%}; "
            f"difference p = {pv['p_value']:.3f}",
            fontsize=10,
            linespacing=1.7,
        )
        y -= 0.13
    fig.text(0.08, y, "Read this first", fontsize=13, weight="bold", color="#C0392B")
    fig.text(
        0.08,
        y - 0.055,
        "In testing, the model was not shown to beat a simple rule. Treat its direction\n"
        "as an experiment, not a signal to buy or sell.",
        fontsize=10,
        linespacing=1.7,
    )
    fig.text(
        0.08,
        0.04,
        f"Model {next(iter(arts.values()))['meta']['model_version']}. Umar Qasim, Roll No. 100, IMS Peshawar.",
        fontsize=8,
        color="#777777",
    )
    buf = io.BytesIO()
    fig.savefig(buf, format="pdf")
    return buf.getvalue()


# ================================================================ track record
def _pct(v: float) -> str:
    return f"{v * 100:.1f}%"


def _dot_chart(df: pd.DataFrame, label_col: str, title: str, height: int) -> go.Figure:
    """Model and simple rule as dots per group. Dots, not bars: the axis does not
    start at zero, and bars would exaggerate small differences."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["rule"] * 100,
            y=df[label_col].astype(str),
            mode="markers",
            name="Simple rule",
            marker=dict(color=GREY, size=11, symbol="diamond"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["model"] * 100,
            y=df[label_col].astype(str),
            mode="markers",
            name="Model",
            marker=dict(color=BLUE, size=12, line=dict(color=ui.BG, width=1.5)),
            customdata=df["n"],
            hovertemplate="%{y}: %{x:.1f}% of %{customdata:,} predictions<extra>Model</extra>",
        )
    )
    fig.add_vline(x=50, line_dash="dot", line_color="#94A3B8")
    fig.update_xaxes(title="Right (%)")
    fig.update_yaxes(type="category")  # every year/stock gets its own label
    return ui.style(fig, height, title)


def page_track(audit: dict, horizons: dict) -> None:
    ui.page_header(
        "🎯",
        "Track record of every prediction",
        "Each prediction below was made by a model that had never seen that day. Here is how often "
        "it was right, where, when, and what could make it better.",
    )
    if not audit:
        st.info("Run `python scripts/prediction_audit.py` to create the track record.")
        return
    h = st.radio("Prediction for", list(horizons), format_func=lambda k: horizons[k], horizontal=True, key="track_h")
    s = audit["json"][f"h{h}"]["summary"]
    ui.kpis(
        [
            ("Predictions tested", f"{s['n']:,}", "2013 to 2026, 12 stocks"),
            (
                "Model was right",
                _pct(s["accuracy"]),
                f"simple rule {_pct(s['rule_accuracy'])}",
                "good" if s["accuracy"] > s["rule_accuracy"] else "warn",
            ),
            ("When it said UP", _pct(s["up_right"]), f"right, of {s['up_calls']:,} calls"),
            ("When it said DOWN", _pct(s["down_right"]), f"right, of {s['down_calls']:,} calls"),
        ]
    )
    ui.callout(
        f"Prices rose on <b>{_pct(s['actual_up_rate'])}</b> of these days, so a "
        f"{'DOWN' if s['actual_up_rate'] < 0.5 else 'UP'} call is right a little more often by default. "
        "That is why every number here is compared with a simple rule.",
        "info",
        "📏",
    )

    roll = audit.get(f"rolling_h{h}")
    if roll is not None:
        roll["Date"] = pd.to_datetime(roll["Date"])
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(x=roll["Date"], y=roll["ok_rule"] * 100, name="Simple rule", line=dict(color=GREY, width=1.5))
        )
        fig.add_trace(
            go.Scatter(x=roll["Date"], y=roll["ok_model"] * 100, name="Model", line=dict(color=BLUE, width=2))
        )
        fig.add_hline(
            y=50,
            line_dash="dot",
            line_color="#94A3B8",
            annotation_text="coin flip",
            annotation_position="bottom left",
        )
        fig.update_layout(yaxis_title="Right over the last 60 days (%)", hovermode="x unified")
        st.plotly_chart(ui.style(fig, 360, "Accuracy over time"), width="stretch")
        st.caption("Good and bad spells come and go. No period stays clearly above the simple rule for long.")

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        t = audit[f"by_stock_h{h}"].assign(Stock=lambda d: d["ticker"].str.replace(".KA", "", regex=False))
        st.plotly_chart(_dot_chart(t.sort_values("model"), "Stock", "By stock", 430), width="stretch")
    with c2:
        y = audit[f"by_year_h{h}"].sort_values("year", ascending=False)
        st.plotly_chart(_dot_chart(y, "year", "By year", 430), width="stretch")

    ui.section(
        "Is it right more often when it is more confident?",
        "predictions split into five equal groups by confidence",
    )
    cf = audit[f"confidence_h{h}"]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=cf["label"],
            y=cf["rule"] * 100,
            mode="markers+lines",
            name="Simple rule",
            line=dict(color=GREY, dash="dot"),
            marker=dict(size=9, symbol="diamond"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=cf["label"],
            y=cf["model"] * 100,
            mode="markers+lines+text",
            name="Model",
            line=dict(color=BLUE, width=2.5),
            marker=dict(size=12),
            text=[_pct(v) for v in cf["model"]],
            textposition="top center",
        )
    )
    fig.add_hline(y=50, line_dash="dot", line_color="#94A3B8")
    fig.update_layout(
        xaxis_title="Model's probability for the direction it chose",
        yaxis_title="Right (%)",
        yaxis=dict(range=[47, 57]),
    )
    st.plotly_chart(ui.style(fig, 360), width="stretch")
    fair = audit["json"][f"h{h}"]["fair_selective"][0]
    vr = fair.get("vs_rule", {})
    ui.callout(
        f"<b>Fair test.</b> Choose a confidence cut-off on 2013–2019 only, then use it unchanged on 2020–2026: "
        f"the model answers on {_pct(fair['kept_share'])} of days and is right <b>{_pct(fair['kept_accuracy'])}</b>, "
        f"against {_pct(fair['all_days_accuracy'])} on every day and {_pct(fair['rule_same_days'])} for the simple "
        f"rule on the same days (p = {vr.get('p_value', float('nan')):.3f}; "
        f"{vr.get('p_adj_bh', float('nan')):.3f} after correcting for four such tests).",
        "good" if vr.get("p_adj_bh", 1) < config.ALPHA else "warn",
        "🔎",
    )

    ui.section("How could it be more accurate?", "every idea was tested on days the model had not seen")
    st.dataframe(
        improvement_table(audit),
        hide_index=True,
        width="stretch",
        column_config={"Result": st.column_config.TextColumn(width="large")},
    )
    st.caption(
        "Next steps that could help: outside data (KSE-100 index, oil price, USD/PKR), news sentiment, "
        "and a quarter of live predictions checked against real prices."
    )


def improvement_table(audit: dict) -> pd.DataFrame:
    """Ideas tried to improve accuracy, with their tested results (next-day horizon)."""
    rows = []
    fair = audit["json"]["h1"]["fair_selective"][0]
    vr = fair.get("vs_rule", {})
    rows.append(
        (
            "Answer only when confident",
            f"{_pct(fair['kept_accuracy'])} on {_pct(fair['kept_share'])} of "
            f"days; rule {_pct(fair['rule_same_days'])} on the same days",
            f"p = {vr.get('p_adj_bh', float('nan')):.2f} after correction",
            "Promising, not proven",
        )
    )
    tune = config.REPORT_DIR / "tuning" / "final_test.csv"
    if tune.exists():
        t = pd.read_csv(tune)
        t1 = t[t["horizon"] == 1].set_index("model")
        b, cur, lstm = t1.loc["tuned_best"], t1.loc["current"], t1.loc["lstm"]
        rows.append(
            (
                "Tuned models + market-wide features",
                f"{_pct(b['accuracy'])} vs {_pct(cur['accuracy'])} for the current model (2020–2026)",
                f"p = {b['vs_current_p']:.2f}",
                "Small, not proven",
            )
        )
        rows.append(
            (
                "LSTM neural network",
                f"{_pct(lstm['accuracy'])} vs {_pct(cur['accuracy'])}",
                f"p = {lstm['vs_current_p']:.2f}",
                "No gain",
            )
        )
    s7 = audit["json"]["h7"]["summary"]
    rows.append(
        (
            "Predict further ahead (7 days)",
            f"{_pct(s7['accuracy'])} vs {_pct(s7['rule_accuracy'])} for the simple rule",
            "",
            "Worse",
        )
    )
    leak = config.REPORT_DIR / "leakage_h1.csv"
    if leak.exists():
        lk = pd.read_csv(leak)["accuracy"]
        rows.append(
            (
                "Shuffle days before splitting (a mistake)",
                f"{_pct(lk.iloc[0])} vs {_pct(lk.iloc[2])} tested correctly",
                "",
                "Fake gain: avoided",
            )
        )
    return pd.DataFrame(rows, columns=["Idea", "Result", "Evidence", "Verdict"])
