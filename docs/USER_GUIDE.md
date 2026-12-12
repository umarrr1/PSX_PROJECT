# User guide

PSX Insight shows how likely a share price is to be higher after 1 and 7 trading days, and how far that estimate can be trusted. **It is educational. Do not use it to trade.**

## Start

* **Windows:** double-click `Start_PSX_Insight.bat`. Keep its window open. Close it to stop.
* **Other systems:** `streamlit run app.py`, then open http://localhost:8501

## Pages

Use the menu on the left. Each page also has a direct link, such as `http://localhost:8501/?page=backtest`
(`home`, `stock`, `overview`, `compare`, `track`, `backtest`, `results`, `game`, `learn`).

| Page | Use it to |
| --- | --- |
| Home | See the headline results and how the project works |
| Stock analysis | Study one stock; download a PDF or CSV |
| Market overview | See all 12 stocks together |
| Compare and risk | Compare 2 to 6 stocks |
| Track record | See how often every tested prediction was right: by stock, year and confidence |
| Backtest | See whether following the model would have paid |
| Results and method | Model results, the tuning experiment, professional practice, about |
| Can you beat it? | Guess real price moves |
| Learn | Take the quiz; look up a term |

## Analyse a stock

1. Choose a stock on the left. The forecast appears straight away.
2. Read the two forecast cards. A chance of a rise near 50% means "no idea". Read the **tested accuracy** and the **simple rule** beneath it before anything else. A grey card means the model was not shown to beat the simple rule. The **Confidence** line says how often the model was right in testing when it was as confident as it is now.
3. Open the tabs for detail:

| Tab | Shows |
| --- | --- |
| Why | Which indicators pushed the prediction |
| Track record | This stock's past predictions, each marked right or wrong |
| Price chart, Indicators, Patterns | The market data, for exploration |
| Monitoring | Past predictions, checked against real prices; data drift |

How the model did in testing, and how course principles were applied, are on the **Results and method** page.

## Messages you may see

| Message | Meaning |
| --- | --- |
| Offline mode | Live prices are unreachable; saved prices are shown, with their date |
| Not shown to beat a simple rule | In testing, a simple rule did as well. Treat the direction as an experiment |
| Not one of the 12 evaluated stocks | The accuracy figures do not apply to this stock |
| Prediction could not be logged | Close `logs/prediction_log.csv` in Excel |
| Not enough data | Check the ticker; PSX tickers end in `.KA` |
