"""Automated checks for the parts where a silent bug would make results
dishonest: look-ahead in features, leakage in validation, cleaning rules,
statistics and the audit log.

Run:  python -m unittest discover -s tests -v
(no internet needed; all data here is synthetic)
"""

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from psx_insight import config, data, evaluation, explain, monitoring, patterns  # noqa: E402
from psx_insight.features import add_indicators, add_target  # noqa: E402
from psx_insight.models import Ensemble  # noqa: E402


def synthetic_prices(n=400, seed=0, start="2015-01-01"):
    """Random-walk OHLCV data that looks like a real stock."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.015, n)))
    open_ = close * (1 + rng.normal(0, 0.003, n))
    high = np.maximum(open_, close) * (1 + rng.uniform(0, 0.01, n))
    low = np.minimum(open_, close) * (1 - rng.uniform(0, 0.01, n))
    vol = rng.integers(100_000, 1_000_000, n).astype(float)
    idx = pd.bdate_range(start, periods=n, name="Date")
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close,
                         "Volume": vol}, index=idx)


class TestFeatures(unittest.TestCase):
    def test_no_lookahead(self):
        """Changing FUTURE prices must not change PAST features."""
        df = synthetic_prices()
        a = add_indicators(df)
        changed = df.copy()
        changed.iloc[300:, :4] *= 1.5            # shock everything after day 300
        b = add_indicators(changed)
        pd.testing.assert_frame_equal(a[config.FEATURES].iloc[:300], b[config.FEATURES].iloc[:300])

    def test_target_definition(self):
        df = synthetic_prices(50)
        d = add_target(df, 7)
        t = 10
        expected = float(df["Close"].iloc[t + 7] > df["Close"].iloc[t])
        self.assertEqual(d["target_7"].iloc[t], expected)
        self.assertTrue(d["target_7"].iloc[-7:].isna().all())   # unknown future

    def test_features_scale_free(self):
        """Multiplying all prices by 10 must leave the model inputs unchanged."""
        df = synthetic_prices()
        big = df.copy()
        big[["Open", "High", "Low", "Close"]] *= 10
        a = add_indicators(df)[config.FEATURES].dropna()
        b = add_indicators(big)[config.FEATURES].dropna()
        np.testing.assert_allclose(a.values, b.values, rtol=1e-6, atol=1e-9)


class TestCleaning(unittest.TestCase):
    def test_rules_and_log(self):
        df = synthetic_prices(30)
        df = pd.concat([df, df.iloc[[5]]])                    # duplicate date
        df.iloc[10, df.columns.get_loc("Volume")] = 0         # holiday bar
        df.iloc[12, df.columns.get_loc("High")] = 1.0         # impossible High
        df.iloc[14, df.columns.get_loc("Close")] = np.nan     # missing value
        clean, log = data.clean(df, "TEST", start="2000-01-01")
        steps = {s.step: s.rows_affected for s in log}
        self.assertEqual(steps["1. duplicate dates"], 1)
        self.assertEqual(steps["3. missing values"], 1)
        self.assertEqual(steps["4. zero-volume days"], 1)
        self.assertEqual(steps["5. impossible prices"], 1)
        self.assertEqual(len(clean), 27)
        self.assertTrue(clean.index.is_monotonic_increasing)


class TestValidation(unittest.TestCase):
    def test_walk_forward_is_purged_and_ordered(self):
        dates = pd.Series(pd.bdate_range("2015-01-01", periods=1200))
        for h in (1, 7):
            for train, test in evaluation.walk_forward_folds(dates, h, min_train=500, block=63):
                self.assertLess(train.max(), test.min())
                gap = np.searchsorted(np.array(sorted(dates)), test.min()) - \
                    np.searchsorted(np.array(sorted(dates)), train.max())
                self.assertGreater(gap, h)        # labels of training rows end before test

    def test_bh_adjustment(self):
        adj = evaluation.benjamini_hochberg([0.01, 0.04, 0.03, 0.20])
        np.testing.assert_allclose(adj, [0.04, 0.0533333, 0.0533333, 0.20], rtol=1e-4)

    def test_mcnemar_symmetry(self):
        a = np.array([1, 1, 1, 0, 0, 1, 1, 0])
        b = np.array([1, 0, 0, 0, 1, 1, 0, 0])
        r = evaluation.mcnemar_exact(a, b)
        self.assertEqual((r["a_only_right"], r["b_only_right"]), (3, 1))
        self.assertAlmostEqual(r["p_value"], 0.625, places=3)

    def test_bootstrap_ci_contains_mean(self):
        rng = np.random.default_rng(1)
        p = pd.DataFrame({"Date": np.repeat(pd.bdate_range("2020-01-01", periods=300), 3),
                          "ok": rng.integers(0, 2, 900)})
        lo, hi = evaluation.block_bootstrap_ci(p, "ok", n_boot=300)
        self.assertLess(lo, p["ok"].mean())
        self.assertGreater(hi, p["ok"].mean())


class TestModelAndExplain(unittest.TestCase):
    def test_lr_contributions_match_log_odds(self):
        """Contributions + intercept must equal the LR member's log-odds."""
        frames = {"AAA.KA": synthetic_prices(600, 1), "BBB.KA": synthetic_prices(600, 2)}
        panel = evaluation.build_panel(frames, 1)
        m = Ensemble().fit(panel[config.FEATURES], panel["y"])
        row = panel[config.FEATURES].iloc[[-1]]
        contrib = explain.lr_contributions(m, row)
        lr = m.members["lr"].steps[-1][1]
        log_odds = contrib.sum() + lr.intercept_[0]
        p_lr = m.members["lr"].predict_proba(row)[0, 1]
        self.assertAlmostEqual(1 / (1 + np.exp(-log_odds)), p_lr, places=6)
        p = m.predict_proba(row)[0, 1]
        self.assertTrue(0 <= p <= 1)


class TestMonitoring(unittest.TestCase):
    def test_log_dedupe_and_resolution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.csv"
            df = synthetic_prices(40)
            d0 = df.index[20]
            self.assertTrue(monitoring.log_prediction("X.KA", 7, d0, df["Close"].iloc[20], 0.7, "v1", path))
            self.assertFalse(monitoring.log_prediction("X.KA", 7, d0, df["Close"].iloc[20], 0.7, "v1", path))
            log = monitoring.resolve_log({"X.KA": df}, path)
            self.assertEqual(len(log), 1)
            actual = "UP" if df["Close"].iloc[27] > df["Close"].iloc[20] else "DOWN"
            self.assertEqual(log.loc[0, "actual"], actual)
            self.assertEqual(int(log.loc[0, "correct"]), int(actual == "UP"))

    def test_psi(self):
        rng = np.random.default_rng(0)
        train = rng.normal(0, 1, 5000)
        edges = monitoring.quantile_edges(train)
        self.assertLess(monitoring.psi(edges, rng.normal(0, 1, 2000)), 0.05)
        self.assertGreater(monitoring.psi(edges, rng.normal(1.5, 1, 2000)), 0.25)


class TestPatterns(unittest.TestCase):
    def test_double_top_detected(self):
        """A clear M-shape must be found as a Double Top."""
        up = np.linspace(100, 120, 15)
        down = np.linspace(120, 108, 10)
        close = np.concatenate([up, down, np.linspace(108, 120, 10), np.linspace(120, 105, 15)])
        idx = pd.bdate_range("2024-01-01", periods=len(close))
        df = pd.DataFrame({"Open": close, "High": close * 1.002, "Low": close * 0.998,
                           "Close": close, "Volume": 1e5}, index=idx)
        names = [p["name"] for p in patterns.detect_patterns(df, window=60)]
        self.assertIn("Double Top", names)


if __name__ == "__main__":
    unittest.main()
