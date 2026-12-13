"""Draw the design diagrams used in the project documentation.

python scripts/make_diagrams.py     # writes docs/diagrams/*.png
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Ellipse, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "docs" / "diagrams"
GREEN, PALE, GOLD, LINE, TEXT = "#0B6E4F", "#EEF3F0", "#FBF3DC", "#6B7C75", "#1B2A24"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10})


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fill=PALE, color=TEXT, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08", fc=fill, ec=LINE, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color=color, weight="bold" if bold else "normal")


def arrow(ax, a, b, text="", dy=0.1, style="-|>", ls="-"):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle=style, color=LINE, lw=1.3, ls=ls))
    if text:
        ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + dy, text, ha="center", fontsize=9, color=TEXT)


def save(fig, name):
    fig.savefig(OUT / name, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def use_case():
    fig, ax = canvas(10, 6.6)
    ax.add_patch(FancyBboxPatch((2.4, 0.2), 5.2, 6.1, boxstyle="round,pad=0,rounding_size=.1", fc="white", ec=LINE))
    ax.text(5, 6.0, "PSX Insight", ha="center", weight="bold", fontsize=12)
    user = [
        "Analyse one stock",
        "See the market overview",
        "Compare stocks and risk",
        "Run the backtest",
        "Play and learn",
        "Download a report",
    ]
    dev = ["Run the pipeline", "Check drift and the log"]
    for i, t in enumerate(user + dev):
        y = 5.4 - i * 0.67
        ax.add_patch(Ellipse((5, y), 3.7, 0.52, fc=PALE if i < 6 else GOLD, ec=LINE))
        ax.text(5, y, t, ha="center", va="center")
        if i < 6:
            ax.plot([1.35, 3.15], [3.9, y], color=LINE, lw=1)
        else:
            ax.plot([8.65, 6.85], [1.05, y], color=LINE, lw=1)
    for x, y, t in [(1, 3.9, "User"), (9, 1.05, "Developer")]:
        ax.add_patch(plt.Circle((x, y + 0.42), 0.16, fc="white", ec=TEXT))
        for xs, ys in [
            ((x, x), (y + 0.26, y - 0.2)),
            ((x - 0.25, x + 0.25), (y + 0.1, y + 0.1)),
            ((x, x - 0.2), (y - 0.2, y - 0.55)),
            ((x, x + 0.2), (y - 0.2, y - 0.55)),
        ]:
            ax.plot(xs, ys, color=TEXT)
        ax.text(x, y - 0.8, t, ha="center", weight="bold")
    save(fig, "use_case.png")


def architecture():
    fig, ax = canvas(10, 6)
    layers = [
        (
            "Presentation",
            ["app.py\nstock analysis", "dashboard_pages.py\noverview, compare,\nbacktest, game, learn"],
        ),
        (
            "Logic\n(psx_insight)",
            ["features\npatterns", "models\nexplain", "evaluation\nanalytics", "data\nmonitoring"],
        ),
        ("Batch jobs\n(scripts)", ["run_pipeline", "robust_checks", "run_backtest", "write_model_card"]),
        ("Storage", ["data/\nprices", "artifacts/\nmodels", "reports/\nresults", "logs/\npredictions"]),
    ]
    for i, (name, items) in enumerate(layers):
        y = 4.7 - i * 1.5
        box(ax, 0.1, y, 1.7, 1.1, name, fill=GREEN, color="white", bold=True)
        w = (8 - 0.15 * (len(items) - 1)) / len(items)
        for j, t in enumerate(items):
            box(ax, 1.95 + j * (w + 0.15), y, w, 1.1, t)
        if i:
            arrow(ax, (5.95, y + 1.5), (5.95, y + 1.1), style="<|-|>")
    save(fig, "architecture.png")


def data_flow():
    fig, ax = canvas(11, 3.6)
    steps = [
        "Yahoo\nFinance",
        "1. Collect\n+ hash",
        "2. Clean\n7 rules",
        "3. Features\n17 ratios",
        "4. Train and\nwalk-forward\ntest",
        "5. Dashboard",
        "6. Log and\nmonitor",
    ]
    for i, t in enumerate(steps):
        x = 0.05 + i * 1.57
        box(ax, x, 2.1, 1.3, 1.2, t, fill=GOLD if i == 0 else PALE)
        if i:
            arrow(ax, (x - 0.27, 2.7), (x, 2.7))
    for i, t in {1: "data/raw", 2: "data/clean\ncleaning log", 4: "artifacts/\nreports/", 6: "logs/"}.items():
        x = 0.05 + i * 1.57
        arrow(ax, (x + 0.65, 2.1), (x + 0.65, 1.35), ls="--")
        box(ax, x - 0.1, 0.6, 1.5, 0.75, t, fill="white")
    ax.plot([10.12, 10.12, 6.98], [0.6, 0.2, 0.2], color=LINE, ls=":", lw=1.3)
    ax.text(8.5, 0.28, "drift found: retrain", ha="center", fontsize=9)
    arrow(ax, (6.98, 0.2), (6.98, 0.58), ls=":")
    save(fig, "data_flow.png")


def sequence():
    fig, ax = canvas(10, 6.2)
    actors = ["User", "app.py", "data", "features", "model", "monitoring"]
    xs = [0.8 + i * 1.7 for i in range(6)]
    for x, t in zip(xs, actors):
        box(ax, x - 0.65, 5.6, 1.3, 0.5, t, fill=GREEN, color="white", bold=True)
        ax.plot([x, x], [0.2, 5.6], color=LINE, ls="--", lw=1)
    msgs = [
        (0, 1, "choose a stock"),
        (1, 2, "load_recent"),
        (2, 1, "prices + live or saved?"),
        (1, 3, "add_indicators"),
        (3, 1, "17 features"),
        (1, 4, "predict_proba, explain"),
        (4, 1, "probability + reasons"),
        (1, 5, "log_prediction"),
        (1, 0, "result + track record"),
    ]
    for i, (a, b, t) in enumerate(msgs):
        y = 5.15 - i * 0.56
        ax.annotate(
            "",
            xy=(xs[b], y),
            xytext=(xs[a], y),
            arrowprops=dict(arrowstyle="-|>", color=GREEN if a < b else LINE, lw=1.3, ls="-" if a < b else "--"),
        )
        ax.text(
            (xs[a] + xs[b]) / 2,
            y + 0.07,
            t,
            ha="center",
            fontsize=9,
            bbox=dict(fc="white", ec="none", pad=0.6),
        )
    save(fig, "sequence.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (use_case, architecture, data_flow, sequence):
        f()
    print("Wrote", OUT)
