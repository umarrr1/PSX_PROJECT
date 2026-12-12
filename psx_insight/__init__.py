"""PSX Insight: an explainable and honestly evaluated analysis and prediction
system for the Pakistan Stock Exchange (PSX).

Educational project for the Professional Practices (Data Science) course.
Nothing in this package is investment advice.

Modules
-------
config      : stock universe, horizons, paths and fixed settings
data        : download, raw-data provenance and documented cleaning
features    : technical indicators and prediction targets (no look-ahead)
models      : the ensemble (Logistic Regression + Random Forest + Gradient Boosting)
evaluation  : walk-forward validation, baselines and statistical tests
explain     : global and per-prediction explanations
patterns    : rule-based chart-pattern detection
monitoring  : prediction log, outcome checking and data-drift measurement
"""

__version__ = "2.4.0"
