"""Make single-column (3.4 inch wide) figures for the IEEE-format report and
the slides, from the tables written by run_pipeline.py.

    python scripts/make_report_figures.py
"""

import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.dates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import config  # noqa: E402

R = config.REPORT_DIR
OUT = R / "figures" / "report"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 7,
        "axes.titlesize": 7.5,
        "axes.labelsize": 7,
        "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5,
        "legend.fontsize": 6.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
BLUE, GOLD, GREY, RED, GREEN = "#1f4e9c", "#c98a10", "#9aa0a6", "#c0392b", "#2e7d32"
NAMES = {
    "model": "Ensemble",
    "majority": "Majority class",
    "persistence": "Persistence",
    "always_up": "Always UP",
    "member_lr": "Logistic Reg.",
    "member_rf": "Random Forest",
    "member_gb": "Grad. Boosting",
}
H = list(config.HORIZONS)


def save(fig, name):
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / name, dpi=300, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


# Fig 1: accuracy + 95% CI, both horizons side by side
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.1), sharey=True)
for ax, h in zip(axes, H):
    t = pd.read_csv(R / f"overall_h{h}.csv")
    order = ["model", "member_lr", "member_rf", "member_gb", "majority", "persistence", "always_up"]
    t = t.set_index("method").loc[order].reset_index()
    y = np.arange(len(t))[::-1]
    col = [BLUE if m == "model" else GREY if m.startswith("member") else GOLD for m in t["method"]]
    ax.errorbar(
        t["accuracy"],
        y,
        xerr=[t["accuracy"] - t["acc_ci_low"], t["acc_ci_high"] - t["accuracy"]],
        fmt="none",
        ecolor="#555",
        elinewidth=0.6,
        capsize=1.5,
    )
    ax.scatter(t["accuracy"], y, c=col, s=12, zorder=3)
    ax.axvline(0.5, color="black", lw=0.5, ls=":")
    ax.set_yticks(y, [NAMES[m] for m in t["method"]])
    ax.set_title(f"h = {h} ({config.HORIZONS[h].lower()})")
    ax.set_xlabel("Accuracy (95% CI)")
    ax.grid(axis="x", lw=0.3, alpha=0.5)
save(fig, "fig_accuracy.png")

# Fig 2: per-stock model accuracy minus best baseline, with BH-adjusted significance
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.4), sharey=True)
for ax, h in zip(axes, H):
    t = pd.read_csv(R / f"ticker_h{h}.csv").sort_values("ticker", ascending=False)
    diff = (t["model_acc"] - t["baseline_acc"]) * 100
    col = [GREEN if s and d > 0 else RED if s else GREY for s, d in zip(t["p_adj_bh"] < 0.05, diff)]
    ax.barh(t["ticker"].str.replace(".KA", ""), diff, color=col)
    ax.axvline(0, color="black", lw=0.5)
    ax.set_title(f"h = {h}: vs {t['baseline'].iloc[0]}")
    ax.set_xlabel("Accuracy gain (pp)")
    ax.grid(axis="x", lw=0.3, alpha=0.5)
save(fig, "fig_per_stock.png")

# Fig 3: by year
fig, axes = plt.subplots(2, 1, figsize=(3.4, 2.8), sharex=True)
for ax, h in zip(axes, H):
    t = pd.read_csv(R / f"year_h{h}.csv")
    ax.fill_between(t["year"], t["ci_low"], t["ci_high"], color=BLUE, alpha=0.15, lw=0)
    ax.plot(t["year"], t["model_acc"], "o-", color=BLUE, ms=2.5, lw=0.9, label="Ensemble (95% CI)")
    ax.plot(
        t["year"],
        t["baseline_acc"],
        "s--",
        color=GOLD,
        ms=2.2,
        lw=0.8,
        label=f"Best baseline ({t['baseline'].iloc[0]})",
    )
    ax.axhline(0.5, color="black", lw=0.5, ls=":")
    ax.set_ylabel(f"Accuracy, h={h}")
    ax.grid(lw=0.3, alpha=0.5)
axes[0].legend(loc="upper left", frameon=False, ncol=2)
axes[1].set_xlabel("Test year")
save(fig, "fig_by_year.png")

# Fig 4: leakage experiment
rows = []
for h in H:
    t = pd.read_csv(R / f"leakage_h{h}.csv")
    for _, r in t.iterrows():
        rows.append((h, r["setup"], r["accuracy"]))
short = {
    "Random 80/20 split (leaky)": "Random 80/20 split",
    "Walk-forward + threshold tuned on test (leaky)": "Threshold tuned on test",
    "Walk-forward, fixed threshold (correct)": "Walk-forward (correct)",
}
fig, ax = plt.subplots(figsize=(3.4, 1.9))
labels = [f"h={h}: {short[s]}" for h, s, _ in rows]
vals = [a for _, _, a in rows]
cols = [GREEN if "correct" in s else RED for _, s, _ in rows]
ax.barh(range(len(vals))[::-1], vals, color=cols, height=0.6)
for i, v in zip(range(len(vals))[::-1], vals):
    ax.text(v + 0.002, i, f"{v * 100:.1f}%", va="center", fontsize=6.5)
ax.set_yticks(range(len(vals))[::-1], labels)
ax.axvline(0.5, color="black", lw=0.5, ls=":")
ax.set_xlim(0.45, max(vals) + 0.06)
ax.set_xlabel("Reported accuracy")
save(fig, "fig_leakage.png")

# Fig 5: permutation importance (top 8) both horizons
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.2))
for ax, h in zip(axes, H):
    s = pd.read_csv(R / f"importance_h{h}.csv", index_col=0)["importance"].head(8)[::-1]
    ax.barh([config.FEATURE_LABELS[f] for f in s.index], s.values * 1000, color=BLUE)
    ax.set_title(f"h = {h}")
    ax.set_xlabel("Log-loss incr. (×1000)", fontsize=6.5)
    ax.grid(axis="x", lw=0.3, alpha=0.5)
save(fig, "fig_importance.png")

# Fig 6: calibration
fig, ax = plt.subplots(figsize=(3.4, 2.2))
ax.plot([0, 1], [0, 1], color="black", lw=0.5, ls=":", label="Perfect calibration")
for h, c in zip(H, [BLUE, GOLD]):
    t = pd.read_csv(R / f"calibration_h{h}.csv")
    t = t[t["n"] >= 100]
    ax.plot(t["mean_pred"], t["observed_up"], "o-", color=c, ms=2.5, lw=0.9, label=f"h = {h}")
ax.set_xlim(0.25, 0.75)
ax.set_ylim(0.25, 0.75)
ax.set_xlabel("Predicted probability of UP")
ax.set_ylabel("Observed share of UP")
ax.legend(frameon=False)
ax.grid(lw=0.3, alpha=0.5)
save(fig, "fig_calibration.png")

# Fig 0: the six-step process with its professional responsibility and evidence
steps = [
    ("1. Collect", "Legal & ethical source,\nno personal data", "provenance + SHA-256"),
    ("2. Clean", "Transparency,\nno manipulation", "cleaning_log.csv"),
    ("3. Explore", "Avoid confirmation\nbias (test H0)", "RQ1-RQ4, all results"),
    ("4. Model", "Explainable models,\nproper evaluation", "walk-forward + purge"),
    ("5. Deploy", "Monitoring &\naccountability", "audit log, PSI drift"),
    ("6. Communicate", "Honesty about\nlimits", "baseline + CI on screen"),
]
fig, ax = plt.subplots(figsize=(3.4, 2.75))
ax.set_xlim(0, 3.4)
ax.set_ylim(0, len(steps) * 0.45 + 0.1)
ax.axis("off")
for i, (s, resp, ev) in enumerate(steps):
    y = (len(steps) - 1 - i) * 0.45 + 0.1
    for x, w, txt, fc, bold in [
        (0.02, 0.78, s, BLUE, True),
        (0.9, 1.25, resp, "#e8eef8", False),
        (2.25, 1.13, ev, "#fdf3e1", False),
    ]:
        ax.add_patch(plt.Rectangle((x, y), w, 0.36, fc=fc, ec="#555", lw=0.4))
        ax.text(
            x + w / 2,
            y + 0.18,
            txt,
            ha="center",
            va="center",
            fontsize=6.3,
            color="white" if bold else "black",
            weight="bold" if bold else "normal",
        )
    if i < len(steps) - 1:
        ax.annotate("", xy=(0.41, y - 0.08), xytext=(0.41, y), arrowprops=dict(arrowstyle="->", lw=0.6))
ax.text(1.525, len(steps) * 0.45 + 0.03, "Professional responsibility", ha="center", fontsize=6.5, style="italic")
ax.text(2.815, len(steps) * 0.45 + 0.03, "Evidence in repository", ha="center", fontsize=6.5, style="italic")
save(fig, "fig_process.png")

# Backtest: growth of 100 without and with trading costs
from psx_insight import analytics  # noqa: E402

d = pd.read_csv(analytics.BACKTEST_PATH, index_col="Date", parse_dates=True)
fig, axes = plt.subplots(1, 2, figsize=(3.4, 1.9), sharey=True)
for ax, c in zip(axes, (0, 0.0015)):
    for n, lab, col in [
        ("model", "Ensemble", BLUE),
        ("persistence", "Persistence", GOLD),
        ("buy_hold", "Buy and hold", GREY),
    ]:
        ax.plot(d.index, 100 * (1 + analytics.net_returns(d, n, c)).cumprod(), color=col, lw=1, label=lab)
    ax.set_yscale("log")
    ax.set_title("Free trading" if c == 0 else f"Cost {c:.2%} per trade")
    ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(4))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
axes[0].set_ylabel("Growth of 100 (log scale)")
axes[0].legend(frameon=False, loc="upper left")
save(fig, "fig_backtest.png")

# Walk-forward scheme: the training window grows, a purge gap, then one quarter of testing
fig, ax = plt.subplots(figsize=(3.4, 1.35))
for i in range(4):
    y, train = 3 - i, 3.0 + i
    for x, w, fc in [(0, train, BLUE), (train, 0.25, RED), (train + 0.25, 0.75, GOLD)]:
        ax.add_patch(plt.Rectangle((x, y), w, 0.62, fc=fc, ec="white", lw=0.5))
    ax.text(train / 2, y + 0.3, "Train (all earlier dates)", ha="center", va="center", color="white", fontsize=6.3)
    ax.text(train + 0.625, y + 0.3, "Test", ha="center", va="center", fontsize=6.3)
    ax.text(-0.1, y + 0.3, f"Fold {i + 1}", ha="right", va="center", fontsize=6.5)
ax.annotate("", xy=(7.0, -0.2), xytext=(0, -0.2), arrowprops=dict(arrowstyle="->", lw=0.6))
ax.text(3.5, -0.62, "Time", ha="center", fontsize=6.5)
ax.annotate(
    "purged days",
    xy=(3.125, 3.62),
    xytext=(4.6, 3.95),
    fontsize=6.3,
    va="center",
    arrowprops=dict(arrowstyle="->", lw=0.5),
)
ax.set_xlim(-0.8, 7.1)
ax.set_ylim(-0.75, 4.2)
ax.axis("off")
save(fig, "fig_walkforward.png")

print("Figures written to", OUT)
print(json.dumps({f.name: f.stat().st_size for f in OUT.glob("*.png")}, indent=1))
