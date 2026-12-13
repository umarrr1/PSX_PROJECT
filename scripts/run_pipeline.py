"""Run the full, reproducible PSX Insight pipeline.

    python scripts/run_pipeline.py            # download fresh data, then run
    python scripts/run_pipeline.py --offline  # reuse data/raw/ downloads

Steps
1. Collect: download each stock, store it unchanged with a provenance record.
2. Clean: apply the documented rules and write reports/cleaning_log.csv.
3. Evaluate: walk-forward validation for each horizon against baselines,
   with confidence intervals, McNemar tests, sector/period breakdowns,
   calibration and the leakage experiment.
4. Explain: permutation importance overall and per stock (RQ3).
5. Train the final models on all data and save them with a metadata file
   (model card numbers, drift reference) in artifacts/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import __version__, config, data, evaluation, explain, monitoring  # noqa: E402
from psx_insight.models import Ensemble  # noqa: E402

warnings.filterwarnings("ignore", category=FutureWarning)
FIG_DIR = config.REPORT_DIR / "figures"
HOLDOUT_DAYS = 504  # last ~2 years, used only for importance (RQ3)


def collect_and_clean(offline: bool) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    frames, logs, inventory = {}, [], []
    config.CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for ticker, (name, sector) in config.STOCKS.items():
        if offline:
            raw = data.load_raw(ticker)
            prov = json.loads((config.RAW_DIR / f"{ticker}.provenance.json").read_text())
        else:
            raw = data.download(ticker, start="2008-01-01")
            if raw.empty:
                print(f"  ! {ticker}: no data from source, skipped")
                continue
            prov = data.save_raw(ticker, raw)
            time.sleep(1)  # polite, low-rate downloading
        clean, steps = data.clean(raw, ticker)
        clean.to_csv(config.CLEAN_DIR / f"{ticker}.csv")
        frames[ticker] = clean
        logs.extend(steps)
        inventory.append(
            {
                "ticker": ticker,
                "company": name,
                "sector": sector,
                "raw_rows": prov["rows"],
                "clean_rows": len(clean),
                "first_date": str(clean.index.min().date()),
                "last_date": str(clean.index.max().date()),
                "downloaded_utc": prov["downloaded_utc"],
                "sha256": prov["sha256"],
            }
        )
        print(f"  {ticker}: {prov['rows']} raw -> {len(clean)} clean rows")
    return frames, data.cleaning_log_frame(logs), pd.DataFrame(inventory)


def plot_results(results: dict) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    names = {
        "model": "Ensemble",
        "majority": "Majority class",
        "persistence": "Persistence",
        "always_up": "Always UP",
        "member_lr": "Logistic Reg.",
        "member_rf": "Random Forest",
        "member_gb": "Gradient Boost.",
    }

    # Fig 1: accuracy with 95% CI, model vs baselines, per horizon
    fig, axes = plt.subplots(1, len(results), figsize=(11, 4), sharey=True)
    for ax, (h, r) in zip(np.atleast_1d(axes), results.items()):
        t = r["overall"]
        y = np.arange(len(t))
        err = [t["accuracy"] - t["acc_ci_low"], t["acc_ci_high"] - t["accuracy"]]
        colors = [
            "#1f6feb" if m == "model" else "#8b949e" if m.startswith("member") else "#d29922" for m in t["method"]
        ]
        ax.barh(y, t["accuracy"], xerr=err, color=colors, capsize=3)
        ax.axvline(0.5, color="black", lw=0.8, ls="--")
        ax.set_yticks(y, [names[m] for m in t["method"]])
        ax.set_xlim(0.40, 0.62)
        ax.set_title(f"{config.HORIZONS[h]} (h={h})")
        ax.set_xlabel("Out-of-sample accuracy (95% CI)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_accuracy_vs_baselines.png", dpi=200)
    plt.close(fig)

    # Fig 2: accuracy by sector and by year (model vs best baseline)
    fig, axes = plt.subplots(2, len(results), figsize=(11, 7))
    axes = np.array(axes).reshape(2, -1)
    for j, (h, r) in enumerate(results.items()):
        for i, key in enumerate(["sector", "year"]):
            t = r[key]
            ax = axes[i, j]
            x = np.arange(len(t))
            ax.bar(
                x - 0.2,
                t["model_acc"],
                0.4,
                label="Ensemble",
                color="#1f6feb",
                yerr=[t["model_acc"] - t["ci_low"], t["ci_high"] - t["model_acc"]],
                capsize=2,
            )
            ax.bar(
                x + 0.2,
                t["baseline_acc"],
                0.4,
                label=f"Best baseline ({t['baseline'].iloc[0]})",
                color="#d29922",
            )
            ax.set_xticks(x, t[key].astype(str), rotation=45 if key == "year" else 20, fontsize=8)
            ax.axhline(0.5, color="black", lw=0.8, ls="--")
            ax.set_ylim(0.35, 0.70)
            ax.set_title(f"h={h}: accuracy by {key}")
            if i == 0 and j == 0:
                ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_sector_and_period.png", dpi=200)
    plt.close(fig)

    # Fig 3: leakage experiment
    fig, ax = plt.subplots(figsize=(8, 3.2))
    labels, vals, cols = [], [], []
    for h, r in results.items():
        for _, row in r["leakage"].iterrows():
            labels.append(f"h={h}: {row['setup']}")
            vals.append(row["accuracy"])
            cols.append("#2ea043" if "correct" in row["setup"] else "#f85149")
    ax.barh(range(len(vals)), vals, color=cols)
    ax.set_yticks(range(len(vals)), labels, fontsize=8)
    ax.axvline(0.5, color="black", lw=0.8, ls="--")
    ax.set_xlim(0.45, max(vals) + 0.05)
    ax.set_xlabel("Reported accuracy")
    ax.set_title("How evaluation mistakes inflate accuracy (same data, same model)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig3_leakage_experiment.png", dpi=200)
    plt.close(fig)

    # Fig 4: permutation importance
    fig, axes = plt.subplots(1, len(results), figsize=(11, 4.5))
    for ax, (h, r) in zip(np.atleast_1d(axes), results.items()):
        imp = r["importance"].head(10)[::-1]
        ax.barh([config.FEATURE_LABELS[f] for f in imp.index], imp.values, color="#1f6feb")
        ax.set_title(f"h={h}: permutation importance")
        ax.set_xlabel("Increase in log-loss when shuffled")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig4_feature_importance.png", dpi=200)
    plt.close(fig)

    # Fig 5: calibration
    fig, ax = plt.subplots(figsize=(5, 4.5))
    ax.plot([0, 1], [0, 1], "k--", lw=0.8, label="Perfect calibration")
    for h, r in results.items():
        c = r["calibration"][r["calibration"]["n"] >= 30]
        ax.plot(c["mean_pred"], c["observed_up"], "o-", label=f"h={h}")
    ax.set_xlabel("Predicted probability of UP")
    ax.set_ylabel("Observed share of UP")
    ax.set_xlim(0.2, 0.8)
    ax.set_ylim(0.2, 0.8)
    ax.legend()
    ax.set_title("Calibration (bins with n >= 30)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig5_calibration.png", dpi=200)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", help="reuse data/raw instead of downloading")
    args = ap.parse_args()
    t0 = time.time()
    for d in (config.REPORT_DIR, config.ARTIFACT_DIR, FIG_DIR):
        d.mkdir(parents=True, exist_ok=True)

    print("1-2. Collecting and cleaning data")
    frames, clog, inventory = collect_and_clean(args.offline)
    clog.to_csv(config.REPORT_DIR / "cleaning_log.csv", index=False)
    inventory.to_csv(config.REPORT_DIR / "data_inventory.csv", index=False)
    last_date = max(pd.to_datetime(inventory["last_date"]))
    version = f"{__version__}+data{last_date:%Y%m%d}"

    results, summary = (
        {},
        {
            "model_version": version,
            "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stocks": list(frames),
            "horizons": {},
        },
    )
    for h in config.HORIZONS:
        print(f"\n3. Walk-forward evaluation, horizon {h}")
        panel = evaluation.build_panel(frames, h)
        preds = evaluation.run_walk_forward(panel, h)
        preds.to_csv(config.REPORT_DIR / f"wf_predictions_h{h}.csv", index=False)
        preds["year"] = pd.to_datetime(preds["Date"]).dt.year

        r = {
            "overall": evaluation.overall_table(preds),
            "ticker": evaluation.group_table(preds, "ticker"),
            "sector": evaluation.group_table(preds, "sector"),
            "year": evaluation.group_table(preds, "year"),
            "calibration": evaluation.calibration_table(preds),
            "leakage": evaluation.leakage_experiment(panel, preds, h),
        }
        base = evaluation.best_baseline(preds)
        pc = evaluation.add_correct_columns(preds)
        mc = evaluation.mcnemar_exact(pc["ok_model"], pc[f"ok_{base}"])
        chi = evaluation.sector_independence_test(preds)
        cover = evaluation.range_coverage(preds, h)

        print(f"4. Permutation importance, horizon {h}")
        udates = np.array(sorted(panel["Date"].unique()))
        split = udates[-HOLDOUT_DAYS]
        train = panel[panel["Date"] < udates[-HOLDOUT_DAYS - h]]
        hold = panel[panel["Date"] >= split]
        imp_model = Ensemble().fit(train[config.FEATURES], train["y"])
        r["importance"] = explain.permutation_importance(imp_model, hold[config.FEATURES], hold["y"])
        per_stock = pd.DataFrame(
            {
                t: explain.permutation_importance(imp_model, g[config.FEATURES], g["y"], n_repeats=3)
                for t, g in hold.groupby("ticker")
            }
        )
        consistency = explain.importance_consistency(per_stock)
        per_stock.to_csv(config.REPORT_DIR / f"importance_per_stock_h{h}.csv")

        for name, table in r.items():
            if isinstance(table, pd.DataFrame):
                table.to_csv(config.REPORT_DIR / f"{name}_h{h}.csv", index=False)
        r["importance"].rename("importance").to_csv(config.REPORT_DIR / f"importance_h{h}.csv")
        results[h] = r

        print(f"5. Training final model, horizon {h}")
        final = Ensemble().fit(panel[config.FEATURES], panel["y"])
        ov = r["overall"].set_index("method")
        meta = {
            "model_version": version,
            "horizon": h,
            "label": config.HORIZONS[h],
            "trained_utc": summary["generated_utc"],
            "train_rows": int(len(panel)),
            "train_period": [str(panel["Date"].min().date()), str(panel["Date"].max().date())],
            "stocks": list(frames),
            "features": config.FEATURES,
            "weights": config.ENSEMBLE_WEIGHTS,
            "threshold": config.DECISION_THRESHOLD,
            "walk_forward": {
                "test_rows": int(len(preds)),
                "test_period": [
                    str(pd.Timestamp(preds["Date"].min()).date()),
                    str(pd.Timestamp(preds["Date"].max()).date()),
                ],
                "accuracy": float(ov.loc["model", "accuracy"]),
                "acc_ci": [float(ov.loc["model", "acc_ci_low"]), float(ov.loc["model", "acc_ci_high"])],
                "balanced_accuracy": float(ov.loc["model", "balanced_accuracy"]),
                "brier": float(ov.loc["model", "brier"]),
                "best_baseline": base,
                "baseline_accuracy": float(ov.loc[base, "accuracy"]),
                "baseline_ci": [float(ov.loc[base, "acc_ci_low"]), float(ov.loc[base, "acc_ci_high"])],
                "mcnemar_vs_baseline": mc,
                "up_rate": float(preds["y"].mean()),
            },
            "range_coverage": cover,
            "sector_chi2": chi,
            "importance_consistency": consistency,
            "global_importance": r["importance"].to_dict(),
            "drift_edges": {f: monitoring.quantile_edges(panel[f].to_numpy(float)) for f in config.FEATURES},
        }
        joblib.dump(final, config.ARTIFACT_DIR / f"model_h{h}.joblib", compress=3)
        (config.ARTIFACT_DIR / f"model_h{h}.json").write_text(json.dumps(meta, indent=2))
        summary["horizons"][h] = {k: v for k, v in meta.items() if k != "drift_edges"}
        summary["horizons"][h]["leakage"] = r["leakage"].to_dict("records")

    (config.REPORT_DIR / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    plot_results(results)
    print("\n6. Dependence-aware robustness checks")
    import robust_checks

    robust_checks.main()
    print("\n7. Backtest with trading costs")
    import run_backtest

    run_backtest.main()
    print(f"\nDone in {(time.time() - t0) / 60:.1f} min. Version {version}")


if __name__ == "__main__":
    main()
