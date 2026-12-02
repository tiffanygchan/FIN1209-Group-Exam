# QuantSight AI Phase 3 verification

December 2, 2026 · AAPL forecasts with SPY as the market proxy

## Verified data

The existing authenticated Alpaca SIP snapshot contains 2,744 daily bars each for AAPL and SPY, from January 4, 2016 through December 1, 2026. SQLite integrity, unique ticker/session keys, finite positive OHLC values, OHLC ordering, volume, and exchange-session coverage passed on all 5,488 bars. The cache was read without refresh, and its file hash was unchanged. There were 2,471 aligned feature-ready rows with known next-session outcomes. The snapshot was acquired December 2 at 15:29 UTC, before that day's close.

| Sample session | AAPL Alpaca SIP close | AAPL reference | SPY Alpaca SIP close | SPY reference |
| --- | ---: | ---: | ---: | ---: |
| Nov. 27, 2026 · early close | $358.54 | $358.54 | $728.32 | $728.32 |
| Nov. 30, 2026 · regular close | $354.00 | $354.00 | $732.92 | $732.92 |
| Dec. 1, 2026 · regular close | $351.19 | $351.19 | $739.05 | $739.05 |

The earlier Market History reference download gave different closes on these dates. All six Alpaca closes matched the independently published closing quotes above, so all evaluation uses Alpaca SIP consistently. [Apple stock price history](https://investor.apple.com/stock-price/default.aspx) · [SPY historical quotes](https://finance.yahoo.com/quote/SPY/history/?p=SPY)

Apple's four-for-one split took effect for trading on August 31, 2020, consistent with the corporate-action record in the cache. The raw close changed from $499.23 to $129.04. The code leaves the prior observation unchanged and converts the next close to $516.16 in equivalent share units, a +3.39% move and an `UP` outcome. [Apple split announcement](https://www.apple.com/newsroom/2020/07/apple-reports-third-quarter-results/)

## Evaluation protocol

- Snapshot `93d6fff1634fd302aa13db965e45d2d5689152c8580d6031c4d4a3d0711fad77` and policy `quantsight-phase3-v1` identify this run.
- Configuration selection used three expanding chronological validation folds of 63 sessions each, with validation origins from January 30 through October 29, 2025. Mean balanced accuracy selected standard Random Forest as the ML headline at **52.77%** and direction persistence as the strongest simple baseline at **53.54%**. Both Random Forest variants used max depth 6 and minimum leaf size 10. Both Logistic Regression variants used `C=0.1`.
- The fixed benchmark froze configuration, fitted weights, and sigmoid calibration before the first forecast origin on October 31, 2025. The November–December demo used monthly walk-forward refits with the same preselected settings. Training labels had to be known strictly before their fit date. All candidates shared the same eligibility, dates, and outcomes within each evaluation.
- Up means a higher next-session close in equivalent share units. Equal or lower closes count as Not Up. The confusion matrix order is actual rows and predicted columns, both `[Not Up, Up]`. Precision, recall, and F1 use Up as the positive class. Brier score is the mean squared probability error. A dash marks an unavailable probability or an undefined metric.

## Fixed benchmark, November 3, 2025 through October 30, 2026

All candidates scored the same **250 of 250** completed sessions, including 131 Up and 119 Not Up outcomes.

| Candidate | Accuracy | Balanced accuracy | Precision | Recall | F1 | Confusion matrix | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| **Random Forest, standard** | **56.00%** | **54.09%** | 54.67% | 93.89% | 69.10% | `[[17, 102], [8, 123]]` | 0.2473 |
| Random Forest, regime-aware | 52.40% | 50.00% | 52.40% | 100.00% | 68.77% | `[[0, 119], [0, 131]]` | 0.2493 |
| Logistic Regression, standard | 50.40% | 48.32% | 51.50% | 91.60% | 65.93% | `[[6, 113], [11, 120]]` | 0.2518 |
| Logistic Regression, regime-aware | 56.00% | 55.09% | 56.07% | 74.05% | 63.82% | `[[43, 76], [34, 97]]` | 0.2511 |
| Always Up | 52.40% | 50.00% | 52.40% | 100.00% | 68.77% | `[[0, 119], [0, 131]]` | — |
| **Direction persistence** | **46.40%** | **46.28%** | 48.85% | 48.85% | 48.85% | `[[52, 67], [67, 64]]` | — |
| Training majority | 52.40% | 50.00% | 52.40% | 100.00% | 68.77% | `[[0, 119], [0, 131]]` | — |
| Technical rule | 46.00% | 46.63% | 47.83% | 33.59% | 39.46% | `[[71, 48], [87, 44]]` | — |

Regime inputs changed balanced accuracy by **+6.77 percentage points** for Logistic Regression and **−4.09 points** for Random Forest. The higher benchmark score for regime-aware Logistic Regression did not replace the validation-selected headline.

## Walk-forward demo, November 2 through December 2, 2026

All candidates scored the same **21 of 21** available completed sessions through December 1, including 9 Up and 12 Not Up outcomes. December 2 had no cached close and contributes no outcome, correctness mark, or metric denominator.

| Candidate | Accuracy | Balanced accuracy | Precision | Recall | F1 | Confusion matrix | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| **Random Forest, standard** | **42.86%** | **48.61%** | 42.11% | 88.89% | 57.14% | `[[1, 11], [1, 8]]` | 0.2584 |
| Random Forest, regime-aware | 38.10% | 44.44% | 40.00% | 88.89% | 55.17% | `[[0, 12], [1, 8]]` | 0.2621 |
| Logistic Regression, standard | 42.86% | 50.00% | 42.86% | 100.00% | 60.00% | `[[0, 12], [0, 9]]` | 0.2618 |
| Logistic Regression, regime-aware | 42.86% | 50.00% | 42.86% | 100.00% | 60.00% | `[[0, 12], [0, 9]]` | 0.2668 |
| Always Up | 42.86% | 50.00% | 42.86% | 100.00% | 60.00% | `[[0, 12], [0, 9]]` | — |
| **Direction persistence** | **42.86%** | **41.67%** | 33.33% | 33.33% | 33.33% | `[[6, 6], [6, 3]]` | — |
| Training majority | 42.86% | 50.00% | 42.86% | 100.00% | 60.00% | `[[0, 12], [0, 9]]` | — |
| Technical rule | 38.10% | 36.11% | 25.00% | 22.22% | 23.53% | `[[6, 6], [7, 2]]` | — |

The selected Random Forest was correct on 9 of 21 sessions. It flagged 16 of those forecasts as low confidence, and they all remain in the scores. A replay using the December 1 inputs gave December 2 an estimated **53.30% probability of Up**, flagged **low confidence**. There is no pre-open issuance record for this estimate. Replacing one input at a time with its training median gave the largest absolute probability changes for 20-session momentum (+0.40 points as observed), RSI (−0.40 points), and the latest daily return (+0.27 points). These are model sensitivities under that replacement rule.

## Accuracy by regime for the selected Random Forest

| Condition at forecast origin | Benchmark n | Benchmark accuracy | Demo n | Demo accuracy |
| --- | ---: | ---: | ---: | ---: |
| Bullish | 130 | 58.46% | 0 | — |
| Bearish | 23 | 56.52% | 19 | 42.11% |
| Sideways | 97 | 52.58% | 2 | 50.00% |
| High volatility | 38 | 57.89% | 17 | 47.06% |
| Normal volatility | 212 | 55.66% | 4 | 25.00% |

The volatility groups overlap the trend groups. Some demo groups are very small, and the two sideways sessions both closed Not Up. This is a single-stock evaluation. The results show mixed effects from regime features and do not establish consistent predictive improvement. Historical replay uses one available provider snapshot with the project's conservative publication cutoff. Detailed intraday release timing and past provider revisions were not observed.

## Local evidence and tests

- The Git-ignored `.quantsight/phase3-aapl/` directory contains the benchmark and demo prediction rows, scorecards, regime breakdowns, and provenance. Prediction rows include forecast date, target date, fit cutoff, actual move, and correctness. The benchmark and demo metrics were independently reproduced from those rows with scikit-learn.
- The full suite passed **43 tests, 0 failed**. Coverage includes embargoed validation, frozen benchmark models, outcome mutation, month-boundary replay, pre-open forecast issuance, confidence boundaries, split handling, and metric edge cases.
