# Viva guide

**Project title:** PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange

Read section 1 until you can say it without looking. Say answers in your own words; a memorised paragraph is easy to spot. If you do not know something, say "I did not test that", which is a professional answer.

## 1. The project in 30 seconds

> My project predicts whether a Pakistani share will go up after one day or after seven days. I tested it on 12 stocks, over 39,000 predictions, always on days the model had never seen. It got 52% for one day and 50% for seven. A one-line rule, just repeating yesterday's move, does about as well. So past prices alone don't really beat a simple rule, and I also showed that testing it the wrong way would have made it look a lot better than it is.

## 2. Numbers to remember

| What | Number |
| --- | --- |
| Stocks / sectors | 12 / 5 (energy, banking, cement, fertilizer, technology) |
| Data | Daily prices, 2010 to December 2026, Yahoo Finance |
| Next-day accuracy | 51.8%, against 52.3% for "repeat the last move" (p = 0.22) |
| 7-day accuracy | 49.8%, against 51.6% for "most common direction" (p = 0.20) |
| Next-day against a coin flip | +1.8 points, p < 0.001 (small but real) |
| False gain from a random split | +1.7 points (1 day), +3.3 points (7 days) |
| Features / models / tests | 17 / 3 / 34 (25 unit, 9 dashboard) |
| Backtest at 0.15% per trade | Model +10% a year, buy and hold +23% |
| Most confident 20% of next-day predictions | right 53.4% (least confident 20%: 50.4%) |
| Answer only when confident (fair test, 2020-2026) | 53.3% on 58% of days vs 52.4% for the rule; p = 0.064 after correction |
| Tuning experiment (2020-2026, next day) | Tuned 53.2%, current 52.5%, simple rule 51.8%; gain over current p = 0.18 |

## 3. Demo script (90 seconds)

**Before class:** double-click `Start_PSX_Insight.bat`, open Stock analysis once, and leave it open. With no internet it uses saved prices and says so.

1. **Home** page: "These are my headline results, shown before any prediction."
2. **Stock analysis**, OGDC: "It gives a probability, not buy or sell advice."
3. Point at the orange badge and the grey card: "It tells the user it has not beaten the simple rule."
4. **Why** tab: "Green bars push towards up, red towards down."
5. **Backtest** page: drag the cost slider. "When trading costs money, the gain disappears."
6. **Track record** page: "Every prediction, checked. More confident predictions are right more often, but not enough to beat the simple rule for sure."
7. **Can you beat it?** page: let the class guess one round.
8. If asked about the course or the tuning: **Results and method** page, then its tabs.

If the app fails, do not debug in front of the class. Use the dashboard slide and continue.

## 4. Questions about the result

**Your accuracy is only 52%. Is the project a failure?**
I don't think so. My question was whether prices can be predicted when you test properly, and the answer I got is "not reliably". That matches the efficient market hypothesis. If I had hidden that and shown a bigger number, that would have been the real failure.

**Your old version said 56%. Why did it drop?**
That was one stock and only 206 test rows, so the true value could be anywhere from about 49% to 63%. The threshold was also chosen on the test rows. And it predicted five days ahead, so the two numbers are not directly comparable. The new figure rests on 39,174 predictions.

**Was there data leakage in the old version?**
No. Its train and test split was by date, which is correct. In this project I added leakage on purpose, as an experiment, to measure the damage.

**If a simple rule is as good, why use machine learning at all?**
I didn't know that until I tested it. Now that I have, I wouldn't use this model for trading. If the simple rule does the same job, the simple rule is the better choice.

**Other studies report 80%. Are you saying they are wrong?**
I cannot say that. Their data and testing differ from mine. I say only that claims that high should be checked carefully, because I measured how testing mistakes inflate accuracy.

**Why did you remove the 30- and 90-day predictions?**
The 90-day model was worse than its own baseline, and long horizons give very few independent tests. The old 30-day model did score above its baseline, but on too little data to trust.

**Would your model make money?**
Not after costs. With free trading it did about as well as simply holding the shares. But it trades about 94 times a year per stock, and at 0.15% per trade it earned 10% a year against 23% for holding.

**Did you try to make it more accurate?**
Yes. I tried 42 settings per horizon: tuned Logistic Regression, Random Forest, Gradient Boosting (the same family as XGBoost) and an LSTM neural network, with and without 7 market-wide features. I chose using 2010 to 2019 only, then tested once on 2020 to 2026. The best next-day model reached 53.2%. On the same period my current model gets 52.5% and "repeat the last move" gets 51.8%. So it beats the simple rule (p = 0.01), but it is not reliably better than my current model (p = 0.18). Seven-day accuracy did not improve at all.

**What is your model's correctness rate, really?**
Next day: right 51.8% of 39,174 tested predictions. Seven days: 49.8% of 39,102. The Track record page shows it by stock, by year and by confidence. When it says DOWN it is right 53.7%, but that is mostly because prices fell slightly more often than they rose, which is why I always compare with a simple rule.

**Is it more accurate when it is more confident?**
Yes, a little. The most confident fifth of next-day predictions was right 53.4%, the least confident 50.4%. In a fair test, I chose the cut-off on 2013 to 2019 and used it unchanged on 2020 to 2026. Answering only on confident days gave 53.3%, against 52.4% for the simple rule on the same days. That is p = 0.016, but I ran four such tests, so after correction it is p = 0.064. Promising, not proven. Each forecast card now tells the user how often the model was right at today's level of confidence.

**How could it be made better?**
Three routes showed small gains that I could not prove: answering only when confident, market-wide features, and tuning. An LSTM and longer horizons did not help. The next steps are outside data such as the KSE-100 index, oil and the dollar rate, news sentiment, and checking live predictions for a quarter.

**Then why didn't you switch to the tuned model?**
Three reasons. The gain over my current model could be luck (p = 0.18). On the tuning years it scored 54.9%, then dropped to 53.2% on new data, which shows how tuning flatters a model. And after 0.15% trading costs it earns 20% a year against 30% for just holding, so it is still not useful for trading. Changing the app for a gain I cannot prove would be overclaiming.

**Why not use the KSE-100 index, oil prices or the dollar rate?**
I planned to, but Yahoo Finance returned no data on 11 and 12 December. I built market-wide features from my 12 stocks instead, and recorded the gap in the decision log.

**What was the biggest data problem?**
Yahoo mixed prices from before and after share splits, so Lucky Cement appeared to rise 396% in one day. The exchange allows only about 10%, so I knew it was wrong. I repaired 15 such errors and ran everything again. Accuracy fell slightly, and I reported the lower number.

**Can I invest using this?**
No. It is educational, accuracy is not profit, and after trading costs it did worse than simply holding the shares.

## 5. Questions about the method

**What is walk-forward validation?**
Train on the past, test on the next three months, move forward, repeat. The model never sees the future, as in real life.

**What is the purge gap?**
A seven-day label looks seven days ahead. So I delete the last seven training days before each test period. Otherwise training labels would contain test prices.

**What is data leakage?**
When the model learns from information it would not have in real use. It is like seeing the exam paper beforehand.

**What is a baseline?**
A simple rule to beat. Mine are: always pick the most common direction, repeat the last move, and always say up.

**What does the p-value mean here?**
If there were really no difference, how often would luck produce a gap this big? 0.22 means 22% of the time, so I cannot claim a difference. Below 0.05 is the usual limit.

**Why a block bootstrap and not McNemar's test?**
McNemar's test assumes every prediction is independent. Mine are not: stocks move together, and seven-day labels overlap. The block bootstrap resamples 60-day blocks and keeps related days together. McNemar wrongly called the seven-day result significant.

**Why these three models?**
Logistic regression is easy to explain. Random forest and gradient boosting can find patterns that are not straight lines. I combine them with weights 20%, 40% and 40%, carried over from my first version and not re-tuned.

**Why not deep learning (LSTM)?**
I tried it. It did not beat its baseline and I could not explain its decisions, so I dropped it. That is the competence principle.

**What are the 17 features?**
Recent returns, volatility, RSI, MACD, Bollinger bands, stochastic, ATR, volume against its average, and price against its moving averages. All are ratios, so a PKR 30 share and a PKR 3,000 share can be compared.

**How do you explain a prediction?**
For logistic regression, each feature's push is its coefficient times its standardised value. For a linear model that equals the SHAP value.

**What is PSI (data drift)?**
It compares recent data with the training data. Under 0.10 is stable. Over 0.25 means consider retraining.

**Why is "always up" below 50%?**
Slightly fewer than half the days closed higher. Days with no change count as "not up".

## 6. Questions about professional practices

**How does your project relate to this course?**
Each of the six data science steps has a responsibility, and I kept evidence for each one: collection (public data, hashed), cleaning (logged), exploration (tested the null hypothesis), modelling (explainable), deployment (logged and monitored), storytelling (limits shown on screen).

**What ethical dilemma did you face?**
My first app had big BUY and SELL arrows. They looked impressive, but I had no proof they worked and people could lose money. I asked "who is affected?" and removed them.

**What are the four areas of professional responsibility, in your project?**
*Confidentiality:* no personal data. *Competence:* only methods I can explain. *Intellectual property:* sources cited, licences respected, price data not republished. *Computer misuse:* no bypassing of logins or limits.

**What are the four software process activities?**
Specification (`docs/SRS.md`), development (the code), validation (34 automated tests, walk-forward and the prediction audit), evolution (the monitoring and retraining plan).

**Which attribute of good software matters most here?**
Dependability, because a wrong forecast can cost money. Then maintainability: one settings file, comments and tests.

**Is software only code?**
No. It is also configuration and documentation. I have code, `config.py`, system documents in `docs/`, and a user guide.

**Generic or bespoke?**
Generic: it is for anyone interested, not built for one customer.

**Who is liable if someone loses money?**
The MIT licence says "as is", like the shrinkwrap warranties in Lecture 1, and in *Mortenson v. Timberline* a court upheld such a limit. But legal is not the same as ethical, so I also show the limits on every screen.

**Link it to the Mars Climate Orbiter.**
My first version stored one number as a percent and another as a fraction, so the app multiplied by 100 twice. It is the same kind of error: units not documented.

**Did you make mistakes?**
Yes, and they are in `docs/DECISION_LOG.md`. For example, entry 16: my first statistical test was wrong for this data, so I replaced it. Entry 17: an audit note wrongly blamed the first version, so I withdrew it.

**What is CASE, and did you use it?**
Computer-Aided Software Engineering: tools that support the software process. I used lower-CASE tools: VS Code, Git, GitHub and automated tests.

**Did you use AI?**
Yes, and the report says so in the Acknowledgment. I used Claude to help restructure the code, run the evaluation and draft the report. I am responsible for it and can explain it.

*(Answer this one truthfully. The marks are for understanding the work, so make sure you can explain every slide yourself.)*

## 7. Questions about limits

**What is the biggest weakness?**
One free data source that I did not check against the exchange's own records. Also, all 12 companies still exist, so failed ones are missing. That is survivorship bias.

**What would you do next?**
Add news and economic data, include delisted companies, count trading costs, and monitor live for three months.

**Did MEBL (Meezan Bank) really work?**
It beat its rule for one day. But that is one success in 24 checks, so I would test it on new data first.

## 8. If the teacher asks to see proof

| They ask for | Open this |
| --- | --- |
| How data was cleaned | `reports/cleaning_log.csv` |
| Your decisions | `docs/DECISION_LOG.md` |
| Requirements and design | `docs/SRS.md`, `docs/DESIGN.md` |
| Your tests | `docs/TEST_REPORT.md`, `tests/test_core.py` (run `python -m unittest discover -s tests`) |
| Testing method | `psx_insight/evaluation.py`, function `run_walk_forward` |
| Statistics | `reports/robust.json` |
| Model limits | `docs/MODEL_CARD.md` |
| Ethics | `docs/ETHICS_CHECKLIST.md` |
| History of work | GitHub, commits page |
