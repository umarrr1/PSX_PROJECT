# PSX Insight: the whole project, explained simply

This is one file to learn your project from start to end: what it does, how every part works, why the result came out the way it did, what was tried to improve it, and how it can be better in future. Read it top to bottom once, then use the questions at the end to test yourself.

**Project title:** PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange

Final version: **2.5.3** (saved on GitHub with the label `v2.5.3`). Main result: the **next-day forecast**.

## 1. The project in one minute

PSX Insight looks at the past prices of 12 Pakistan Stock Exchange (PSX) shares and predicts one thing: **will the price be higher after 1 trading day, and after 7 trading days?** The answer is a chance, for example "48.5% chance of a rise".

The main work was not making the prediction. It was **testing it properly**, to see if it can be trusted. The answer: the model is right about **52%** of the time for the next day. A very simple rule ("repeat yesterday's move") is right about as often. So past prices alone give only a tiny signal.

A web app (dashboard) shows each prediction together with how accurate it was in testing, so a user is never misled.

## 2. The data

* **Source:** Yahoo Finance, downloaded with the free Python library `yfinance`.
* **What:** daily Open, High, Low, Close and Volume for each share.
* **Period:** 2010 to December 2026. Before 2010 was left out because in 2008 the PSX froze prices (a "floor price"), so that data is not normal trading.
* **No personal data at all.** Only public company prices.
* Each download is saved unchanged with its date, library version and a SHA-256 fingerprint, so anyone can check it was not edited.
* The raw data is **not** put on GitHub, because Yahoo's terms don't allow sharing it. Anyone can download it again with one command.

The 12 shares (5 sectors):

| Sector | Shares |
| --- | --- |
| Energy | OGDC (Oil & Gas Development), PPL (Pakistan Petroleum), MARI (Mari Petroleum), PSO (Pakistan State Oil) |
| Banking | HBL (Habib Bank), UBL (United Bank), MCB (MCB Bank), MEBL (Meezan Bank) |
| Cement | LUCK (Lucky Cement), DGKC (D.G. Khan Cement) |
| Fertilizer | FFC (Fauji Fertilizer) |
| Technology | SYS (Systems Limited) |

## 3. Cleaning the data (7 rules)

Every rule is written down, and every row it changes is counted in `reports/cleaning_log.csv`.

| Rule | What it does |
| --- | --- |
| 1. Duplicate dates | Remove a date that appears twice |
| 2. Before 2010 | Remove, because of the 2008 price freeze |
| 3. Missing values | Remove rows with an empty price or volume |
| 4. Zero-volume days | Remove. These are holidays where Yahoo just repeated the last price |
| 5. Impossible prices | Remove prices of zero or less, or a High below the Low |
| 6. Share-split errors | **Repair.** Around share splits, Yahoo mixed old and new prices, creating fake jumps of up to +396%. 15 were fixed |
| 7. Big daily moves (over 15%) | **Flag but keep.** Some are real events, and deleting real data would be dishonest |

How the split errors were found: an early backtest showed an impossible profit. Checking it led to the fake jumps.

## 4. The 17 inputs (features)

The model does not see the price itself. It sees 17 numbers worked out from **past** prices only. They are all ratios or percentages, so one model works for a cheap share and an expensive share alike.

| Group | Inputs | In simple words |
| --- | --- | --- |
| Returns | 1-day, 5-day, 10-day, 20-day return | How much the price went up or down recently |
| Volatility | 20-day volatility, ATR / price | How jumpy the price has been |
| Momentum | RSI (14), Stochastic %K and %D | Has it gone up "too much" or down "too much" lately? (0 to 100 scales) |
| Trend | MACD / price, MACD histogram / price, SMA 10/20 cross | Is a short-term trend getting stronger or weaker? |
| Position | Price vs 20-day average, price vs 50-day average, Bollinger position, Bollinger width | Is today's price high or low compared with its recent average? |
| Volume | Volume vs 20-day average | Are more people trading than usual? |

A test checks that changing future prices never changes these inputs. So the model can never "see the future".

## 5. What exactly is predicted

For each share and each day: **1** if the closing price after h trading days is higher than today's close, otherwise **0**. This is done for h = 1 (next day) and h = 7 (seven trading days).

Earlier versions also had 30-day and 90-day forecasts. They were removed: the 90-day model was worse than a simple rule, and long periods give too few separate tests to trust.

## 6. The models

Three models each give a probability of a rise. Their **weighted average** is the final answer (this is called an ensemble or soft voting):

| Model | Weight | How it works, simply | Settings |
| --- | --- | --- | --- |
| Logistic Regression | 20% | Gives each input a weight, adds them up, and turns the total into a probability. Easy to explain: you can see exactly what each input added. | C = 0.1 (strong regularisation, avoids overfitting), inputs standardised first |
| Random Forest | 40% | Builds 300 decision trees, each on a random part of the data, and lets them vote. Can find patterns that are not straight lines. | 300 trees, max depth 6, at least 50 rows per leaf |
| Gradient Boosting | 40% | Builds small trees one after another; each new tree fixes the mistakes of the ones before. | 200 rounds, depth 3, learning rate 0.05 |

* All three use "balanced" class weights, so they don't just always guess the more common answer.
* **Decision rule:** if the final probability is 0.5 or more, the model "leans UP", otherwise "leans DOWN". The 0.5 was fixed in advance, never tuned on test data.
* The trees are kept small on purpose, because stock data is very noisy and big trees would memorise noise.
* An **LSTM** neural network was used in the first version. It was dropped: it did not beat the simple rule and its predictions could not be explained to a user.

## 7. How it was tested

**Walk-forward validation** (the most important idea):

* Train on all days before a quarter (at least the first 3 years), then test on the next quarter (63 trading days).
* Move forward one quarter and repeat, until 2026.
* So every test prediction was made by a model that had never seen that day, exactly like real life.
* **Purge gap:** a 7-day label looks 7 days ahead. So the last 7 days before each test block are removed from training, so no test price leaks into training.

**Simple rules to beat (baselines),** scored on exactly the same days:

* **Majority:** always guess whichever was more common in training.
* **Persistence:** repeat the last move (if it went up, guess up).
* **Always UP.**

**Statistics:**

* **95% confidence interval** for accuracy, with a **block bootstrap**: resampling whole blocks of days, because nearby days and the 12 shares are related.
* **Paired block bootstrap test** (2,000 resamples, 60-day blocks) to see if the model really beats the best rule. Gives a **p-value**. Below 0.05 = significant.
* **Benjamini-Hochberg correction** when testing 12 shares separately, so one lucky share is not believed too easily.
* McNemar's test was tried first but replaced: it assumes every prediction is independent, which is not true here, and it gave a falsely confident result.

**The leakage experiment:** the same model was tested the wrong ways on purpose: random 80/20 split, and threshold tuned on test data. This measures how much these common mistakes inflate accuracy.

## 8. The results

| Question | Answer |
| --- | --- |
| Next-day accuracy | **51.8%** (95% CI 51.2-52.5%) on 39,174 predictions. Simple rule (repeat last move): 52.3%. Difference not significant (p = 0.22) |
| 7-day accuracy | **49.8%** on 39,102 predictions. Simple rule (majority): 51.6% (p = 0.20) |
| Better than a coin flip? | Next day: yes, +1.8 points (p < 0.001). 7 days: no |
| Testing mistakes | A random split adds +1.7 points (next day) and +3.3 points (7 days) of fake accuracy |
| Which shares? | Only MEBL beat its rule (next day), 1 of 24 checks, could be luck. No sector was clearly easier |
| Which inputs mattered most? | Price vs 20-day average, volume vs average, and the latest 1-day return. They differ a lot from share to share |
| Would it make money? | It trades about 94 times a year per share. At 0.15% cost per trade: about 10% a year, vs 23% for just holding the shares |
| More accurate when sure? | Most confident fifth: 53.4%. Least confident fifth: 50.4%. A fair test on 2020-2026 was promising but could still be luck (p = 0.064 after correction) |
| Tuning (42 settings, LSTM, market-wide inputs) | Best: 53.2% on 2020-2026, vs 52.5% for the current model. Small, not proven (p = 0.18), so the model was kept |
| 1-week forecast (extra test) | 50.3% vs 51.0% for the simple rule (p = 0.62). Trading weekly earned 8.7% a year after costs, vs 23.3% for holding. Not better, so the model was kept |

**Which forecast is best?** The **next-day** forecast. It has the highest accuracy (51.8%) and is the only one shown to be better than a coin flip. The 7-day forecast stays in the app as a second view.

**The first version said 56.3%.** It was tested on 1 share and only 206 days (true value could be 49-63%), the threshold was picked using test data, two forecasts were worse than a simple rule, and there was a units mistake (a percentage multiplied by 100 twice). All four were fixed.

## 9. Why the result is about 52%: the reasoning

This is the most important part to understand for the viva. The low accuracy is not a bug. There are clear reasons for it.

**1. Prices already contain public information.** This is the *efficient market hypothesis* (Fama, 1970). Thousands of traders look at the same prices. If a pattern in past prices made easy money, they would trade on it until it stopped working. So past prices can only give a very small edge.

**2. Everyone uses the same indicators.** RSI, MACD and moving averages are in every trading app. Any signal they give is known to everyone, so it gets "used up" quickly. Lo (2004) calls this the *adaptive markets* view: patterns appear, people use them, and they fade.

**3. Daily moves are mostly noise.** A share moves up or down by about 1% to 2% on a normal day, mostly for random reasons such as one big buyer or seller. The real signal is much smaller than this noise, so even a good model is right only a little more than half the time.

**4. The model cannot see what really moves PSX prices.** The PSX reacts strongly to news: IMF talks, State Bank interest-rate decisions, the dollar rate, oil prices, politics and company results. The 17 inputs come only from past prices and volume, so the model is blind to all of this.

**5. The market changes over time.** The PSX behaved very differently in 2017 (a big fall), in 2020 (COVID), in 2022 and 2023 (economic crisis and IMF programme) and in 2024 and 2025 (a big rise). A pattern learned in one period may not work in the next. That is why the model beat the rule in only 5 of 14 years.

**6. Why the simple "repeat the last move" rule does well.** News spreads slowly, so a share that rose today is slightly more likely to rise tomorrow (momentum). The model mostly learned this same effect, so it ends up about equal to the rule, not better.

**7. Why 7 days and 1 week are worse than 1 day.** Over a longer period more news arrives, and the past price pattern matters less. There are also fewer separate periods to test on, so the results are less certain.

**8. Why other studies report 80% or more.** Usually because of testing mistakes, mainly a random split that lets the model see the future. My leakage experiment showed that a random split adds fake accuracy (+1.7 points next day, +3.3 points at 7 days) to the very same model.

**In one sentence:** past prices of PSX shares contain only a tiny, unstable signal, and a fair test shows that honestly.

## 10. Everything tried to make it better

| Idea | What was done | Result | Kept? |
|---|---|---|---|
| Deep learning (LSTM) | Trained and tested the same way | Worse than the current model | No |
| Tuning | 42 settings per forecast, chosen on 2010-2019, tested once on 2020-2026 | +0.7 points, could be luck (p = 0.18) | No |
| Market-wide inputs | 7 inputs: market return, share of stocks rising, the stock against the market, and others | A small real signal in tuning, but on new data the best model gained only +0.7 points (not proven) | No, but the most promising direction |
| Answer only when confident | Cut-off chosen on 2013-2019, used on 2020-2026 | 53.3% vs 52.4%, not proven (p = 0.064) | Shown in the app as a record only |
| 1-week forecast | Same data, models and test, 5 trading days | 50.3% vs 51.0%, worse; less money than holding | No |
| More shares | From 1 share to 12 in 5 sectors | Results are more reliable, not higher | Yes |

All of these are in the decision log (26 entries). The rule I followed: change the model only if the test shows a real improvement. None did, so the original model stayed.

## 11. How it can be better in future

The model itself has gone as far as past prices allow. Real improvement needs **new information** or a **different question**.

**A. Add new information (most likely to help)**

| New input | Why it could help | Where to get it |
|---|---|---|
| USD/PKR exchange rate | Affects banks, oil companies and importers | State Bank of Pakistan website |
| Oil prices | Energy shares (OGDC, PPL, MARI, PSO) depend on them | Public oil price data |
| State Bank policy rate | Interest rates move the whole market, especially banks | State Bank announcements |
| KSE-100 index | The direction of the whole market | PSX data portal |
| News headlines | Big news moves prices more than any indicator | News websites, turned into a positive or negative score (only where the site's terms allow it) |
| Company results | Profit announcements cause big moves | PSX company announcements |

**B. Ask an easier question**

* **Predict risk instead of direction.** How much a price will move (volatility) is much easier to predict than whether it goes up or down. The app's price range is already right about 72% of the time.
* **Predict big moves only,** for example "will it move more than 3%?", which matters more to an investor than a tiny move.

**C. Make the test even stronger**

* Check the saved live predictions after a few months, to see if real-life accuracy matches the tested accuracy.
* Add companies that left the PSX (delisted), so the data is not only "survivors".
* Use real broker fees instead of an assumed 0.15%.
* Retrain every quarter, as the monitoring plan says.

**D. Keep the same professional rules.** Every new idea must be tested with walk-forward testing against the simple rules, written in the decision log, and kept only if it really helps.

## 12. What I will do next

| When | What |
|---|---|
| Before the deadline (27 December 2026) | Print the report, practise the slides and demo, record the video if asked, submit |
| In the presentation and viva | Explain the result honestly, show the live app, answer with the reasons in section 9 |
| After the course: first month | Add the USD/PKR rate and the State Bank policy rate, then test them the same fair way |
| After that: about 3 months | Check how the live predictions did against real prices; try predicting risk (volatility) |
| Later | Add news headlines and company results; add more shares, including delisted ones |

## 13. Weekly progress

| Week | Step | What I did |
|---|---|---|
| 1 | Plan | Chose the topic, wrote the proposal, picked the data source |
| 2 | Collect | Downloaded daily prices of PSX companies |
| 3 | Clean | Cleaned the data and recorded every change |
| 4 | Explore | Made technical indicators and model inputs |
| 5 | Explore | Wrote research questions, studied sectors and years |
| 6 | Model | Set up simple rules and fair (walk-forward) testing |
| 7 | Model | Trained three models and combined them |
| 8 | Deploy | First dashboard (mid-term demo) |
| 9 | Model | Checked the testing for mistakes (data leakage) |
| 10 | Communicate | Made each prediction explainable |
| 11 | Deploy | Better dashboard, model card |
| 12 | Deploy | Monitoring, prediction logging, 34 automated tests |
| 13 | Model | Final evaluation and statistical tests |
| 14 | Communicate | Final report, slides and presentation |

The full weekly report is in `docs/WEEKLY_REPORT.md`.

## 14. How predictions are explained

* **For the whole model:** permutation importance. Shuffle one input and see how much worse the model gets. The bigger the drop, the more that input matters.
* **For each prediction in the app:** the exact contribution of each input to the Logistic Regression part (weight x value). This equals the SHAP value for this kind of model. The app shows it as green bars (push towards UP) and red bars (push towards DOWN), plus each of the three models' votes.

## 15. The dashboard (app)

Built with Streamlit. Start it with `Start_PSX_Insight.bat`, then it opens at http://localhost:8501.

**Live data:** every time you open a stock, the app downloads the newest prices from Yahoo Finance (kept for 15 minutes, or press **Refresh live prices** in the sidebar). A green "Live" message shows the download time and the latest trading day. The forecast is made from these new prices; the trained model itself stays fixed, so its tested accuracy still applies. Yahoo's PSX prices can be 1 to 3 trading days behind the exchange. If there is no internet, it uses saved prices and says so.

| Page | What it does |
| --- | --- |
| Home | Shows the headline results first |
| Stock analysis | Pick a share: chance of a rise for 1 and 7 days, typical price range, confidence record, the share's own track record, why the model leans that way, charts, PDF and CSV download |
| Market overview | All 12 shares on one screen |
| Compare and risk | Growth, volatility, largest fall, value at risk, correlation |
| Track record | How often every tested prediction was right, by time, share, year and confidence |
| Backtest | Would following it have made money? Trading-cost slider |
| Results and method | Model results, tuning experiment, professional practice |
| Can you beat it? | A guessing game against the model on real past prices |
| Learn | Quiz and glossary |

Safety features in the app:

* Never says BUY or SELL (a test checks this).
* A forecast card is **grey with an orange badge** when the model has not beaten the simple rule.
* Every prediction is saved in `logs/prediction_log.csv` and later checked against the real price.
* **Drift check (PSI):** compares recent inputs with the training data. Below 0.10 = stable, 0.10-0.25 = some change, above 0.25 = big change (time to retrain).

## 16. Where things are in the code

| File or folder | What it does |
| --- | --- |
| `psx_insight/config.py` | All fixed settings: shares, dates, inputs, model weights, threshold |
| `psx_insight/data.py` | Download, save with fingerprint, the 7 cleaning rules |
| `psx_insight/features.py` | The 17 inputs and the up/down target |
| `psx_insight/models.py` | The three models and the weighted vote |
| `psx_insight/evaluation.py` | Walk-forward testing, baselines, bootstrap, p-values |
| `psx_insight/explain.py` | Permutation importance and per-prediction explanations |
| `psx_insight/monitoring.py` | Prediction log and drift (PSI) |
| `psx_insight/analytics.py` | Backtest, risk numbers for the app |
| `psx_insight/audit.py` | The check of every past prediction (track record) |
| `psx_insight/patterns.py` | Chart patterns, labelled as textbook figures, not PSX results |
| `scripts/run_pipeline.py` | One command that does everything: download, clean, test, train, save |
| `scripts/tuning_experiment.py`, `scripts/week_experiment.py` | The tuning and 1-week experiments |
| `app.py`, `dashboard_pages.py`, `ui.py` | The dashboard |
| `tests/` | 34 automated tests |
| `artifacts/` | The saved trained models |
| `reports/` | Result tables and figures |
| `docs/` | All documents (model card, decision log, ethics checklist, etc.) |

## 17. Tools used

Python 3.11, pandas and NumPy (data), yfinance (download), scikit-learn (models), SciPy (statistics), Matplotlib (report figures), Plotly (app charts), Streamlit (app), joblib (saving models), TensorFlow (LSTM, tuning experiment only), Git and GitHub (versions), GitHub Actions (runs the tests on every push), ruff (code style). AI help: Claude was used to help with the code and documents, and the report says so.

## 18. Professional practice in one table

| Course idea | In this project |
| --- | --- |
| Six-step process (collect, clean, explore, model, deploy, communicate) | Each step has a written responsibility and kept evidence |
| Competence | Only methods I can explain; LSTM dropped |
| Privacy and law (PECA 2016) | Public data only, no personal data, no bypassing limits |
| Intellectual property | Sources cited (27), MIT licence, Yahoo data not republished |
| No confirmation bias | Questions and hypotheses fixed before testing, all results reported |
| Ethical dilemma | BUY/SELL arrows removed: no evidence, people could lose money |
| Truthful communication | Every forecast shown with its tested accuracy and the simple rule |
| Accountability | Versioned models, prediction log, decision log (26 entries), monitoring plan |
| Software process | Requirements, design, 34 tests, monitoring and retraining plan |
| Mars Climate Orbiter | My own units mistake in version 1, found and fixed |

## 19. Test yourself (say the answer out loud)

**What does your project predict?**
Whether a PSX share will close higher after 1 and after 7 trading days.

**Which models, and why three?**
Logistic Regression (explainable), Random Forest and Gradient Boosting (catch curved patterns). Weighted 20/40/40. Together they are more stable than one alone.

**What is walk-forward validation, and why use it?**
Train on the past, test on the next quarter, move forward. It stops the model from seeing the future, like real life.

**What is data leakage?**
When information from the future gets into training, so the test score is too high. A random split did this: +3.3 fake points at 7 days.

**What is a baseline, and which did you use?**
A simple rule the model must beat. Majority class, repeat the last move, and always UP.

**Your accuracy is only 52%. Is that a failure?**
No. The question was whether it can be trusted. Theory (efficient markets) says it should be low, and testing properly showed that. Hiding it would be the real failure.

**What is a p-value?**
How likely a difference this big is by luck. Below 0.05 we call it significant. Mine was 0.22, so no real difference from the simple rule.

**Why a block bootstrap?**
Nearby days and the 12 shares are related, so normal tests are too confident. Block bootstrap keeps related days together.

**How do you explain a prediction?**
Each input's contribution to the Logistic Regression part, shown as green and red bars in the app.

**Would it make money?**
No. After trading costs it earned about 10% a year, while just holding earned 23%.

**What is the ethical dilemma in your project?**
The BUY/SELL arrows. They looked good but had no evidence, and someone could lose money. I removed them.

**Which forecast is best, and why?**
The next day: 51.8%, and the only one better than a coin flip. Longer forecasts are hit by more news, and have fewer separate periods to test.

**Why didn't you predict weekly?**
I tested it: 50.3%, not better than the simple rule, and it earned less than just holding the shares. So I kept my model and wrote it in the decision log.

**Why is the model about equal to the simple rule?**
News spreads slowly, so a share that rose today is a bit more likely to rise tomorrow. The model learned mostly this same effect, so it adds nothing extra.

**Why did other studies get 80% or more?**
Usually a random split, which lets the model see the future. My test showed the same model gains fake points that way.

**How could it be improved?**
Add new information: the dollar rate, oil prices, State Bank interest rates, the KSE-100 index and news. Or predict risk (how much a price will move), which is easier than direction. Every new idea would be tested the same fair way.

**What will you do next?**
Add the dollar rate and interest rate first, check the live predictions after a few months, then try news and risk prediction.
