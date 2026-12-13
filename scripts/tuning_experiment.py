"""Can a tuned or stronger model predict PSX direction better?

    python scripts/tuning_experiment.py            # full run (~1 hour)
    python scripts/tuning_experiment.py --quick    # small smoke test
    python scripts/tuning_experiment.py --backtest # money test of the result

Same settings as the main project: the 12 stocks, next-day and 7-day
direction, walk-forward testing with a purge gap, never shuffling, fixed 0.5
threshold, paired block bootstrap for significance.

To keep the final test fair, the data is split in two by time:

* Development period (2010-2019): all tuning happens here. Each candidate
  is scored by an inner walk-forward over the validation years 2016-2019
  (train on everything before the year, minus the purge gap).
* Final test period (2020 onward): touched once, after every choice has
  been made. Walk-forward in quarterly blocks, the same as the main pipeline.

Candidates
* Logistic Regression, Random Forest and Histogram Gradient Boosting
  (the same algorithm family as XGBoost/LightGBM), each with a grid of
  settings.
* An LSTM neural network that sees the last 20 days of features.
* Two feature sets: the 17 project features, and those plus 7 market-wide
  features built from the 12 stocks themselves (market return, breadth,
  market volatility, the stock's return relative to the market, weekday).
  Outside data (KSE-100, oil, USD/PKR) was planned but Yahoo Finance
  refused every download on 11-12 Dec 2026, so it could not be used.

Results go to reports/tuning/.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import config, evaluation  # noqa: E402
from psx_insight.models import Ensemble  # noqa: E402

warnings.filterwarnings("ignore")
OUT = config.REPORT_DIR / "tuning"
DEV_END = pd.Timestamp("2019-12-31")
VAL_YEARS = [2016, 2017, 2018, 2019]
SEQ_LEN = 20
SEED = config.RANDOM_SEED

MARKET_FEATURES = ["mkt_ret_1", "mkt_ret_5", "mkt_ret_20", "mkt_vol_20", "breadth_1", "rel_ret_5", "weekday"]
FEATURE_SETS = {"base": list(config.FEATURES), "base+market": list(config.FEATURES) + MARKET_FEATURES}


# ---------------------------------------------------------------- data
def load_frames() -> dict:
    frames = {}
    for t in config.STOCKS:
        f = config.CLEAN_DIR / f"{t}.csv"
        if f.exists():
            frames[t] = pd.read_csv(f, index_col=0, parse_dates=True)
    return frames


def add_market_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Market-wide features from the 12 stocks. Each uses only data up to
    and including day t, the same no-look-ahead rule as the other features."""
    p = panel.copy()
    by_date = p.groupby("Date")
    p["mkt_ret_1"] = by_date["ret_1"].transform("mean")
    p["mkt_ret_5"] = by_date["ret_5"].transform("mean")
    p["mkt_ret_20"] = by_date["ret_20"].transform("mean")
    p["breadth_1"] = by_date["ret_1"].transform(lambda s: (s > 0).mean())
    mkt = p.groupby("Date")["mkt_ret_1"].first().sort_index()
    p["mkt_vol_20"] = p["Date"].map(mkt.rolling(20).std())
    p["rel_ret_5"] = p["ret_5"] - p["mkt_ret_5"]
    p["weekday"] = p["Date"].dt.dayofweek.astype(float)
    return p.dropna(subset=MARKET_FEATURES).reset_index(drop=True)


# ---------------------------------------------------------------- candidates
def tree_and_linear_grid(quick: bool) -> list[dict]:
    grid = []
    for C in [0.1] if quick else [0.01, 0.1, 1.0]:
        grid.append({"family": "LR", "params": {"C": C}})
    rf = [(6, 50)] if quick else [(4, 100), (6, 50), (8, 200), (10, 100)]
    for depth, leaf in rf:
        grid.append({"family": "RF", "params": {"max_depth": depth, "min_samples_leaf": leaf}})
    hgb = [(0.05, 3, 200)] if quick else list(product([0.02, 0.05], [2, 3, 5], [100, 300]))
    for lr, depth, it in hgb:
        grid.append({"family": "HGB", "params": {"learning_rate": lr, "max_depth": depth, "max_iter": it}})
    out = []
    for g in grid:
        for fs in FEATURE_SETS:
            out.append({**g, "features": fs})
    return out


def lstm_grid(quick: bool) -> list[dict]:
    units = [16] if quick else [16, 32]
    return [
        {"family": "LSTM", "params": {"units": u, "epochs": 2 if quick else 6}, "features": fs}
        for u in units
        for fs in FEATURE_SETS
    ]


def make_model(family: str, params: dict):
    if family == "LR":
        return make_pipeline(
            StandardScaler(), LogisticRegression(C=params["C"], class_weight="balanced", max_iter=2000)
        )
    if family == "RF":
        return RandomForestClassifier(
            n_estimators=300, class_weight="balanced_subsample", n_jobs=-1, random_state=SEED, **params
        )
    if family == "HGB":
        return HistGradientBoostingClassifier(
            l2_regularization=1.0, class_weight="balanced", random_state=SEED, **params
        )
    raise ValueError(family)


# ---------------------------------------------------------------- LSTM
def sequences(panel: pd.DataFrame, feats: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """For each row, the last SEQ_LEN rows of the same stock (oldest first).
    Returns (X of shape [n, SEQ_LEN, f], mask of rows with a full history)."""
    X = np.zeros((len(panel), SEQ_LEN, len(feats)), dtype=np.float32)
    ok = np.zeros(len(panel), dtype=bool)
    for _, idx in panel.groupby("ticker").indices.items():
        idx = np.sort(idx)  # panel is sorted by date
        vals = panel[feats].to_numpy(np.float32)[idx]
        for j in range(SEQ_LEN - 1, len(idx)):
            X[idx[j]] = vals[j - SEQ_LEN + 1 : j + 1]
            ok[idx[j]] = True
    return X, ok


def fit_predict_lstm(Xtr, ytr, Xte, params: dict) -> np.ndarray:
    import tensorflow as tf

    tf.keras.utils.set_random_seed(SEED)
    mu = Xtr.reshape(-1, Xtr.shape[2]).mean(0)
    sd = Xtr.reshape(-1, Xtr.shape[2]).std(0) + 1e-8
    Xtr_s, Xte_s = (Xtr - mu) / sd, (Xte - mu) / sd
    Xtr_s, Xte_s = np.clip(Xtr_s, -5, 5), np.clip(Xte_s, -5, 5)
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=Xtr.shape[1:]),
            tf.keras.layers.LSTM(params["units"]),
            tf.keras.layers.Dropout(0.3),
            tf.keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="binary_crossentropy")
    w1 = 0.5 / max(ytr.mean(), 1e-6)
    w0 = 0.5 / max(1 - ytr.mean(), 1e-6)
    model.fit(Xtr_s, ytr, epochs=params["epochs"], batch_size=512, verbose=0, class_weight={0: w0, 1: w1})
    return model.predict(Xte_s, batch_size=4096, verbose=0).ravel()


# ---------------------------------------------------------------- folds
def dev_folds(dates: pd.Series, horizon: int):
    """Inner validation: one fold per validation year, training on all
    earlier development data minus a purge gap of `horizon` trading days."""
    udates = np.array(sorted(pd.unique(dates)))
    for year in VAL_YEARS:
        test = udates[(pd.DatetimeIndex(udates).year == year)]
        first = np.searchsorted(udates, test[0])
        yield year, udates[: max(first - horizon, 0)], test


def final_folds(dates: pd.Series, horizon: int, block: int = config.TEST_BLOCK_DAYS):
    """Final test: quarterly walk-forward from 2020 onward (same block size
    and purge rule as the main pipeline)."""
    udates = np.array(sorted(pd.unique(dates)))
    start = int(np.searchsorted(udates, np.datetime64(DEV_END + pd.Timedelta(days=1))))
    while start < len(udates):
        yield udates[: max(start - horizon, 0)], udates[start : start + block]
        start += block


# ---------------------------------------------------------------- experiment
def predict_candidate(cand, panel, train_d, test_d, seqs):
    feats = FEATURE_SETS[cand["features"]]
    tr_m = panel["Date"].isin(train_d).to_numpy()
    te_m = panel["Date"].isin(test_d).to_numpy()
    if cand["family"] == "LSTM":
        X, ok = seqs[cand["features"]]
        tr_m, te_m = tr_m & ok, te_m & ok
        p = fit_predict_lstm(X[tr_m], panel["y"].to_numpy()[tr_m], X[te_m], cand["params"])
    else:
        m = make_model(cand["family"], cand["params"])
        m.fit(panel.loc[tr_m, feats], panel.loc[tr_m, "y"])
        p = m.predict_proba(panel.loc[te_m, feats])[:, 1]
    return te_m, p


def label(c: dict) -> str:
    ps = ", ".join(f"{k}={v}" for k, v in c["params"].items() if k != "epochs")
    return f"{c['family']} ({ps}) [{c['features']}]"


def tune(panel, horizon, cands, seqs):
    dev = panel[panel["Date"] <= DEV_END].reset_index(drop=True)
    dev_seqs = {
        k: (
            v[0][panel["Date"].to_numpy() <= np.datetime64(DEV_END)],
            v[1][panel["Date"].to_numpy() <= np.datetime64(DEV_END)],
        )
        for k, v in seqs.items()
    }
    rows = []
    for i, c in enumerate(cands):
        t0 = time.time()
        accs, ns = [], []
        for _year, tr_d, te_d in dev_folds(dev["Date"], horizon):
            te_m, p = predict_candidate(c, dev, tr_d, te_d, dev_seqs)
            y = dev.loc[te_m, "y"].to_numpy()
            accs.append(accuracy_score(y, (p >= 0.5).astype(int)))
            ns.append(len(y))
        acc = float(np.average(accs, weights=ns))
        rows.append(
            {
                "horizon": horizon,
                "candidate": label(c),
                "family": c["family"],
                "features": c["features"],
                "params": json.dumps(c["params"]),
                "val_accuracy": acc,
                **{f"acc_{y}": a for y, a in zip(VAL_YEARS, accs)},
            }
        )
        print(
            f"  h={horizon} [{i + 1}/{len(cands)}] {label(c)}: val acc {acc:.4f} ({time.time() - t0:.0f}s)",
            flush=True,
        )
    return pd.DataFrame(rows)


def final_test(panel, horizon, chosen: dict, seqs, quick: bool):
    """Run the chosen models, the current project ensemble and the
    baselines on the untouched final-test period."""
    base = panel[["Date", "ticker", "y", "past_ret_h"]].copy()
    preds = {name: np.full(len(panel), np.nan) for name in list(chosen) + ["current"]}
    folds = list(final_folds(panel["Date"], horizon))
    if quick:
        folds = folds[:2]
    for k, (tr_d, te_d) in enumerate(folds):
        tr_m = panel["Date"].isin(tr_d).to_numpy()
        te_m = panel["Date"].isin(te_d).to_numpy()
        cur = Ensemble().fit(panel.loc[tr_m, config.FEATURES], panel.loc[tr_m, "y"])
        preds["current"][te_m] = cur.predict_proba(panel.loc[te_m, config.FEATURES])[:, 1]
        for name, c in chosen.items():
            if c["family"] == "LSTM" and k % 4 != 0:
                continue  # LSTM retrained once a year (cost)
            if c["family"] == "LSTM":
                te_year = panel["Date"].isin([d for f in folds[k : k + 4] for d in f[1]]).to_numpy()
                te_mask, p = predict_candidate(c, panel, tr_d, panel.loc[te_year, "Date"].unique(), seqs)
                preds[name][te_mask] = p
            elif c["family"] == "TUNED_ENS":
                ps = []
                for sub in c["members"]:
                    te_mask, p = predict_candidate(sub, panel, tr_d, te_d, seqs)
                    ps.append(p)
                preds[name][te_mask] = np.mean(ps, axis=0)
            else:
                te_mask, p = predict_candidate(c, panel, tr_d, te_d, seqs)
                preds[name][te_mask] = p
        print(f"  h={horizon} final fold {k + 1}/{len(folds)} done", flush=True)

    test = base.copy()
    for name, p in preds.items():
        test[f"p_{name}"] = p
    test = test.dropna(subset=[f"p_{n}" for n in preds]).reset_index(drop=True)
    test["ok_persistence"] = ((test["past_ret_h"] > 0).astype(int) == test["y"]).astype(int)
    test["ok_coin"] = 0.5
    rows = []
    for name in preds:
        test[f"ok_{name}"] = ((test[f"p_{name}"] >= 0.5).astype(int) == test["y"]).astype(int)
    for name in list(preds) + ["persistence"]:
        acc = test[f"ok_{name}"].mean()
        lo, hi = evaluation.block_bootstrap_ci(test, f"ok_{name}")
        row = {
            "horizon": horizon,
            "model": name,
            "description": label(chosen[name])
            if name in chosen and "params" in chosen[name]
            else (
                "Equal average of best LR, RF and HGB"
                if name in chosen
                else (
                    "Current project ensemble (unchanged)"
                    if name == "current"
                    else "Repeat last move (best simple rule)"
                )
            ),
            "n": len(test),
            "accuracy": acc,
            "ci_low": lo,
            "ci_high": hi,
        }
        for ref in ["current", "persistence"]:
            if name != ref:
                g = test.assign(gain=test[f"ok_{name}"] - test[f"ok_{ref}"])
                r = evaluation.paired_block_test(g, "gain")
                row[f"vs_{ref}_points"] = 100 * r["diff"]
                row[f"vs_{ref}_p"] = r["p_value"]
        g = test.assign(gain=test[f"ok_{name}"] - 0.5)
        row["vs_coin_p"] = evaluation.paired_block_test(g, "gain")["p_value"]
        rows.append(row)
    return pd.DataFrame(rows), test


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-lstm", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    np.random.seed(SEED)
    t_start = time.time()
    frames = load_frames()
    all_dev, all_final, summary = [], [], {}
    for h in config.HORIZONS:
        print(f"\n=== horizon {h} ===", flush=True)
        panel = add_market_features(evaluation.build_panel(frames, h))
        panel = panel.sort_values(["Date", "ticker"]).reset_index(drop=True)
        seqs = {}
        cands = tree_and_linear_grid(args.quick)
        if not args.no_lstm:
            for fs, feats in FEATURE_SETS.items():
                seqs[fs] = sequences(panel, feats)
            cands += lstm_grid(args.quick)
        dev = tune(panel, h, cands, seqs)
        all_dev.append(dev)

        # choose, using development-period scores only
        best = {}
        for fam in dev["family"].unique():
            r = dev[dev["family"] == fam].sort_values("val_accuracy", ascending=False).iloc[0]
            best[fam] = next(c for c in cands if label(c) == r["candidate"])
        tree_lin = [f for f in ("LR", "RF", "HGB") if f in best]
        top = dev[dev["family"].isin(tree_lin)].sort_values("val_accuracy").iloc[-1]
        chosen = {
            "tuned_best": next(c for c in cands if label(c) == top["candidate"]),
            "tuned_ensemble": {"family": "TUNED_ENS", "members": [best[f] for f in tree_lin]},
        }
        if "LSTM" in best:
            chosen["lstm"] = best["LSTM"]
        print(
            "  chosen:",
            {k: (label(v) if "params" in v else "ensemble") for k, v in chosen.items()},
            flush=True,
        )

        res, test = final_test(panel, h, chosen, seqs, args.quick)
        all_final.append(res)
        test.to_csv(OUT / f"final_predictions_h{h}.csv", index=False)
        summary[f"h{h}"] = {
            "development_period": f"{panel['Date'].min().date()} .. {DEV_END.date()}",
            "validation_years": VAL_YEARS,
            "final_test_period": f"{test['Date'].min().date()} .. {test['Date'].max().date()}",
            "candidates_tried": len(cands),
            "chosen": {k: (label(v) if "params" in v else [label(m) for m in v["members"]]) for k, v in chosen.items()},
            "final": res.to_dict(orient="records"),
        }
        print(res.round(4).to_string(index=False), flush=True)

    pd.concat(all_dev).to_csv(OUT / "development_scores.csv", index=False)
    pd.concat(all_final).to_csv(OUT / "final_test.csv", index=False)
    summary["minutes"] = round((time.time() - t_start) / 60, 1)
    summary["outside_data_note"] = (
        "KSE-100, Brent oil and USD/PKR could not be downloaded: Yahoo Finance returned no data on 11-12 Dec 2026."
    )
    (OUT / "tuning.json").write_text(json.dumps(summary, indent=2, default=str))
    print(f"\nDone in {summary['minutes']} min. Results in {OUT}")


if __name__ == "__main__" and "--backtest" not in sys.argv:
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    main()


def backtest_final(cost_list=(0.0, 0.0015)) -> dict:
    """Would the tuned next-day model have made money on the final-test
    period (2020 onward)? Same rules as scripts/run_backtest.py."""
    from psx_insight import analytics

    test = pd.read_csv(OUT / "final_predictions_h1.csv", parse_dates=["Date"])
    wf = pd.read_csv(
        config.REPORT_DIR / "wf_predictions_h1.csv",
        parse_dates=["Date"],
        usecols=["Date", "ticker", "fwd_ret"],
    )
    p = test.merge(wf, on=["Date", "ticker"], how="inner")
    p["pred_tuned"] = (p["p_tuned_best"] >= 0.5).astype(int)
    p["pred_current"] = (p["p_current"] >= 0.5).astype(int)
    p = p.sort_values(["ticker", "Date"])
    daily = {}
    for name, col in {"tuned": "pred_tuned", "current": "pred_current", "buy_hold": None}.items():
        pos = pd.Series(1.0, index=p.index) if col is None else p[col].astype(float)
        trade = pos.groupby(p["ticker"]).diff().fillna(pos).abs()
        daily[f"{name}_gross"] = (pos * p["fwd_ret"]).groupby(p["Date"]).mean()
        daily[f"{name}_turnover"] = trade.groupby(p["Date"]).mean()
    daily = pd.DataFrame(daily)
    out = {"period": [str(daily.index[0].date()), str(daily.index[-1].date())]}
    for c in cost_list:
        nets = {n: analytics.net_returns(daily, n, c) for n in ("tuned", "current", "buy_hold")}
        row = {n: analytics.performance(r)["annual"] for n, r in nets.items()}
        gap = (nets["tuned"] - nets["buy_hold"]).rename("gain").reset_index()
        row["tuned_vs_buy_hold_p"] = evaluation.paired_block_test(gap, "gain")["p_value"]
        out[f"cost_{c}"] = row
    out["tuned_break_even_cost"] = analytics.break_even_cost(daily, "tuned")
    out["tuned_trades_per_year"] = float(daily["tuned_turnover"].mean() * analytics.DAYS_PER_YEAR)
    return out


if __name__ == "__main__" and "--backtest" in sys.argv:
    res = backtest_final()
    print(json.dumps(res, indent=2))
    s = json.loads((OUT / "tuning.json").read_text())
    s["backtest_h1_final_period"] = res
    (OUT / "tuning.json").write_text(json.dumps(s, indent=2, default=str))
