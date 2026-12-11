"""Explanations for the model (Explainable AI).

* Global: permutation importance. Shuffle one feature and measure how much
  worse the model's log-loss gets. Big increase = the model relies on it.
  It works for any model, including the ensemble.
* Local (one prediction): exact contributions from the Logistic Regression
  member. For a linear model, log-odds = intercept + sum(coef_i * z_i), so
  each term coef_i * z_i is that feature's push towards UP (+) or DOWN (-),
  measured against an average day in the training data.

Note: the proposal planned SHAP. For a linear model whose features are treated
as independent, coef_i * z_i IS the SHAP value of feature i, so no extra
package is needed (docs/DECISION_LOG.md, no. 18).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import log_loss

from . import config


def permutation_importance(model, X: pd.DataFrame, y, n_repeats: int = 5,
                           seed: int = config.RANDOM_SEED) -> pd.Series:
    """Mean increase in log-loss when each feature is shuffled."""
    rng = np.random.default_rng(seed)
    base = log_loss(y, model.predict_proba(X)[:, 1], labels=[0, 1])
    scores = {}
    for col in X.columns:
        deltas = []
        for _ in range(n_repeats):
            Xp = X.copy()
            Xp[col] = rng.permutation(Xp[col].to_numpy())
            deltas.append(log_loss(y, model.predict_proba(Xp)[:, 1], labels=[0, 1]) - base)
        scores[col] = float(np.mean(deltas))
    return pd.Series(scores).sort_values(ascending=False)


def lr_contributions(model, x_row: pd.DataFrame) -> pd.Series:
    """Per-feature log-odds contributions from the Logistic Regression member
    for a single row. Positive values push towards UP."""
    pipe = model.members["lr"]
    scaler, lr = pipe.steps[0][1], pipe.steps[-1][1]
    z = (x_row[config.FEATURES].to_numpy(float)[0] - scaler.mean_) / scaler.scale_
    contrib = lr.coef_[0] * z
    return pd.Series(contrib, index=config.FEATURES).sort_values(key=np.abs, ascending=False)


def importance_consistency(per_stock: pd.DataFrame) -> dict:
    """RQ3: are the important features the same across stocks?

    `per_stock` has one column per stock and one row per feature. Returns the
    mean pairwise Spearman rank correlation of the importance rankings
    (1 = identical ranking, 0 = unrelated)."""
    from itertools import combinations
    from scipy.stats import spearmanr

    rhos = [spearmanr(per_stock[a], per_stock[b]).statistic
            for a, b in combinations(per_stock.columns, 2)]
    return {"mean_spearman": float(np.nanmean(rhos)), "min": float(np.nanmin(rhos)),
            "max": float(np.nanmax(rhos)), "pairs": len(rhos)}
