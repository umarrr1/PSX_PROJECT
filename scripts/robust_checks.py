"""Robustness checks on the main results (dependence-aware statistics).

    python scripts/robust_checks.py            # about 5 minutes

Why this exists
McNemar's test treats every row as independent. Ours are not: 12 stocks move
together on the same day, and neighbouring 7-day labels share six days. These
checks resample whole blocks of dates, so they do not need independence.

1. Model minus baseline accuracy: PAIRED block bootstrap, for block lengths
   20, 60 and 120 days, against EVERY baseline (pooled, per stock, per sector).
2. RQ2: repeat the random split with several seeds and bootstrap the
   difference from walk-forward.
3. RQ3: permutation test of the mean rank correlation between stocks.
4. RQ4: permutation test of sector differences in gain over the baseline.

Output: reports/robust.json
"""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import config  # noqa: E402
from psx_insight import evaluation as ev  # noqa: E402
from psx_insight.models import Ensemble  # noqa: E402

SEEDS = range(5)


def paired_bootstrap(d, value, block):
    """Thin wrapper: the tested implementation lives in psx_insight.evaluation."""
    r = ev.paired_block_test(d, value, block=block)
    return {"diff": r["diff"], "ci": r["ci"], "p": r["p_value"], "block": block}


def main():
    out = {}
    frames = {t: pd.read_csv(config.CLEAN_DIR / f"{t}.csv", index_col="Date", parse_dates=True) for t in config.STOCKS}
    for h in config.HORIZONS:
        wf = pd.read_csv(config.REPORT_DIR / f"wf_predictions_h{h}.csv", parse_dates=["Date"])
        p = ev.add_correct_columns(wf)
        r = {}
        base = ev.best_baseline(wf)
        for b in ev.BASELINES:
            p[f"d_{b}"] = p["ok_model"] - p[f"ok_{b}"]
        r["best_baseline"] = base
        r["vs_baselines"] = {b: [paired_bootstrap(p, f"d_{b}", bl) for bl in (20, 60, 120)] for b in ev.BASELINES}
        p["chance"] = p["ok_model"] - 0.5
        r["vs_chance"] = paired_bootstrap(p, "chance", 60)
        for by in ("ticker", "sector"):
            rows = {k: paired_bootstrap(g, f"d_{base}", 60) for k, g in p.groupby(by)}
            adj = ev.benjamini_hochberg([x["p"] for x in rows.values()])
            for x, a in zip(rows.values(), adj):
                x["p_adj"] = float(a)
            r[by] = rows

        # RQ2: random split, several seeds, measured against walk-forward on the SAME rows
        panel = ev.build_panel(frames, h)
        panel = panel.merge(p[["Date", "ticker", "ok_model"]], on=["Date", "ticker"], how="left")
        accs, gaps = [], []
        for seed in SEEDS:
            idx = np.random.default_rng(seed).permutation(len(panel))
            cut = int(0.8 * len(panel))
            tr, te = panel.iloc[idx[:cut]], panel.iloc[idx[cut:]].copy()
            m = Ensemble(seed=seed).fit(tr[config.FEATURES], tr["y"])
            te["ok_rand"] = ((m.predict_proba(te[config.FEATURES])[:, 1] >= 0.5).astype(int) == te["y"]).astype(int)
            accs.append(float(te["ok_rand"].mean()))
            te = te.dropna(subset=["ok_model"])
            te["gap"] = te["ok_rand"] - te["ok_model"]
            gaps.append(te[["Date", "gap"]])
        r["random_split"] = {
            "accuracies": accs,
            "mean": float(np.mean(accs)),
            "same_rows_gap": paired_bootstrap(pd.concat(gaps), "gap", 60),
        }

        # RQ3: are per-stock importance rankings related?
        imp = pd.read_csv(config.REPORT_DIR / f"importance_per_stock_h{h}.csv", index_col=0)
        ranks = imp.rank().to_numpy()
        pairs = list(itertools.combinations(range(ranks.shape[1]), 2))
        mean_rho = lambda m: np.mean([stats.spearmanr(m[:, i], m[:, j])[0] for i, j in pairs])  # noqa: B023 (called within this loop pass)
        rho, rng = mean_rho(ranks), np.random.default_rng(0)
        null = [
            mean_rho(np.column_stack([rng.permutation(ranks[:, j]) for j in range(ranks.shape[1])])) for _ in range(500)
        ]
        r["importance_perm"] = {
            "mean_spearman": float(rho),
            "p": float((np.sum(np.array(null) >= rho) + 1) / 501),
        }

        # RQ4: spread of sector gains; null = sector labels shuffled across stocks, all 12 kept whole
        gain = p.groupby("ticker")[f"d_{base}"].mean()
        sec = pd.Series({t: config.STOCKS[t][1] for t in gain.index})
        spread = lambda s: gain.groupby(s.to_numpy()).mean().std()  # noqa: B023 (called within this loop pass)
        obs = spread(sec)
        sh = [spread(sec.sample(frac=1, random_state=i)) for i in range(2000)]
        r["sector_perm"] = {"p": float((np.sum(np.array(sh) >= obs) + 1) / 2001)}
        # Non-overlapping check for h=7: keep every h-th date only
        ud = np.sort(p["Date"].unique())
        sub = p[p["Date"].isin(ud[::h])]
        r["every_hth_day"] = {
            "n": len(sub),
            "model": float(sub["ok_model"].mean()),
            "baseline": float(sub[f"ok_{base}"].mean()),
            **paired_bootstrap(sub, f"d_{base}", 12),
        }
        out[h] = r

        # refresh the per-group tables and the model metadata used by the app and report
        wf["year"] = wf["Date"].dt.year
        for by in ("ticker", "sector", "year"):
            ev.group_table(wf, by).to_csv(config.REPORT_DIR / f"{by}_h{h}.csv", index=False)
        mpath = config.ARTIFACT_DIR / f"model_h{h}.json"
        meta = json.loads(mpath.read_text())
        meta["walk_forward"]["paired_vs_baseline"] = ev.paired_block_test(p, f"d_{base}")
        meta["walk_forward"]["paired_vs_chance"] = ev.paired_block_test(p, "chance")
        mpath.write_text(json.dumps(meta, indent=2))
    (config.REPORT_DIR / "robust.json").write_text(json.dumps(out, indent=2))
    for h, r in out.items():
        b = r["vs_baselines"][r["best_baseline"]][1]
        print(
            f"h={h}: model - {r['best_baseline']} = {b['diff'] * 100:+.2f} pp, 95% CI "
            f"{b['ci'][0] * 100:+.2f} to {b['ci'][1] * 100:+.2f}, p = {b['p']:.3f}"
        )


if __name__ == "__main__":
    main()
