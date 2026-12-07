"""Technical indicators and prediction targets.

No look-ahead rule: every feature on day t uses only prices up to and
including day t (rolling windows and pct_change look backwards only).
`tests/test_features.py` checks this by changing future prices and
confirming that past features do not change.

The target is the only column that looks forward, and it is built in
a separate function so it can never be used as an input by mistake.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of OHLCV data with chart indicators and model features."""
    d = df.copy()
    close, high, low = d["Close"], d["High"], d["Low"]

    # --- chart indicators (price units, used for display) -----------------
    d["SMA_10"] = close.rolling(10).mean()
    d["SMA_20"] = close.rolling(20).mean()
    d["SMA_50"] = close.rolling(50).mean()
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    d["MACD"] = ema12 - ema26
    d["MACD_Signal"] = d["MACD"].ewm(span=9, adjust=False).mean()
    d["MACD_Hist"] = d["MACD"] - d["MACD_Signal"]
    sd20 = close.rolling(20).std()
    d["BB_Upper"] = d["SMA_20"] + 2 * sd20
    d["BB_Lower"] = d["SMA_20"] - 2 * sd20

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    d["RSI_14"] = (100 - 100 / (1 + rs)).fillna(100.0).where(gain.notna())

    low14, high14 = low.rolling(14).min(), high.rolling(14).max()
    d["Stoch_K"] = (close - low14) / (high14 - low14).replace(0, np.nan) * 100
    d["Stoch_D"] = d["Stoch_K"].rolling(3).mean()

    true_range = pd.concat([high - low,
                            (high - close.shift(1)).abs(),
                            (low - close.shift(1)).abs()], axis=1).max(axis=1)
    d["ATR_14"] = true_range.rolling(14).mean()

    # --- model features (scale-free) ---------------------------------------
    for n in (1, 5, 10, 20):
        d[f"ret_{n}"] = close.pct_change(n)
    d["vol_20"] = close.pct_change().rolling(20).std()
    d["rsi_14"] = d["RSI_14"]
    d["macd_norm"] = d["MACD"] / close
    d["macd_hist_norm"] = d["MACD_Hist"] / close
    band = (d["BB_Upper"] - d["BB_Lower"]).replace(0, np.nan)
    d["bb_position"] = (close - d["BB_Lower"]) / band
    d["bb_width_norm"] = band / d["SMA_20"]
    d["stoch_k"] = d["Stoch_K"]
    d["stoch_d"] = d["Stoch_D"]
    d["atr_norm"] = d["ATR_14"] / close
    d["volume_ratio"] = d["Volume"] / d["Volume"].rolling(20).mean()
    d["price_vs_sma20"] = close / d["SMA_20"] - 1
    d["price_vs_sma50"] = close / d["SMA_50"] - 1
    d["sma_cross"] = np.where(d["SMA_10"] > d["SMA_20"], 1.0, -1.0)
    d.loc[d["SMA_20"].isna(), "sma_cross"] = np.nan
    return d


def add_target(df: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Add the label for one horizon.

    target_h = 1 if Close[t + h] > Close[t] else 0, where h counts trading
    days. The last h rows have no known future and get NaN.
    """
    d = df.copy()
    future = d["Close"].shift(-horizon)
    d[f"fwd_ret_{horizon}"] = future / d["Close"] - 1
    d[f"target_{horizon}"] = np.where(future.isna(), np.nan, (future > d["Close"]).astype(float))
    return d
