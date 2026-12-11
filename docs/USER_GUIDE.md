# User guide

PSX Insight shows how likely a share price is to be higher after 1 and 7 trading days, and how far that estimate can be trusted. **It is educational. Do not use it to trade.**

## Start

* **Windows:** double-click `Start_PSX_Insight.bat`. Keep its window open. Close it to stop.
* **Other systems:** `streamlit run app.py`, then open http://localhost:8501

## Use

1. Choose a stock on the left and press **Analyze**.
2. Read the two cards. *Probability of UP* near 50% means "no idea". Read the **track record** beneath it before anything else.
3. Open the tabs for detail:

| Tab | Shows |
| --- | --- |
| Why | Which indicators pushed the prediction |
| Price chart, Indicators, Patterns | The market data, for exploration |
| Model evaluation | How the model did in testing |
| Monitoring | Past predictions, checked against real prices; data drift |
| Professional practice | How course principles were applied |

## Messages you may see

| Message | Meaning |
| --- | --- |
| Offline mode | Live prices are unreachable; saved prices are shown, with their date |
| NOT shown to beat the baseline | In testing, a simple rule did as well. Treat the direction as an experiment |
| Not one of the 12 evaluated stocks | The accuracy figures do not apply to this stock |
| Prediction could not be logged | Close `logs/prediction_log.csv` in Excel |
| Not enough data | Check the ticker; PSX tickers end in `.KA` |
