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

At first the DOWN calls (53.7% right) looked like a good sign. Then I checked how
often prices actually rose: 48.1% of days. So any model that says DOWN a lot will
look a bit better on DOWN calls. That is why I compare every figure here with a
simple rule.

## 2. Where is it more or less accurate?

For the next day, the best stock was MEBL (54.4%) and the worst was FFC (50.2%).
Only MEBL and SYS did better than their simple rule, and in the earlier per-stock
tests MEBL was the only one still significant after correcting for testing 12 stocks.

By year, accuracy went from 48.4% (2014) to 54.1% (2024). Some years were good,
but none of the good spells lasted.

I expected the model to do worse in volatile markets. It didn't make much
difference: 51.8% on calm days, 52.3% on normal days and 51.4% on volatile days.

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
   using **2013-2019 only**.
2. It was then applied unchanged to **2020-2026**.

| Next day, 2020-2026 | Result |
| --- | --- |
| Every day | 52.6% |
| Only confident days (57.7% of days) | **53.3%** |
| Simple rule on those same days | 52.4% |
| Difference from the rule | p = 0.016, but p = 0.064 after correcting for the four such tests |

The same test at 20% coverage, and both versions at 7 days, showed no gain.

So answering only when confident was the most promising idea I found, but I
can't claim it works. The gain is about one point, and after correcting for the
four tests it could be luck. I would want to see it hold up on new data first.
For now the app just tells the user how confident the model is and how often it
was right at that level.

## 5. Everything tried to improve accuracy

| Idea | Next-day result | Verdict |
| --- | --- | --- |
| Answer only when confident | 53.3% on 58% of days vs 52.4% for the rule (p = 0.06 after correction) | Promising, not proven |
| Tuned models + market-wide features | 53.2% vs 52.5% for the current model (p = 0.18) | Small, not proven |
| LSTM neural network | 52.0% vs 52.5% | No gain |
| Predict 7 days ahead instead | 49.8% vs 51.6% for the rule | Worse |
| Shuffle days before splitting | 53.4% vs 51.8% tested correctly | A fake gain, avoided |

Things I couldn't try in this project but would try next: outside data such as
the KSE-100 index, oil prices and USD/PKR (the data source returned nothing for
these when I tried), news sentiment, and a few months of live predictions checked
against real prices.
