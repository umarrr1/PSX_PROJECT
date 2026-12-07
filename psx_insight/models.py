"""The prediction model: a weighted soft-voting ensemble of three
scikit-learn classifiers.

Why these models (Lecture 1, step 4: "choose appropriate, explainable models"):
* Logistic Regression: simple and fully interpretable; its coefficients
  give an exact per-prediction explanation (see explain.py).
* Random Forest and Gradient Boosting: strong on tabular data, still
  explainable through permutation importance.
* The earlier LSTM was dropped: it did not beat the baseline and cannot be
  explained to a non-technical user (see docs/DECISION_LOG.md).

All models use class weights so that the less common direction is not
ignored. Scaling is inside the Logistic Regression pipeline, so it is
always fitted on training data only (no leakage from test data).
"""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config


def build_members(seed: int = config.RANDOM_SEED) -> dict:
    return {
        "lr": make_pipeline(StandardScaler(),
                            LogisticRegression(C=0.1, class_weight="balanced", max_iter=1000)),
        "rf": RandomForestClassifier(n_estimators=300, max_depth=6, min_samples_leaf=50,
                                     class_weight="balanced_subsample", n_jobs=-1,
                                     random_state=seed),
        "gb": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200,
                                             l2_regularization=1.0, class_weight="balanced",
                                             random_state=seed),
    }


class Ensemble:
    """Weighted average of member probabilities for the 'UP' class."""

    def __init__(self, weights: dict | None = None, seed: int = config.RANDOM_SEED):
        self.weights = dict(weights or config.ENSEMBLE_WEIGHTS)
        self.members = build_members(seed)
        self.classes_ = np.array([0, 1])

    def fit(self, X, y):
        for model in self.members.values():
            model.fit(X, y)
        return self

    def member_proba(self, X) -> dict:
        """Probability of UP from each member separately."""
        return {name: m.predict_proba(X)[:, 1] for name, m in self.members.items()}

    def predict_proba(self, X) -> np.ndarray:
        parts = self.member_proba(X)
        total = sum(self.weights.values())
        p_up = sum(self.weights[k] * parts[k] for k in parts) / total
        return np.column_stack([1 - p_up, p_up])

    def predict(self, X, threshold: float = config.DECISION_THRESHOLD) -> np.ndarray:
        return (self.predict_proba(X)[:, 1] >= threshold).astype(int)
