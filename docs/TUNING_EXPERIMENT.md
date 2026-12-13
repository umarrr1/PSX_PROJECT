# Tuning experiment: can better training make the predictions accurate?

Run on 12 December 2026 (`python scripts/tuning_experiment.py`, 34 minutes).
Raw results: `reports/tuning/`.

## Question

Can tuned models, a neural network or extra features predict PSX price
direction better than the project's current model?

## Settings kept from the main project

* The same 12 stocks and 17 features, and next-day and 7-day direction.
* Walk-forward testing with a purge gap. The data is never shuffled, and the
  decision threshold stays at 0.5.
* The same paired block bootstrap test.

## Method

1. **Split by time.** All choices were made on 2010-2019 only. Each setting
   was scored on the validation years 2016, 2017, 2018 and 2019, training on
   all earlier years each time.
2. **Candidates per horizon.** There were 42 in total:

   | Model | Settings tried |
   | --- | --- |
   | Logistic Regression | 3 strengths |
   | Random Forest | 4 tree sizes |
   | Gradient Boosting | 12 combinations (same family as XGBoost) |
   | LSTM neural network | 2 sizes; it sees the last 20 days |

   Each was tried with the 17 features alone, and with 7 market-wide features
   added: market return over 1, 5 and 20 days, market volatility, share of
   stocks rising, the stock's return against the market, and day of the week.
3. **One final test.** The chosen models were tested once, on January 2020 to
   December 2026 (about 20,000 predictions), with quarterly retraining.
   The LSTM was retrained once a year to save time.

The planned outside features (KSE-100 index, oil price, USD/PKR) could not be
used, because Yahoo Finance returned no data on 11-12 December 2026.

## Results: next trading day (2020-2026)

| Model | Accuracy | Against current model | Against simple rule |
| --- | --- | --- | --- |
| Tuned Random Forest + market features | **53.2%** | +0.7 points, p = 0.18 | +1.5 points, p = 0.01 |
| Average of the best LR, RF and Gradient Boosting | 52.9% | +0.4, p = 0.43 | +1.2, p = 0.04 |
| LSTM + market features | 52.0% | -0.5, p = 0.29 | +0.2, p = 0.79 |
| Current project model (unchanged) | 52.5% | - | +0.7, p = 0.04 |
| Repeat the last move (simple rule) | 51.8% | - | - |

* Market-wide features helped every model type during tuning: on average,
  51.4% without them and 53.7% with them (2016-2019 validation years).
* The tuned model scored 54.9% during tuning, but 53.2% on new data. I expected
  this drop, which is why I kept the final test years apart from the tuning.
* The tuned model was chosen in advance as the main comparison, so its
  p-value counts. Still, one result at p = 0.01 should be confirmed on
  future data before anyone relies on it.
* Over the full 2013-2026 period, the current model does not beat the simple
  rule. It does in 2020-2026, which suggests results vary with the period.

## Results: 7 trading days (2020-2026)

| Model | Accuracy |
| --- | --- |
| LSTM + market features | 51.5% |
| Repeat the last move | 50.8% |
| Current project model | 50.3% |
| Tuned Gradient Boosting + market features | 50.2% |

No difference is significant: every p-value is above 0.2. Tuning did not
help at seven days.

## Would it make money? (next day, 2020-2026)

| Cost per trade | Tuned model | Current model | Buy and hold |
| --- | --- | --- | --- |
| Free | +39.8% a year | +37.4% | +30.0% |
| 0.15% (assumed) | +20.2% a year | +17.4% | +30.0% |

The tuned model trades about 101 times a year per stock. It stops beating
buy-and-hold once costs exceed about 0.064% per trade. Neither difference with
buy-and-hold is significant (p = 0.16 when trading is free, p = 0.05 at 0.15%).

## Decision

The app keeps its current model (decision log, entry 24).

* The gain over the current model is not significant.
* After realistic costs, the tuned model is still worse than just holding
  the shares.
* Switching would claim an improvement the evidence does not support.

What the experiment did show is that market-wide information carries a small,
real signal for the next day, beyond a stock's own history. This is the most
promising direction for future work, together with the outside data that
could not be downloaded.
