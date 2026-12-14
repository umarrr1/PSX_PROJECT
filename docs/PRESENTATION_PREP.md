# Presentation prep: PSX Insight

Read this the night before. It covers five things: what the project is, how the working app runs, what to say on each slide, what tools were used and how, and where the course's professional practices come in. The viva guide has more practice questions.

## 1. The project in plain words

**One line.** PSX Insight predicts whether a Pakistan Stock Exchange share will close higher after 1 trading day and after 7 trading days, and shows how often those predictions were right in testing.

**The 30-second version (learn this one).**

> My project predicts whether a PSX share will go up after one day or seven days. I tested it on 12 stocks and over 39,000 predictions, always on days the model had never seen. It was right 52% of the time for one day and 50% for seven. A one-line rule, repeating yesterday's move, does about as well. I also showed that testing the wrong way would have made it look much better than it is.

**The story behind it.** My first version (August) said 56% accuracy on one stock, OGDC. I wanted to know if that was real. When I checked, it had been tested on only 206 rows, the threshold was picked using the test data, and there was a units mistake. So the final project became: build it properly, test it properly, and show the user the real track record.

**Key numbers.**

| What | Number |
| --- | --- |
| Stocks | 12 KSE-100 stocks in 5 sectors (energy, banking, cement, fertilizer, technology) |
| Data | Daily prices, 2010 to December 2026, from Yahoo Finance |
| Tested predictions | 39,174 for next day, 39,102 for 7 days |
| Next-day accuracy | 51.8% (simple rule 52.3%, difference not significant, p = 0.22) |
| 7-day accuracy | 49.8% (simple rule 51.6%, p = 0.20) |
| Better than a coin flip? | Next day yes (+1.8 points), 7 days no |
| False gain from a random split | +1.7 points (1 day), +3.3 points (7 days) |
| Backtest at 0.15% per trade | Model about 10% a year, just holding 23% |
| Most confident fifth of predictions | right 53.4% (least confident fifth 50.4%) |
| Inputs / models / tests | 17 features, 3 models combined, 34 automated tests |

## 2. How the working project runs

There are two parts. A pipeline does all the heavy work once. The dashboard only reads its results.

**Part 1: the pipeline** (`python scripts/run_pipeline.py`, about 10 to 20 minutes)

* **Download:** daily prices for 12 stocks from Yahoo Finance. Each raw file is saved unchanged, with its download time and a SHA-256 fingerprint, so I can prove it was not edited.
* **Clean:** 7 written rules, and every row they touch is counted in `reports/cleaning_log.csv`. For example, holidays where the price repeats with zero volume are removed, and 15 share-split errors (fake jumps of up to +396%) are repaired.
* **Features:** 17 inputs worked out from past prices only, such as returns over 1, 5, 10 and 20 days, RSI, MACD, Bollinger position, volatility, and volume against its average.
* **Test:** walk-forward. Train on all days before a quarter, test on that quarter, move forward, repeat. Compare with three simple rules on the same days.
* **Train and save:** the final models go into `artifacts/`, with a version number.

**Part 2: the dashboard** (`Start_PSX_Insight.bat`, opens http://localhost:8501)

| Page | What it shows |
| --- | --- |
| Home | Headline results first, before any prediction |
| Stock analysis | For one stock: chance of a rise for 1 and 7 days, a typical price range, how confident the model is and how often it was right at that confidence, the stock's own track record, why the model leans that way, charts, PDF and CSV download |
| Market overview | All 12 stocks on one screen |
| Compare and risk | Growth, volatility, largest fall, value at risk, correlation |
| Track record | How often every tested prediction was right, by time, stock, year and confidence |
| Backtest | Would following the model have made money? Slider for trading cost |
| Results and method | Model results, tuning experiment, professional practice table |
| Can you beat it? | A guessing game against the model on real past prices |
| Learn | Quiz and glossary |

Every prediction is also written to `logs/prediction_log.csv`, and checked later against the real price. The app compares recent data with the training data to warn if the market has changed (drift).

**The 90-second demo** (on slide 12)

* Before class: double-click `Start_PSX_Insight.bat`, open Stock analysis once, and leave it open. With no internet it uses saved prices up to 4 Dec 2026 and says so on screen. That is expected.
* **Home:** "These are my results, shown before any prediction."
* **Stock analysis, OGDC:** "It gives a chance of a rise, never buy or sell. The card is grey and has an orange badge because the model has not beaten the simple rule. Here it says how often it was right when it was this confident."
* **Why tab:** "Green bars push towards up, red towards down."
* **Track record tab:** "Its past predictions on this stock, green right, red wrong."
* **Backtest:** drag the cost slider to 0.15%. "Once trading costs money, the gain disappears."
* If there is time, let the class guess one round of **Can you beat it?**
* If the app fails, don't fix it in front of the class. Go back to the slides and talk over slide 12.

## 3a. Short version: 9 slides, about 6 minutes (use this one)

File: `report/PSX_Insight_Presentation_Short.pptx`. It follows the same order as the full deck, with each pair of slides merged. Slides 10 and 11 are backups, only if asked. If the teacher gives you even less time, skip the live demo and talk over slide 8 for 20 seconds.

| Slide | Say this (in your own words) | Time |
| --- | --- | --- |
| 1 Title | Salaam, I am Umar Qasim. My project is PSX Insight. It predicts if a PSX share will go up after one day and after seven days. My first version said 56%. In this project I checked if that number was real. | 0:20 |
| 2 The problem and my questions | Many projects make these mistakes: one stock, future days mixed into training, no simple rule, only showing profit. So I asked four questions and fixed them before testing. 12 stocks, 5 sectors, 2010 to 2026. | 0:40 |
| 3 How I built and tested it | Five steps: collect public prices, clean with 7 written rules, 3 simple models vote, test only on unseen days, show the real accuracy. Walk-forward: train on the past, test on the next 3 months, move forward. Always compare with "repeat yesterday's move". | 0:45 |
| 4 Results: accuracy | Next day 51.8%, simple rule 52.3%. Seven days 49.8%, like a coin flip. So no better than a simple rule. Testing the wrong way gives about 3 fake points. How you test matters more than the model. | 0:50 |
| 5 Results: stocks and money | Only one stock, MEBL, beat the rule: 1 of 24, could be luck. No sector was easier. After trading costs: 10% a year vs 23% for just holding. | 0:40 |
| 6 I checked my first version | Four problems: 1 stock and 206 days, threshold from test data, two forecasts worse than a rule, a units mistake like the Mars Climate Orbiter. All fixed and written in my decision log. | 0:35 |
| 7 Professional practices | Competence, privacy and law, intellectual property, software process with 34 tests. The ethical dilemma: I removed the BUY/SELL arrows because people could lose money. Every forecast shows its real accuracy. | 0:45 |
| 8 Live demo | Switch to the app: OGDC, "chance of a rise, never buy or sell", the grey card, the Why tab, then the Backtest cost slider. Back to slides. | 1:00 |
| 9 Conclusion | 52% is not better than a simple rule. Testing wrongly makes a model look better. Showing the real number is the professional choice. Thank you, any questions? | 0:20 |

Total: about 6 minutes. The same words, in simple sentences, are in the speaker notes under each slide.

## 3b. Full version (10 minutes, only if you get the time)

Aim for about 40 seconds per slide, and 90 seconds for the demo. Slides 14 to 17 are backups: only show them if asked.

| Slide | Title | What to say (in your own words) | Time |
| --- | --- | --- | --- |
| 1 | PSX Insight | Salaam, name, what it predicts. My first version said 56%; most of the project was checking if that was real. | 0:30 |
| 2 | Most claims don't survive a proper test | Six common mistakes (one stock, random split, no baseline, tuning on test data, black box, promising profit). My research question. | 0:45 |
| 3 | Four research questions | Fixed before testing, each with a null hypothesis, to avoid confirmation bias. 12 stocks, 2010-2026, 17 features. | 0:40 |
| 4 | A responsibility at every step | The six-step process from Lecture 1, and what I did at each step. The share-split errors I found and fixed. | 0:50 |
| 5 | Walk-forward validation | The most important design choice. Train on the past, test on the next quarter, gap so labels don't leak. Three simple rules. | 0:50 |
| 6 | RQ1: no reliable gain | 51.8% vs 52.3%, 49.8% vs 51.6%. Beats a coin flip for 1 day but not the simple rule. Market efficiency (Fama). | 0:50 |
| 7 | RQ2: mistakes inflate accuracy | Same model, same data, only the test changes. Random split adds 3.3 points at 7 days. | 0:40 |
| 8 | RQ3 and RQ4 | Only MEBL beats its rule, 1 in 24 checks. Sectors could be luck. Features differ by stock. | 0:35 |
| 9 | Accuracy is not profit | 94 trades a year per stock. At 0.15% per trade: model 10%, holding 23%. | 0:35 |
| 10 | I audited my first version | Four faults and the fixes. Units mistake like the Mars Climate Orbiter. | 0:40 |
| 11 | What the course teaches | Eight course topics and where each one is in the project. The BUY/SELL arrows dilemma. | 0:50 |
| 12 | The dashboard | Switch to the app for the demo above. | 1:30 |
| 13 | Conclusion | Results, the lesson (changing the test moved accuracy more than changing the model), limits, next steps. Thank you. | 0:35 |

The full speaker notes are in the PowerPoint file under each slide (View, then Notes).

## 4. What was used, and how I did it

**Tools**

| Tool | What I used it for |
| --- | --- |
| Python 3.11 | The whole project |
| pandas, NumPy | Loading, cleaning and reshaping the price data |
| yfinance | Downloading daily prices from Yahoo Finance |
| scikit-learn | The three models: Logistic Regression, Random Forest, Gradient Boosting |
| SciPy | Statistics (rank correlation, test helpers) |
| Matplotlib | Figures in the report |
| Plotly | Interactive charts in the dashboard |
| Streamlit | The web dashboard |
| joblib | Saving and loading trained models |
| TensorFlow | The LSTM, only in the tuning experiment |
| Git and GitHub | Version control, with tagged versions v2.1.0 to v2.5.2 |
| GitHub Actions | Runs the 34 tests and a code style check on every push |
| ruff | Checks code style |
| unittest, Streamlit AppTest | Unit tests, and tests that run the real dashboard |

**The model.** A weighted vote of three models: Logistic Regression (20%), Random Forest (40%) and Gradient Boosting (40%). Each gives a probability, the weighted average is the final chance of a rise, and above 0.5 means it leans UP. Logistic Regression is there because it can be fully explained; the two tree models can pick up patterns a straight line cannot.

**Ideas you must be able to explain**

| Term | Simple explanation |
| --- | --- |
| Walk-forward validation | Train only on the past, test on the next block of time, then move forward. Like using the model in real life. |
| Data leakage | The model accidentally sees information from the future during training, so the test score is too high. |
| Purge gap | A 7-day label looks 7 days ahead, so I drop the last 7 training days before each test block, so no test price is inside a training label. |
| Baseline | A simple rule to beat, e.g. "repeat yesterday's move". If a complex model can't beat it, there is no reason to use the model. |
| Block bootstrap | A way to get confidence intervals and p-values when days are related to each other. It resamples whole 60-day blocks instead of single days. |
| p-value | How likely a difference this big would be by luck alone. Below 0.05 is called significant. |
| Benjamini-Hochberg | A correction when you run many tests (12 stocks), so one lucky result is not believed too easily. |
| Confidence interval | The range the true accuracy probably lies in, e.g. 51.2% to 52.5%. |
| Feature | One input to the model, e.g. RSI or the 5-day return. |
| Ensemble | Several models voting together. |
| Drift (PSI) | A check that today's data still looks like the training data. |

**How I did it (in order)**

* Audited the first version and wrote down its four faults.
* Wrote the proposal with four research questions and null hypotheses, before running the final tests.
* Rebuilt the code as a Python package, `psx_insight/`, with one settings file.
* Wrote the cleaning rules and logged every change. Found and repaired the share-split errors when a backtest showed an impossible profit.
* Ran walk-forward testing on 12 stocks and compared with three simple rules.
* Ran the leakage experiment on purpose to measure how much a random split inflates results.
* Built the dashboard, the prediction log and drift monitoring.
* Ran a tuning experiment (42 settings, an LSTM, market-wide features). A small gain that could be luck, so I kept the model.
* Checked every one of the 39,174 predictions (the prediction audit) and added the Track record page.
* Wrote the report, documents and tests. Every decision is in `docs/DECISION_LOG.md` (25 entries).

**AI help.** I used Claude (an AI assistant) to help restructure the code, run the evaluation and draft documents. The report says so in its Acknowledgment. If asked, say this plainly, and be ready to explain every part yourself.

## 5. How professional practice is used

This is the course's main point, so expect questions here. For each topic: what it means, and where it is in my project.

| Course topic | Where it is in my project |
| --- | --- |
| Six-step data science process (Lecture 1) | Each step has a named responsibility and evidence kept: slide 4, `docs/ETHICS_CHECKLIST.md` |
| Competence | I only used methods I can explain. The LSTM was dropped from the app because it didn't beat the baseline and couldn't be explained. |
| Confidentiality and privacy | Only public share prices. No personal data at any step. |
| Intellectual property | Libraries credited, 27 sources cited, code under the MIT licence. Yahoo's data is not republished in git (their terms), so anyone can download it themselves with one command. |
| Computer misuse (PECA 2016) | Only the public download service, at a slow rate. No logins bypassed, no scraping behind walls. |
| Integrity of data | Seven written cleaning rules, every change counted, extreme real moves kept, not deleted. |
| Avoiding confirmation bias | Research questions and hypotheses fixed before testing. All results reported, including the bad ones. |
| Truthful communication | Every forecast is shown with its tested accuracy and the simple rule. Grey card and orange badge when it hasn't beaten the rule. No BUY or SELL wording anywhere (there is a test that checks this). |
| Ethical dilemma | The first version had BUY/SELL arrows. They looked good but had no evidence behind them, and someone could lose money. I asked who would be affected and removed them. |
| Accountability | Versioned models, every prediction logged, a monitoring plan with a rollback rule, full Git history. |
| Software process (specification, development, validation, evolution) | Requirements in `docs/SRS.md`, design in `docs/DESIGN.md`, 34 tests in `docs/TEST_REPORT.md`, monitoring and retraining plan. |
| Software is more than code | Program, settings, system documents and a user guide are all delivered. |
| Warranty and liability | MIT licence says "as is", but I still show the limits to every user, because a licence doesn't remove moral responsibility. |
| Mars Climate Orbiter (units error) | My first version had a units mistake (a percentage multiplied by 100 twice). Found and fixed. |
| Correcting your own mistakes | I withdrew a wrong claim about my old version, and replaced McNemar's test when I found it overstated a result. Both are in the decision log. |

**If asked "what did you learn about professional practice?"**, a good answer: "That the technical part and the ethical part are the same thing here. An accuracy number that is inflated by a testing mistake is a technical error, but if someone trades on it, it is also an ethical one. So testing properly and showing the real track record was the professional thing to do."

## 6. Checklist for tomorrow

* Charge the laptop. Bring the charger.
* Copy `report/PSX_Insight_Presentation.pptx` and the PDF version to a USB drive as a backup.
* Start the app before your turn and open Stock analysis once.
* Have `report/PSX_Insight_Final_Report.pdf` ready in case the teacher asks to see it.
* Practise the 30-second version out loud twice.
* Speak to the class, not the slides. If you don't know an answer, say "I didn't test that", and suggest how you would.
