# Prediction audit: how often was every prediction right?

Run on 12 December 2026 (`python scripts/prediction_audit.py`). Tables are in
`reports/audit/`, and the dashboard shows them on the **Track record** page.

Every prediction below was made by a model that had never seen that day. These
are the walk-forward predictions from 2013 to 2026, for 12 stocks.

## 1. Overall

| | Next trading day | 7 trading days |
| --- | --- | --- |
| Predictions tested | 39,174 | 39,102 |
| Model right | **51.8%** | **49.8%** |
| Simple rule right | 52.3% (repeat the last move) | 51.6% (most common direction) |
| When it said UP | right 50.0% of 19,612 | right 51.5% of 18,282 |
| When it said DOWN | right 53.7% of 19,562 | right 48.3% of 20,820 |
| Days the price actually rose | 48.1% | 51.6% |

Next-day DOWN calls are right more often mainly because prices fell slightly
more often than they rose. This is the base rate, not skill, so every figure is
compared with a simple rule.

## 2. Where is it more or less accurate?

* **By stock (next day).** Results range from 50.2% (FFC) to 54.4% (MEBL).
  Only MEBL and SYS are ahead of their simple rule. Earlier tests found MEBL is
  the only stock whose gain survives a correction for testing 12 stocks.
* **By year.** Results range from 48.4% (2014) to 54.1% (2024). No period stays
  ahead of the simple rule for long.
* **By market volatility.** Results are about the same on calm, normal and
  volatile days (51.8%, 52.3%, 51.4%).

## 3. Is it right more often when it is more confident?

The next-day predictions were split into five equal groups by how far the
probability was from 50%:

| Confidence group | 1 (lowest) | 2 | 3 | 4 | 5 (highest) |
| --- | --- | --- | --- | --- | --- |
| Model right | 50.4% | 51.8% | 51.4% | 52.3% | **53.4%** |
| Simple rule right | 51.4% | 52.0% | 52.2% | 53.3% | 52.8% |

The model is right more often when it is more confident. This means its
probabilities carry some information. The dashboard uses this table: each
forecast card says how often the model was right when it was as confident as
it is today.

At 7 days the groups range only from 49.2% to 50.3%. Confidence does not help.

## 4. Can it be made more accurate? A fair test

Choosing a cut-off on the same data it is tested on would flatter the result.
So:

1. The cut-off that keeps the most confident half of predictions was chosen
   using **2013–2019 only**.
2. It was then applied unchanged to **2020–2026**.

| Next day, 2020–2026 | Result |
| --- | --- |
| Every day | 52.6% |
| Only confident days (57.7% of days) | **53.3%** |
| Simple rule on those same days | 52.4% |
| Difference from the rule | p = 0.016, but p = 0.064 after correcting for the four such tests |

The same test at 20% coverage, and both versions at 7 days, showed no gain.

**Conclusion:** answering only when confident is the most promising way found
to improve accuracy, but it is **not proven**. It is about one point, and it does
not survive the correction for multiple tests. It would need to be confirmed on
new data before anyone relies on it.

## 5. Everything tried to improve accuracy

| Idea | Next-day result | Verdict |
| --- | --- | --- |
| Answer only when confident | 53.3% on 58% of days vs 52.4% for the rule (p = 0.06 after correction) | Promising, not proven |
| Tuned models + market-wide features | 53.2% vs 52.5% for the current model (p = 0.18) | Small, not proven |
| LSTM neural network | 52.0% vs 52.5% | No gain |
| Predict 7 days ahead instead | 49.8% vs 51.6% for the rule | Worse |
| Shuffle days before splitting | 53.4% vs 51.8% tested correctly | A fake gain, avoided |

The next steps that could help were not possible in this project: outside data
(KSE-100, oil, USD/PKR; the source returned nothing), news sentiment, and one
quarter of live predictions checked against real prices.
