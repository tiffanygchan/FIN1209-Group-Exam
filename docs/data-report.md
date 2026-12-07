# Data report: Alpaca free-tier check

**Author:** Janelle Dela Cruz (Data & Strategy Developer)
**Reviewer:** Jvnz
**Status:** DRAFT for review
**Checked:** Dec 5, 2026 (Manila time). No credentials are included in this report.

## 1. Source and account

| Item | Value |
|---|---|
| Provider | Alpaca |
| Account tier | Basic (free), paper credentials |
| Feed | SIP, completed daily bars |
| Bars | Historical daily bars (`provider.py`) |
| Splits | `/v1/corporate-actions`, types `forward_split` and `reverse_split` |
| Request range | `HISTORY_START` = 2016-01-01 to the latest completed session |
| Status | Succeeded for all six symbols. No access denied, no provider change needed. |
| Cache | Local SQLite (`.quantsight/alpaca-sip.sqlite`), kept out of Git |

## 2. Results per ticker

| ticker | feed | dates | rows | missing sessions | duplicate rows | splits in cache | pass/fail |
|---|---|---|---|---|---|---|---|
| AAPL | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | 4:1 on 2020-08-31 | Pass |
| MSFT | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | none in range | Pass |
| NVDA | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | 4:1 on 2021-07-20, 10:1 on 2024-06-10 | Pass |
| AMZN | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | 20:1 on 2022-06-06 | Pass |
| TSLA | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | 5:1 on 2020-08-31, 3:1 on 2022-08-25 | Pass |
| SPY | Alpaca SIP | 2016-01-04 to 2026-12-03 | 2,746 | 0 | 0 | none in range | Pass |

Latest completed session: **2026-12-03** (New York session date), matching the app header.

## 3. Checks run on every ticker

| Check | Result |
|---|---|
| Missing sessions vs. the app calendar | 0 |
| Duplicate dates | 0 |
| Non-positive open, high, low or close | 0 |
| High below low | 0 |
| Open or close outside the high-low range | 0 |
| Negative volume | 0 |

## 4. Split handling

- Prices are stored **raw**. Example: AAPL closes 499.23 on 2020-08-28 and 129.04 on 2020-08-31. NVDA closes 1,208.88 on 2024-06-07 and 121.79 on 2024-06-10.
- `features.py` builds split-neutral close and volume from the split table. A split factor applies from the split session forward, so earlier values are never rescaled by a later split.
- Splits processed after their session date leave the bars in between unknown, not guessed.
- Split dates and ratios in the cache match the known real-world splits.

## 5. Limitations (not overclaimed)

- **Duplicates:** the `bars` table's primary key is (symbol, session), so duplicates cannot be stored. 0 duplicates is a structural guarantee, not an independent test.
- **Missing sessions** are measured against the app's own trading calendar, not an external source.
- **Raw price jumps at splits** were confirmed for AAPL and NVDA only. AMZN and TSLA splits were not inspected in the price series.
- **API rate limits** were not measured.
- Raw cache stays local and is not part of any PR.

## 6. Dec 5 prediction evidence

| Field | Value |
|---|---|
| Ticker | AAPL, Alpaca SIP |
| Target session | Dec 4, 2026 |
| Inputs through | Dec 3, 2026 |
| Model | Optimized Logistic Regression |
| Result | Up, P(Up) = 57.9%, Up cutoff 55.0% |
| Confidence | Low (within 5 points of the cutoff) |
| Market regime | SPY: Bearish, High volatility |
| Label | Historical reconstruction (the target's pre-open window had passed). Not a live forecast. |


## Scope: relation to the approved project snapshot

- The team's original approved snapshot runs through December 1, 2026 (per Tiffany's review of PR #16). **This report does not replace it.**
- The figures in this report (2,746 sessions per symbol, latest session 2026-12-03) are a **separate data-verification result**, from my own local refresh of Alpaca data on December 5, 2026.
- That refreshed cache stays on my machine and is not committed.
- This PR changes only `docs/data-report.md` and `STRATEGY.md`. It changes no code, model configuration, snapshot or model artifact.
- The December 5 AAPL prediction was produced from this local December 3 data. It is a verification example, not a result from the approved snapshot.
