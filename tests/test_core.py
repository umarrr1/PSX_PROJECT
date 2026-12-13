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
from psx_insight import analytics, audit, config, data, evaluation, explain, monitoring, patterns  # noqa: E402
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
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": vol}, index=idx)


class TestFeatures(unittest.TestCase):
    def test_no_lookahead(self):
        """Changing FUTURE prices must not change PAST features."""
        df = synthetic_prices()
        a = add_indicators(df)
        changed = df.copy()
        changed.iloc[300:, :4] *= 1.5  # shock everything after day 300
        b = add_indicators(changed)
        pd.testing.assert_frame_equal(a[config.FEATURES].iloc[:300], b[config.FEATURES].iloc[:300])

    def test_target_definition(self):
        df = synthetic_prices(50)
        d = add_target(df, 7)
        t = 10
        expected = float(df["Close"].iloc[t + 7] > df["Close"].iloc[t])
        self.assertEqual(d["target_7"].iloc[t], expected)
        self.assertTrue(d["target_7"].iloc[-7:].isna().all())  # unknown future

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
        df = pd.concat([df, df.iloc[[5]]])  # duplicate date
        df.iloc[10, df.columns.get_loc("Volume")] = 0  # holiday bar
        df.iloc[12, df.columns.get_loc("High")] = 1.0  # impossible High
        df.iloc[14, df.columns.get_loc("Close")] = np.nan  # missing value
        clean, log = data.clean(df, "TEST", start="2000-01-01")
        steps = {s.step: s.rows_affected for s in log}
        self.assertEqual(steps["1. duplicate dates"], 1)
        self.assertEqual(steps["3. missing values"], 1)
        self.assertEqual(steps["4. zero-volume days"], 1)
        self.assertEqual(steps["5. impossible prices"], 1)
        self.assertEqual(len(clean), 27)
        self.assertTrue(clean.index.is_monotonic_increasing)

    def test_split_errors_are_repaired(self):
        """A 5-for-1 split, recorded inconsistently, must not look like a crash."""
        good = synthetic_prices(60)
        bad = good.copy()
        cols = ["Open", "High", "Low", "Close"]
        bad.iloc[:30, :4] *= 5  # before the split: old prices
        bad.iloc[10:13, :4] /= 5  # three days wrongly on the new basis
        fixed, n = data.repair_splits(bad)
        self.assertEqual(n, 3)
        pd.testing.assert_frame_equal(fixed[cols], good[cols])

    def test_real_moves_are_not_repaired(self):
        good = synthetic_prices(60)
        good.iloc[30:, :4] *= 0.86  # a genuine 14% fall
        fixed, n = data.repair_splits(good)
        self.assertEqual(n, 0)
        pd.testing.assert_frame_equal(fixed, good)


class TestValidation(unittest.TestCase):
    def test_walk_forward_is_purged_and_ordered(self):
        dates = pd.Series(pd.bdate_range("2015-01-01", periods=1200))
        for h in (1, 7):
            for train, test in evaluation.walk_forward_folds(dates, h, min_train=500, block=63):
                self.assertLess(train.max(), test.min())
                gap = np.searchsorted(np.array(sorted(dates)), test.min()) - np.searchsorted(
                    np.array(sorted(dates)), train.max()
                )
                self.assertGreater(gap, h)  # labels of training rows end before test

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
        p = pd.DataFrame(
            {"Date": np.repeat(pd.bdate_range("2020-01-01", periods=300), 3), "ok": rng.integers(0, 2, 900)}
        )
        lo, hi = evaluation.block_bootstrap_ci(p, "ok", n_boot=300)
        self.assertLess(lo, p["ok"].mean())
        self.assertGreater(hi, p["ok"].mean())


class TestDependenceAwareStatistics(unittest.TestCase):
    """The main conclusions rest on this test, so it is checked directly."""

    @staticmethod
    def panel(gain, seed=0, days=600, stocks=12):
        """Rows where all stocks share the same daily luck (fully dependent)."""
        luck = np.random.default_rng(seed).normal(gain, 1, days)
        dates = np.repeat(pd.bdate_range("2015-01-01", periods=days), stocks)
        return pd.DataFrame({"Date": dates, "gain": np.repeat(luck, stocks)})

    def test_false_positive_rate_is_controlled(self):
        """With NO real difference, it must rarely claim one, although rows are dependent."""
        hits = sum(
            evaluation.paired_block_test(self.panel(0, seed), "gain", n_boot=200)["p_value"] < 0.05
            for seed in range(60)
        )
        self.assertLessEqual(hits, 10)  # expect 3-5; a row-wise test would give about 35

    def test_detects_a_real_difference(self):
        self.assertLess(evaluation.paired_block_test(self.panel(0.5), "gain", n_boot=500)["p_value"], 0.05)


class TestOfflineFallback(unittest.TestCase):
    def test_saved_copy_is_used_and_labelled(self):
        """No internet must not crash the app, and must not be hidden either."""

        def broken(ticker, days):
            raise ConnectionError("no internet")

        with tempfile.TemporaryDirectory() as d:
            old, config.CLEAN_DIR = config.CLEAN_DIR, Path(d)
            try:
                synthetic_prices().to_csv(Path(d) / "OGDC.KA.csv")
                df, live = data.load_recent("OGDC.KA", 200, fetch=broken)
                self.assertFalse(live)
                self.assertGreater(len(df), 80)
                missing, live = data.load_recent("NOPE.KA", 200, fetch=broken)
                self.assertTrue(missing.empty)
            finally:
                config.CLEAN_DIR = old


class TestAnalytics(unittest.TestCase):
    """Risk and backtest figures, checked against answers worked out by hand."""

    def test_backtest_costs_by_hand(self):
        preds = pd.DataFrame(
            {
                "Date": pd.bdate_range("2020-01-01", periods=3),
                "ticker": "A",
                "fwd_ret": [0.10, -0.05, 0.02],
                "pred_model": [1, 0, 1],
                "pred_persistence": [0, 0, 0],
            }
        )
        d = analytics.backtest_daily(preds)
        # bought day 1, sold day 2, bought day 3: three trades at 1% each
        np.testing.assert_allclose(analytics.net_returns(d, "model", 0.01), [0.09, -0.01, 0.01])
        # buy and hold pays once
        np.testing.assert_allclose(analytics.net_returns(d, "buy_hold", 0.01), [0.09, -0.05, 0.02])
        # never invested: never earns, never pays
        np.testing.assert_allclose(analytics.net_returns(d, "persistence", 0.01), [0, 0, 0])

    def test_higher_cost_never_helps(self):
        rng = np.random.default_rng(1)
        dates = np.repeat(pd.bdate_range("2020-01-01", periods=200), 2)
        preds = pd.DataFrame(
            {
                "Date": dates,
                "ticker": ["A", "B"] * 200,
                "fwd_ret": rng.normal(0, 0.02, 400),
                "pred_model": rng.integers(0, 2, 400),
                "pred_persistence": rng.integers(0, 2, 400),
            }
        )
        d = analytics.backtest_daily(preds)
        totals = [analytics.performance(analytics.net_returns(d, "model", c))["total"] for c in (0, 0.001, 0.005)]
        self.assertGreater(totals[0], totals[1])
        self.assertGreater(totals[1], totals[2])

    def test_drawdown_counts_a_fall_on_the_first_day(self):
        r = pd.Series([-0.5, 0.5], index=pd.bdate_range("2020-01-01", periods=2))
        self.assertAlmostEqual(analytics.performance(r)["max_drawdown"], -0.5)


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
        df = pd.DataFrame(
            {"Open": close, "High": close * 1.002, "Low": close * 0.998, "Close": close, "Volume": 1e5},
            index=idx,
        )
        names = [p["name"] for p in patterns.detect_patterns(df, window=60)]
        self.assertIn("Double Top", names)


class TestTuningExperiment(unittest.TestCase):
    """scripts/tuning_experiment.py: market features and the tuning split."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
        import tuning_experiment

        cls.te = tuning_experiment

    def _panel(self, shock=False):
        frames = {}
        for i, t in enumerate(["AAA", "BBB", "CCC"]):
            df = synthetic_prices(n=500, seed=i)
            if shock:
                df.iloc[400:, :4] *= 1.5
            frames[t] = df
        return self.te.add_market_features(evaluation.build_panel(frames, 1))

    def test_market_features_do_not_look_ahead(self):
        a, b = self._panel(), self._panel(shock=True)
        cut = a["Date"].sort_values().unique()[300]
        cols = self.te.MARKET_FEATURES
        pd.testing.assert_frame_equal(
            a.loc[a["Date"] < cut, cols].reset_index(drop=True),
            b.loc[b["Date"] < cut, cols].reset_index(drop=True),
        )

    def test_tuning_never_sees_final_test_period(self):
        dates = pd.Series(pd.bdate_range("2010-01-01", "2024-12-31"))
        for h in (1, 7):
            for _, train, val in self.te.dev_folds(dates[dates <= self.te.DEV_END], h):
                self.assertLessEqual(pd.Timestamp(val.max()), self.te.DEV_END)
                self.assertLess(train.max(), val.min())
            for train, test in self.te.final_folds(dates, h):
                self.assertGreater(pd.Timestamp(test.min()), self.te.DEV_END)
                gap = np.searchsorted(np.array(sorted(dates)), test.min()) - np.searchsorted(
                    np.array(sorted(dates)), train.max()
                )
                self.assertGreater(gap, h)


class TestPredictionAudit(unittest.TestCase):
    """psx_insight/audit.py: counts checked by hand on a tiny table."""

    def _preds(self):
        # 8 days x 1 stock. Model right on days 0,1,2,4,6; rule right on 0,3,5,6.
        y = [1, 0, 1, 1, 0, 0, 1, 0]
        model = [1, 0, 1, 0, 0, 1, 1, 1]
        rule = [1, 1, 0, 1, 1, 0, 1, 1]
        p_up = [0.60, 0.45, 0.52, 0.49, 0.30, 0.51, 0.70, 0.55]
        return pd.DataFrame(
            {
                "Date": pd.bdate_range("2019-12-25", periods=8),
                "ticker": "A.KA",
                "sector": "X",
                "y": y,
                "pred_model": model,
                "pred_persistence": rule,
                "p_up": p_up,
            }
        )

    def test_summary_by_hand(self):
        s = audit.summary(audit.prepare(self._preds(), 1))
        self.assertEqual(s["n"], 8)
        self.assertAlmostEqual(s["accuracy"], 5 / 8)
        self.assertAlmostEqual(s["rule_accuracy"], 4 / 8)
        self.assertEqual(s["up_calls"], 5)  # days 0,2,5,6,7
        self.assertAlmostEqual(s["up_right"], 3 / 5)  # 0,2,6
        self.assertAlmostEqual(s["down_right"], 2 / 3)

    def test_confidence_groups_cover_every_prediction(self):
        p = audit.prepare(self._preds(), 1)
        t = audit.confidence_table(p, bins=4)
        self.assertEqual(t["n"].sum(), len(p))
        self.assertTrue((t["conf_min"].diff().dropna() >= 0).all())
        self.assertAlmostEqual(audit.coverage_curve(p, (1.0,))["model"].iloc[0], 5 / 8)

    def test_fair_cutoff_ignores_later_days(self):
        """The cut-off must come only from days before the split."""
        p = audit.prepare(self._preds(), 1)
        a = audit.fair_selective_test(p, split="2020-01-01", coverage=0.5)
        later = p["Date"] >= "2020-01-01"
        q = p.copy()
        q.loc[later, "confidence"] = 0.49  # change only later days
        b = audit.fair_selective_test(q, split="2020-01-01", coverage=0.5)
        self.assertEqual(a["cutoff"], b["cutoff"])


if __name__ == "__main__":
    unittest.main()
