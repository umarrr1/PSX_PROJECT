# Software Requirements Specification

Follows the structure of IEEE 830, shortened for a one-person project. The scope comes from the approved proposal; section 5 lists what changed and why.

## 1. Purpose and scope

PSX Insight estimates the chance that a Pakistan Stock Exchange share closes higher after 1 and 7 trading days, shows how far that estimate can be trusted, and explains it. It is for **learning**. It does not give investment advice, place orders, or hold personal data.

## 2. Users

| User | Needs |
| --- | --- |
| Student or curious investor | A clear result, an explanation and a warning about its limits |
| Instructor or reviewer | Evidence that the method and the claims are sound |
| Developer (author) | Repeatable results, tests and a record of decisions |

![Use case diagram](diagrams/use_case.png)

## 3. Functional requirements

| ID | The system shall |
| --- | --- |
| FR1 | Download daily prices for 12 PSX stocks and record a hash of each file |
| FR2 | Clean prices using written rules and count every change |
| FR3 | Estimate the probability of a rise after 1 and 7 trading days |
| FR4 | Show tested accuracy and the best simple rule beside every prediction |
| FR5 | Explain each prediction by the indicators that caused it |
| FR6 | Show all 12 stocks on one market overview |
| FR7 | Compare 2 to 6 stocks by growth, risk and correlation |
| FR8 | Replay past predictions with a trading cost chosen by the user |
| FR9 | Let the user guess real past movements and see the answers |
| FR10 | Teach key ideas with a quiz and a glossary |
| FR11 | Export a one-page PDF and a CSV file |
| FR12 | Log every prediction, check it later, and measure data drift |
| FR13 | Work from saved prices when offline, and say so |
| FR14 | Show the track record of every tested prediction: overall, by stock, by year and by confidence |
| FR15 | On each forecast, say how often the model was right when it was as confident, and for this stock |

## 4. Non-functional requirements

| ID | Attribute | Requirement |
| --- | --- | --- |
| NFR1 | Dependability | Network or file errors show a message; the app never crashes |
| NFR2 | Truthfulness | No BUY or SELL wording; unproven results are not coloured as good or bad |
| NFR3 | Maintainability | Settings in one file; logic separate from screens; automated tests |
| NFR4 | Efficiency | The app loads trained models; it does not train on start-up |
| NFR5 | Usability | One double-click to start; no account needed; a forecast appears as soon as a stock is chosen; every page is one click from the menu |
| NFR6 | Privacy | No personal data is collected or sent |
| NFR7 | Legality | Downloaded price files are not republished |

## 5. Changes from the proposal

| Proposed | Delivered | Reason |
| --- | --- | --- |
| 30- and 90-day forecasts (first version) | Removed | Long horizons give too few independent tests |
| SHAP package | Equivalent calculation for the linear model | Same values, one dependency fewer |
| LSTM (first version) | Removed | Did not beat its baseline and could not be explained |

## 6. Assumptions and limits

One free data source; only companies that still exist; only price-based inputs; end-of-day data.
