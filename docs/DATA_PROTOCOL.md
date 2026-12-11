# Data collection protocol and datasheet

**Purpose.** Record where every dataset came from, under what terms, and what was
done to it, so the work can be audited and reproduced (Lecture 1, step 1: legal
and ethical collection).

## 1. Source and terms

| Item | Detail |
| --- | --- |
| Provider | Yahoo Finance, accessed with the open-source `yfinance` library (Apache 2.0) |
| What is collected | Daily Open, High, Low, Close (adjusted for splits and dividends) and Volume |
| Personal data | **None.** Only public, company-level market prices. No user accounts, names or identifiers |
| Access method | Public endpoints, no login, no bypassing of limits; one request per stock with a 1-second pause |
| Terms of use | Yahoo data is for personal, non-commercial use and may not be redistributed. Therefore raw data is **not committed** to the repository (`.gitignore`); each user downloads it with `scripts/run_pipeline.py` |
| Legal basis (Pakistan) | No personal data is processed, so data-protection rules on personal data do not apply. The Prevention of Electronic Crimes Act 2016 is respected: no unauthorised access to any system |
| Backup source | PSX Data Portal (dps.psx.com.pk) daily summaries. Not yet used: prices have **not** been independently checked against it, and this is stated as a limitation in the report |

## 2. Stock universe (fixed before modelling)

Selection rule: liquid KSE-100 companies with long histories on the source,
covering several sectors. ENGRO.KA and HUBC.KA were in the first version of the
app but the source no longer returns data for them (checked 2026-12-07), so they
were replaced by MEBL.KA, PPL.KA, DGKC.KA and FFC.KA.

| Sector | Tickers |
| --- | --- |
| Energy (oil & gas) | OGDC, PPL, MARI, PSO |
| Banking | HBL, UBL, MCB, MEBL |
| Cement | LUCK, DGKC |
| Fertilizer | FFC |
| Technology | SYS (history starts 2015) |

Study period: 2010-01-01 to the latest download. Data before 2010 is excluded
because PSX imposed a price floor from August to December 2008, during which
prices did not reflect real trading.

## 3. Provenance

Every raw download is stored unchanged in `data/raw/<ticker>.csv` with
`<ticker>.provenance.json` (download time in UTC, library version, row count,
date range, SHA-256 hash). `reports/data_inventory.csv` lists all of them.

## 4. Cleaning rules (applied in this order; see `psx_insight/data.py`)

| # | Rule | Action | Reason |
| --- | --- | --- | --- |
| 1 | Duplicate dates | Remove, keep first | A day can only have one record |
| 2 | Before 2010-01-01 | Remove | Exclude the 2008 floor-price freeze |
| 3 | Missing price or volume | Remove | Cannot compute indicators |
| 4 | Volume = 0 | Remove | On PSX holidays (for example 14 August) the source repeats the previous close as a flat bar; 266 of 268 such OGDC rows had an unchanged close |
| 5 | Impossible prices | Remove | Non-positive price, or High/Low inconsistent with Open/Close |
| 6 | Daily move above 30% that matches a share-split ratio | **Repair**: rescale earlier prices | The exchange limits daily moves to about 10%, so such a jump is a split the source recorded inconsistently |
| 7 | Daily move above 15% | **Flag and keep** | Real events (results, policy news) must not be deleted to make data look smoother |

Each run writes the number of rows affected by every rule, per stock, to
`reports/cleaning_log.csv`. Rules 1-5 and 7 were fixed before any
result was seen. Rule 6 was added on 2026-12-11, after results were first seen, when a
backtest exposed impossible moves (Decision 20). It follows the exchange's price limit,
not model performance: it slightly **lowered** the reported accuracy.

Finding from the first full run (2026-12-07): for every stock the source has no
real data from late December 2009 to about 20 February 2010; it repeats one flat
price with zero volume. Rule 4 removed these rows, so the usable data starts
around 22 February 2010 (SYS: February 2015). Rule 5 removed 4-18 rows per stock
whose High or Low contradicted the Open/Close, and 16 moves above 15%
were flagged. On review, 15 of them proved to be split errors (UBL 7, SYS 4, LUCK 3,
MARI 1) and are now repaired by rule 6; one real move (MARI) is kept.

## 5. Known data limitations

* Free data can contain errors. Prices were not independently checked against the exchange (section 1).
* Adjusted prices depend on the provider's corporate-action records.
* Survivorship: all 12 stocks still trade today. Companies that were delisted are not
  included, which can make the market look more stable than it was.
