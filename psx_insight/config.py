"""Fixed project settings.

Every value here was chosen BEFORE the final evaluation was run, and is not
tuned on test results (see docs/DECISION_LOG.md). Changing a value means
re-running the whole pipeline: `python scripts/run_pipeline.py`.
"""

from pathlib import Path

# ---------------------------------------------------------------- paths
ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"            # unchanged downloads (not committed)
CLEAN_DIR = ROOT / "data" / "clean"        # cleaned versions (not committed)
ARTIFACT_DIR = ROOT / "artifacts"          # trained models + metadata
REPORT_DIR = ROOT / "reports"              # evaluation tables and figures
LOG_DIR = ROOT / "logs"                    # prediction audit log

# ---------------------------------------------------------------- data
# Source: Yahoo Finance via the open-source `yfinance` library.
# PSX tickers carry the ".KA" suffix (Karachi).
DATA_SOURCE = "Yahoo Finance (via yfinance), adjusted daily prices"

# Study period starts in 2010 to exclude the 2008 PSX floor-price freeze,
# when prices were held artificially and normal trading stopped.
START_DATE = "2010-01-01"

# 12 liquid KSE-100 companies covering five sectors. The selection rule
# (long history on the data source, high liquidity, several sectors) was
# written down before modelling. ENGRO.KA and HUBC.KA were dropped because
# the data source no longer serves them (checked 2026-12-07).
STOCKS = {
    "OGDC.KA": ("Oil & Gas Development Co.", "Energy"),
    "PPL.KA": ("Pakistan Petroleum", "Energy"),
    "MARI.KA": ("Mari Petroleum", "Energy"),
    "PSO.KA": ("Pakistan State Oil", "Energy"),
    "HBL.KA": ("Habib Bank", "Banking"),
    "UBL.KA": ("United Bank", "Banking"),
    "MCB.KA": ("MCB Bank", "Banking"),
    "MEBL.KA": ("Meezan Bank", "Banking"),
    "LUCK.KA": ("Lucky Cement", "Cement"),
    "DGKC.KA": ("D.G. Khan Cement", "Cement"),
    "FFC.KA": ("Fauji Fertilizer", "Fertilizer"),
    "SYS.KA": ("Systems Limited", "Technology"),
}

# ---------------------------------------------------------------- targets
# Horizons are in TRADING days. 30- and 90-day forecasts were removed:
# their models did not beat the majority-class baseline (see DECISION_LOG).
HORIZONS = {1: "Next trading day", 7: "7 trading days"}

# ---------------------------------------------------------------- features
# All features are scale-free (ratios, oscillators, returns) so that one
# model can be trained on several stocks with very different price levels.
FEATURES = [
    "ret_1", "ret_5", "ret_10", "ret_20",
    "vol_20",
    "rsi_14",
    "macd_norm", "macd_hist_norm",
    "bb_position", "bb_width_norm",
    "stoch_k", "stoch_d",
    "atr_norm",
    "volume_ratio",
    "price_vs_sma20", "price_vs_sma50",
    "sma_cross",
]

FEATURE_LABELS = {
    "ret_1": "1-day return",
    "ret_5": "5-day return",
    "ret_10": "10-day return",
    "ret_20": "20-day return",
    "vol_20": "20-day volatility",
    "rsi_14": "RSI (14)",
    "macd_norm": "MACD / price",
    "macd_hist_norm": "MACD histogram / price",
    "bb_position": "Bollinger position",
    "bb_width_norm": "Bollinger width / price",
    "stoch_k": "Stochastic %K",
    "stoch_d": "Stochastic %D",
    "atr_norm": "ATR / price",
    "volume_ratio": "Volume vs 20-day avg",
    "price_vs_sma20": "Price vs SMA 20",
    "price_vs_sma50": "Price vs SMA 50",
    "sma_cross": "SMA 10/20 cross",
}

# ---------------------------------------------------------------- model
ENSEMBLE_WEIGHTS = {"lr": 0.2, "rf": 0.4, "gb": 0.4}
DECISION_THRESHOLD = 0.5      # fixed; never tuned on test data
RANDOM_SEED = 42

# ---------------------------------------------------------------- validation
MIN_TRAIN_DAYS = 756          # ~3 years of trading days before the first test
TEST_BLOCK_DAYS = 63          # ~1 quarter per walk-forward fold
N_BOOTSTRAP = 1000
BOOTSTRAP_BLOCK = 20          # trading days per block (keeps autocorrelation)
ALPHA = 0.05
