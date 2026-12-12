"""System tests: run the real dashboard headlessly (Streamlit AppTest) and
check every page, every stock and the main user actions.

The live price source is switched off, so the tests are fast, repeatable and
use the saved prices; predictions are logged to a temporary file, never to
the real audit log. Skipped when the trained models or saved prices are
missing (for example on GitHub, where market data is not stored).
"""

import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from psx_insight import config, data, monitoring  # noqa: E402

HAVE_DATA = ((ROOT / "artifacts" / "model_h1.joblib").exists()
             and all((config.CLEAN_DIR / f"{t}.csv").exists() for t in config.STOCKS))


def _offline(*args, **kwargs):
    raise ConnectionError("live source disabled in tests")


@unittest.skipUnless(HAVE_DATA, "needs trained models and saved prices (run scripts/run_pipeline.py)")
class TestDashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from streamlit.testing.v1 import AppTest
        cls.AppTest = AppTest
        cls.tmp = tempfile.TemporaryDirectory()
        cls.real_log, cls.real_fetch = monitoring.LOG_PATH, data.fetch_recent
        monitoring.LOG_PATH = Path(cls.tmp.name) / "log.csv"
        data.fetch_recent = _offline

    @classmethod
    def tearDownClass(cls):
        monitoring.LOG_PATH, data.fetch_recent = cls.real_log, cls.real_fetch
        cls.tmp.cleanup()

    def app(self, page: str | None = None):
        at = self.AppTest.from_file(str(ROOT / "app.py"), default_timeout=180)
        if page:
            at.query_params["page"] = page
        return at.run()

    def assertClean(self, at, where: str):
        self.assertEqual([e.value for e in at.exception], [], f"exception on {where}")
        self.assertEqual([e.value for e in at.error], [], f"error message on {where}")

    def text(self, at) -> str:
        return " ".join(str(m.value) for m in at.markdown) + " " + " ".join(str(c.value) for c in at.caption)

    def test_every_page_opens(self):
        at = self.app()
        for page in at.sidebar.radio[0].options:
            at.sidebar.radio[0].set_value(page).run()
            self.assertClean(at, page)

    def test_direct_links(self):
        import app as app_module  # noqa: F401  (same slugs as the menu)
        for slug, i in {"backtest": 5, "track": 4, "results": 6}.items():
            at = self.app(slug)
            self.assertEqual(at.sidebar.radio[0].value, at.sidebar.radio[0].options[i])
            self.assertClean(at, slug)

    def test_every_stock_gives_a_forecast(self):
        at = self.app("stock")
        for option in at.sidebar.selectbox[0].options:
            at.sidebar.selectbox[0].set_value(option).run()
            self.assertClean(at, option)
            text = self.text(at)
            self.assertIn("chance of a rise", text, option)
            self.assertIn("When the model was this confident", text, option)
            self.assertIn("Offline mode", text, option)       # saved prices are labelled

    def test_predictions_are_logged_once(self):
        at = self.app("stock")
        at.run()                                              # same stock again: no duplicate
        log = monitoring.read_log()
        self.assertEqual(len(log), len(log.drop_duplicates(["ticker", "horizon", "data_date"])))
        self.assertGreaterEqual(len(log), 2)

    def test_unknown_ticker_gets_a_clear_message(self):
        at = self.app("stock")
        at.sidebar.text_input[0].set_value("NOPE.KA").run()
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(any("Not enough data" in e.value for e in at.error))

    def test_home_button_opens_page(self):
        at = self.app()
        next(b for b in at.button if "Track record" in b.label).click().run()
        self.assertEqual(at.sidebar.radio[0].value, "🎯 Track record")
        self.assertClean(at, "track record via home")

    def test_game_counts_answers(self):
        at = self.app("game")
        next(b for b in at.button if "Higher" in b.label).click().run()
        self.assertEqual(at.session_state["game"]["played"], 1)
        next(b for b in at.button if "Next round" in b.label).click().run()
        self.assertEqual(len(at.exception), 0)

    def test_backtest_cost_slider(self):
        at = self.app("backtest")
        for cost in (0.0, 0.5):
            at.slider[0].set_value(cost).run()
            self.assertClean(at, f"backtest at {cost}%")

    def test_no_buy_or_sell_instructions(self):
        """NFR2: the app never tells the user to BUY or SELL."""
        at = self.app()
        for page in at.sidebar.radio[0].options:
            at.sidebar.radio[0].set_value(page).run()
            # The ethics section may describe the removed arrows; nothing else may use the words.
            text = re.sub(r"[^.]*BUY and SELL arrows[^.]*\.", "", self.text(at))
            self.assertIsNone(re.search(r"\b(BUY|SELL)\b", text), page)


if __name__ == "__main__":
    unittest.main()
