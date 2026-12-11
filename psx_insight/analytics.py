"""Risk, comparison and backtest calculations used by the dashboard.

Nothing here predicts anything. These functions describe past prices and
answer one question the accuracy figure cannot: would following the model
have been worth it AFTER trading costs?
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

DAYS_PER_YEAR = 250                    # approximate PSX trading days
BACKTEST_PATH = config.REPORT_DIR / "backtest_h1.csv"
STRATEGIES = {"model": "pred_model", "persistence": "pred_persistence"}


# ---------------------------------------------------------------- risk
def drawdown(growth: pd.Series) -> pd.Series:
    """Fall from the highest point so far (0 = at a new high, -0.3 = 30% below).
    The starting value 1 counts as the first high for a growth curve."""
    return growth / growth.cummax() - 1


def performance(returns: pd.Series) -> dict:
    """Summary of a daily return series (simple returns)."""
    r = returns.dropna()
    growth = (1 + r).cumprod()
    start = pd.Series([1.0], index=[r.index[0] - pd.Timedelta(days=1)])
    years = len(r) / DAYS_PER_YEAR
    return {"total": float(growth.iloc[-1] - 1),
            "annual": float(growth.iloc[-1] ** (1 / years) - 1),
            "volatility": float(r.std() * np.sqrt(DAYS_PER_YEAR)),
            "max_drawdown": float(drawdown(pd.concat([start, growth])).min()),
            "worst_day": float(r.min()),
            # Historical value at risk: on 95% of past days the loss was smaller.
            "var95": float(-np.quantile(r, 0.05)),
            "up_days": float((r > 0).mean())}


def close_table(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Closing prices, one column per stock, on the days all stocks traded."""
    return pd.DataFrame({t: f["Close"] for t, f in frames.items()}).dropna()


def rebased(closes: pd.DataFrame) -> pd.DataFrame:
    """Every stock starts at 100, so different price levels can be compared."""
    return closes / closes.iloc[0] * 100


# ---------------------------------------------------------------- backtest
def backtest_daily(preds: pd.DataFrame) -> pd.DataFrame:
    """Daily gross return and turnover of each strategy (next-day horizon).

    Rule: hold a stock for the next day if the strategy predicted UP, else
    hold cash (earning nothing). Capital is spread equally over the stocks
    available that day. "Buy and hold" is always invested.

    `turnover` is the average fraction bought or sold, so for any cost c:
        net return = gross return - c * turnover
    Only averages over stocks are kept, so the file contains no raw prices.
    """
    p = preds.sort_values(["ticker", "Date"])
    out = {}
    for name, col in {**STRATEGIES, "buy_hold": None}.items():
        pos = pd.Series(1.0, index=p.index) if col is None else p[col].astype(float)
        # change of position since the previous day; everyone starts in cash
        trade = pos.groupby(p["ticker"]).diff().fillna(pos).abs()
        out[f"{name}_gross"] = (pos * p["fwd_ret"]).groupby(p["Date"]).mean()
        out[f"{name}_turnover"] = trade.groupby(p["Date"]).mean()
        out[f"{name}_invested"] = pos.groupby(p["Date"]).mean()
    return pd.DataFrame(out)


def net_returns(daily: pd.DataFrame, name: str, cost: float) -> pd.Series:
    """Daily return of one strategy after paying `cost` per trade (0.001 = 0.1%)."""
    return daily[f"{name}_gross"] - cost * daily[f"{name}_turnover"]


def break_even_cost(daily: pd.DataFrame, name: str, versus: str = "buy_hold") -> float:
    """Cost per trade at which the strategy's average daily return equals the
    benchmark's. Negative: it loses even when trading is free."""
    extra = daily[f"{name}_turnover"].mean() - daily[f"{versus}_turnover"].mean()
    return float((daily[f"{name}_gross"].mean() - daily[f"{versus}_gross"].mean()) / extra)
