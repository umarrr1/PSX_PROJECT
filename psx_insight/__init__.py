"""PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange.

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

PROJECT_TITLE = "PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange"
__version__ = "2.5.3"
