# Results scorecard

**Status — Awaiting official evaluation.** Complete the official fields after the rules in [STRATEGY.md](STRATEGY.md) are reviewed and frozen, the official run is complete, and the run output is reconciled.

## Test details

| Field | Official result |
| --- | --- |
| Date range tested, first and last U.S. trading session | Pending. Use the last 21 completed U.S. trading sessions before the final run and report their exact dates. |
| Run timestamp and data cutoff | Pending. Record time zones and the last fully available session. |
| Sample size, number of scored calls | Pending. Record distinct scored stock-session calls and distinct sessions. Report coverage and exclusions. |
| Stocks and market proxy | AAPL, MSFT, NVDA, AMZN, and TSLA. SPY provides market context. |
| Data source and snapshot ID | Pending. Alpaca Basic is the approved proposal subject to free-tier verification. Record the actual feed and snapshot. |
| Strategy version tested, commit or tag | Pending. Link the reviewed frozen strategy and record the tested model and configuration. |

## Results

| Field | Official result |
| --- | --- |
| Correct calls and directional accuracy or win rate | Pending. |
| Net strategy profit/loss and return after trading costs | Pending. |
| Net buy-and-hold profit/loss and return over the same period | Pending. |
| Strategy minus buy-and-hold return, in percentage points | Pending. |
| Positive net strategy return condition | Pending. |
| Outperformed the net buy-and-hold benchmark condition | Pending. |
| Overall result under the approved two-condition win definition | Pending. |

## Notes

- If fewer than 30 calls are scored, explain why. Include the count and reason for any missing calls or unscored outcomes.
- Record starting capital, allocation, applicable costs, relevant assumptions, and any overlap with earlier exploratory dates. Both strategies use the same evaluation period and consistent capital and cost assumptions.
- Reconcile the scorecard against the run output and report the actual results. The official results do not change the frozen rules or model parameters.
- Educational project, not financial advice. Profitability and predictive accuracy are not guaranteed.

## Previously recorded historical and exploratory results

These figures are archived directional results. The official result fields above are still open. These evaluations did not report a net-return comparison against buy-and-hold.

| Earlier evaluation | Model | Scored target dates | Correct / scored | Directional accuracy |
| --- | --- | --- | ---: | ---: |
| AAPL matched validation | Phase 3 Random Forest recipe | Jan 31–Oct 30, 2025 | 103 / 189 | 54.50% |
| AAPL matched validation | Optimized Logistic Regression | Jan 31–Oct 30, 2025 | 109 / 189 | 57.67% |
| AAPL historical benchmark | Original Random Forest | Nov 3, 2025–Oct 30, 2026 | 140 / 250 | 56.00% |
| AAPL walk-forward demo | Original Random Forest | Nov 2–Dec 1, 2026 | 9 / 21 | 42.86% |
| Five-stock exploratory benchmark | Optimized Logistic Regression | Nov 3, 2025–Oct 30, 2026 | 640 / 1,250 | 51.20% |
| Five-stock exploratory benchmark | Fixed Random Forest | Nov 3, 2025–Oct 30, 2026 | 637 / 1,250 | 50.96% |
| Five-stock exploratory demo | Optimized Logistic Regression | Nov 2–Dec 1, 2026 | 43 / 105 | 40.95% |
| Five-stock exploratory demo | Fixed Random Forest | Nov 2–Dec 1, 2026 | 50 / 105 | 47.62% |

The archived demo preset extended through December 2, 2026. The snapshot had no December 2 outcome, so the scored range ended December 1. Each five-stock demo row represents 105 stock-session calls across the same 21 dates. See the [README methodology and results](README.md#methodology-and-results), the [Phase 3 verification](docs/phase-3-verification.md), and the [multi-stock verification](docs/superpowers/plans/2026-12-03-quantsight-multi-stock.md) for the original records.
