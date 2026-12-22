# Presentation script

**Project title:** PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange

Read this aloud a few times, then say it in your own words. The same text is in the notes under each slide in PowerPoint.

## 1. Before you start

* Double-click `Start_PSX_Insight.bat`, wait for the app to open, and choose OGDC in **Stock analysis**. Leave it open.
* Open `PSX_Insight_Presentation.pptx`. Keep the PDF copy on a USB as a backup.
* No internet is not a problem: the app then uses saved prices and says so.

## 2. What to say on each slide

| Slide | Say this |
|---|---|
| **1. Title** | Assalam o Alaikum. My name is Umar Qasim, roll number 100. My project is PSX Insight: Explainable Price Direction Prediction for the Pakistan Stock Exchange. It tries to predict if a share price on the Pakistan Stock Exchange will go up or down. |
| **2. Contents** | These are the parts of my presentation. I will go through them step by step. |
| **3. Introduction** | PSX means Pakistan Stock Exchange. Prices change every day. My project looks at past prices of 12 big companies and guesses if the price will be higher or lower after 1 day and after 7 days. |
| **4. Abstract** | In short: three models vote. I tested them in a fair way. The model is right about 51.8% of the time for the next day. A very simple rule gets 52.3%. So the model is not better than the simple rule, and I say that honestly. I also show that a wrong test gives a higher, fake number. |
| **5. Problem Statement** | The problem is that many projects show very high accuracy, but the test is wrong. For example they mix future days into training. If someone believes that number and invests, they can lose money. |
| **6. Objectives** | My objectives were these five. Build it, test it fairly, compare it with simple rules, explain each prediction, and be honest about how good it is. |
| **7. Why I Made This Model** | I made this model because my first version showed 56 percent, but it was tested on very little data. I wanted to find the real answer. This topic fits Professional Practices because a wrong result can hurt real people. |
| **8. How It Works** | These are my steps. I download prices, clean them, make 17 inputs from the past, and three models vote. Then I test only on future days that the model has not seen. The result is shown in a Streamlit dashboard. |
| **9. Weekly Progress** | This is what I did each week. Weeks 1 to 3 were about getting and cleaning the data. Weeks 4 to 7 were about inputs, fair testing and the models. Week 8 was the first dashboard for the mid-term. In week 9 I checked my own testing for mistakes. Weeks 10 to 12 were about explaining predictions, the dashboard and tests. Week 13 was the final evaluation, and week 14 the report and this presentation. The full weekly report is on GitHub. |
| **10. Why It Is Better** | My model is not better because of a higher number. It is better because it is honest. It is tested fairly, it is compared with a simple rule, it explains its reasons, and it does not tell people to buy or sell. |
| **11. Results** | These are the real results. The model is about equal to the simple rule. When I tested it the wrong way, the number went up to over 53 percent, which is fake. This shows why fair testing is important. I also tried a one-week forecast, but it was only 50.3 percent, not better than the simple rule, so I kept my model. |
| **12. Link With Professional Practices** | This is how my project connects to the course. I was honest, I used only public data, I removed buy and sell arrows so nobody is misled, and I kept records of every decision. |
| **13. Conclusion** | To conclude: past prices alone are not enough. The way you test matters a lot. In future I want to add news and economic data. |
| **14. Thank You** | Thank you. I am happy to answer questions. |

## 3. Show the app (after slide 11, about one minute)

1. **Home:** "These are my main results. I show them before any prediction."
2. **Stock analysis, OGDC:** "This is the chance of a rise. Next to it is how often the model was right in testing, and the simple rule."
3. **Why tab:** "Green bars push the prediction up, red bars push it down."
4. **Backtest:** "After trading costs, it earns less than just holding the shares."

If the app does not open, do not try to fix it in class. Continue with the slides.

## 4. Five numbers to remember

| What | Number |
|---|---|
| Next day | 51.8% for the model, 52.3% for the simple rule |
| 7 days | 49.8% for the model, 51.6% for the simple rule |
| Tested predictions | 39,174 for the next day |
| Fake gain from a wrong (random) test | +1.7 points for 1 day, +3.3 points for 7 days |
| Data | 12 companies, 5 sectors, 2010 to 2026 |

## 5. Questions the teacher is most likely to ask

**Your accuracy is only 52%. Is the project a failure?**

No. My question was whether past prices can predict the direction when the test is fair. The answer is: hardly at all. Hiding that would be the real failure.

**Then why is your project useful?**

It shows how a wrong test makes a model look better than it is, and it gives the user the real accuracy with every prediction.

**How can it be better in future?**

Add new information, such as news, the dollar rate, oil prices and interest rates. Past prices alone do not contain enough.

**What is walk-forward testing?**

Train on the past, test on the next three months, then move forward and repeat. The model never sees the future.

**Did you use AI?**

Yes, and the report says so in the Acknowledgment. Claude helped with the code, the evaluation and the writing. I reviewed the work and I am responsible for it.

More questions are in the viva guide.
