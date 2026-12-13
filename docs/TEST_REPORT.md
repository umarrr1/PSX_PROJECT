# Test Report

Version 2.5.2, tested 13 December 2026 on Windows 11, Python 3.11. GitHub Actions also runs the lint check and the tests after every push.

## 1. Automated tests: 34 of 34 passed (25 unit tests, 9 dashboard tests)

Run: `python -m unittest discover -s tests -v`

Code style: `ruff check .` and `ruff format --check .` both pass with no warnings.

| Area | What is proved |
| --- | --- |
| Features | Changing future prices never changes past inputs (no look-ahead) |
| Cleaning | Each rule removes what it should; split errors are repaired; real moves are not |
| Validation | Training data always ends before the test period, with a gap |
| Tuning experiment | Market-wide features use no future prices; tuning never sees the 2020+ test period |
| Prediction audit | Counts match a table checked by hand; the confidence cut-off is taken only from earlier days |
| Dashboard (runs the real app) | Every page opens from the menu and from its link; all 12 stocks give a forecast with its confidence record; saved prices are labelled; a wrong ticker gives a clear message; predictions are logged once, to a test file; home buttons, game and cost slider work; no page says BUY or SELL |
| Statistics | The main test rarely raises a false alarm, and detects a real difference |
| Analytics | Backtest results match answers worked out by hand |
| Offline use | Saved prices are used, and labelled as saved |
| Model, explanation, log | Probabilities are valid; each prediction is logged once |

## 2. System tests

Run by driving the real app automatically, with the internet source unavailable.

| Requirement | Test | Result |
| --- | --- | --- |
| NFR5 | Open every page from the menu and from its direct link | Pass |
| NFR5 | Home page buttons open the right page | Pass |
| FR14 | Open the Track record page for both horizons | Pass |
| FR15 | Each forecast card shows its confidence record and this stock's record | Pass |
| FR3, FR4, FR5 | Analyse each of the 12 stocks | Pass |
| FR6 | Open the market overview | Pass |
| FR7 | Compare one (refused), four and six stocks | Pass |
| FR8 | Backtest at 0% and 0.5% cost, and for one year only | Pass |
| FR9 | Play 10 rounds of the game | Pass |
| FR10 | Submit the quiz | Pass |
| FR11 | Create the PDF report for all 12 stocks | Pass |
| FR13, NFR1 | All of the above while offline | Pass |
| NFR1 | Enter a ticker that does not exist | Pass: clear message |

## 3. Validation of the model

Walk-forward testing on 39,174 next-day and 39,102 seven-day predictions. Results are in the final report; they are **not** favourable to the model, and are reported in full.

## 4. Defects found and fixed

| Defect | Found by | Fix |
| --- | --- | --- |
| Impossible price jumps around share splits | Backtest | Repair rule, with two tests |
| Wrong statistical test | Review | Block bootstrap, with two tests |
| Percent and fraction mixed in the first version | Audit | One format |
| Offline pages waited for 12 time-outs | Review | Five-minute pause after a failure |

## 5. Not tested

Live prices on 11 December (the source refused connections), many users at once, and phones.
