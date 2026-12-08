# Results scorecard

**Status — Awaiting official evaluation.** All official performance fields remain **Pending** until the strategy and evaluation configuration are reviewed, frozen, and signed off; the authorized official run is completed; and its output is independently reconciled. The historical records and synthetic dry-run below are retained for traceability only and are not official evaluation results.

## 1. Official evaluation requirements and configuration record

| Requirement | Required scope / recorded value | Official status |
|---|---|---|
| Evaluation window | Last **21 completed U.S. trading sessions** before the authorized final run; record the exact first and last sessions and the full session list | Pending final run |
| Stock universe | **AAPL, MSFT, NVDA, AMZN, TSLA**; **SPY** is the market-context / benchmark reference as defined in the frozen protocol | Retained requirement; freeze pending |
| Sample size | Report distinct scored stock-session calls and distinct sessions for each model. The scorecard guidance requires an explanation if fewer than **30 calls** are scored. A complete 5-stock × 21-session panel would contain **105 calls per model**; do not combine models to conceal missing coverage | Pending official output |
| Starting capital | **$10,000 per strategy/model** is the amount recorded in the supplied synthetic dry-run files; confirm and freeze for the official run | Pending configuration freeze |
| Allocation | **$2,000 per stock** across the five-stock universe is recorded in the supplied synthetic dry-run files; confirm whether equal-weight allocation is the approved official method | Pending configuration freeze |
| Trading costs | Record the approved transaction-cost rate per side, slippage per side, and any other applicable fees. The supplied synthetic fixture uses **0.10% transaction cost per side** and **0.00% slippage per side**; these are dry-run inputs, not proof of approved official costs | Pending configuration freeze |
| Net profit/loss | Report strategy and benchmark net profit/loss **after applicable costs**, using the same period, starting capital, allocation basis, and cost assumptions | Pending official output |
| Data source and snapshot | Record the actual approved provider/feed, snapshot identifiers, data cutoff, and time zone. The proposed Alpaca Basic source in `STRATEGY.md` remains subject to verification | Pending |
| Strategy/model version | Record the reviewed frozen strategy version, commit/tag, model versions, parameters, and configuration used in the official run | Pending |
| Run timestamp and cutoff | Record the official run timestamp with time zone and the last fully available market-data session / snapshot cutoff | Pending |

The two-condition win definition remains: (1) positive strategy net return after approved costs, **and** (2) strategy net return strictly greater than the net buy-and-hold benchmark return over the same evaluation period. Both conditions must be reported separately. Do not change frozen rules or model parameters after observing official results.

## 2. Official results

| Field | Official result |
|---|---|
| Date range tested; first and last U.S. trading session | **Pending** |
| Exact completed sessions included | **Pending** |
| Run timestamp and data cutoff, including time zones | **Pending** |
| Number of distinct scored stock-session calls per model | **Pending** |
| Number of distinct sessions, coverage, missing calls, and exclusions | **Pending** |
| Stocks and market proxy | AAPL, MSFT, NVDA, AMZN, TSLA; SPY market context |
| Approved data source and snapshot IDs | **Pending** |
| Frozen strategy/model version and commit/tag | **Pending** |
| Starting capital and allocation | **Pending configuration freeze** |
| Approved transaction costs, slippage, and other costs | **Pending configuration freeze** |
| Correct calls and directional accuracy | **Pending** |
| Strategy net profit/loss and net return after approved costs | **Pending** |
| Buy-and-hold benchmark net profit/loss and net return after approved costs | **Pending** |
| Strategy minus benchmark net return, percentage points | **Pending** |
| Positive net strategy return condition | **Pending** |
| Outperformed net buy-and-hold benchmark condition | **Pending** |
| Overall result under the approved two-condition definition | **Pending** |

## 3. Previously documented historical and exploratory evaluations

**Provenance: previously documented repository results.** The figures and date mappings below are reproduced from the supplied previous scorecard. The linked project documentation references are retained; their current contents and the original run artifacts were not independently checked in this revision. They are retained as historical records; they have **not** been independently recalculated from the original prediction-level artifacts as part of the current synthetic CSV review. These evaluations report directional results and do not establish a net-return comparison against buy-and-hold.

| Previously recorded evaluation | Model | Scored target dates | Correct / scored | Directional accuracy |
|---|---|---|---:|---:|
| AAPL matched validation | Phase 3 Random Forest recipe | Jan 31–Oct 30, 2025 | 103 / 189 | 54.50% |
| AAPL matched validation | Optimized Logistic Regression | Jan 31–Oct 30, 2025 | 109 / 189 | 57.67% |
| AAPL historical benchmark | Original Random Forest | Nov 3, 2025–Oct 30, 2026 | 140 / 250 | 56.00% |
| AAPL walk-forward demo | Original Random Forest | Nov 2–Dec 1, 2026 | 9 / 21 | 42.86% |
| Five-stock exploratory benchmark | Optimized Logistic Regression | Nov 3, 2025–Oct 30, 2026 | 640 / 1,250 | 51.20% |
| Five-stock exploratory benchmark | Fixed Random Forest | Nov 3, 2025–Oct 30, 2026 | 637 / 1,250 | 50.96% |
| Five-stock exploratory demo | Optimized Logistic Regression | Nov 2–Dec 1, 2026 | 43 / 105 | 40.95% |
| Five-stock exploratory demo | Fixed Random Forest | Nov 2–Dec 1, 2026 | 50 / 105 | 47.62% |

The archived five-stock demo preset extended through Dec 2, 2026, but the cited snapshot had no Dec 2 outcome; therefore, the scored target-date range ended Dec 1. Each five-stock demo row represents 105 stock-session calls across the same 21 completed dates. The historical scorecard and supporting references are:

- [README — Methodology and results](README.md#methodology-and-results)
- [Phase 3 verification](docs/phase-3-verification.md)
- [Phase 4.1 multi-stock verification plan and results](docs/superpowers/plans/2026-12-03-quantsight-multi-stock.md)

These links are documentation references, not evidence that the old results have been re-run in the current official evaluation.

## 4. Synthetic dry-run record — separate from official evaluation

**SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS.** No model was fitted. The following reconciliation is included directly in this scorecard; no separate dry-run document is required. Independent checks concern only the supplied synthetic files, not historical or official performance.

### 4.1 Source files reviewed

- `summary_scorecard.csv`
- `prediction_ledger.csv`
- `synthetic_predictions.csv`
- `synthetic_prices.csv`
- `daily_portfolio.csv`
- `benchmark_daily.csv`
- `benchmark_performance.csv`
- `trade_ledger.csv`
- `low_confidence.csv`
- `exclusions.csv`

### 4.2 Dry-run scope and recorded inputs

| Field | Supplied synthetic fixture |
|---|---|
| Target date range | Jan 2–Feb 3, 2025 |
| Distinct completed sessions | 21 |
| Session dates | 2025-01-02, 2025-01-03, 2025-01-06, 2025-01-07, 2025-01-08, 2025-01-10, 2025-01-13, 2025-01-14, 2025-01-15, 2025-01-16, 2025-01-17, 2025-01-21, 2025-01-22, 2025-01-23, 2025-01-24, 2025-01-27, 2025-01-28, 2025-01-29, 2025-01-30, 2025-01-31, 2025-02-03 |
| Stock universe | AAPL, MSFT, NVDA, AMZN, TSLA |
| Predictions | 105 per model; 210 prediction-ledger rows across both models |
| Starting capital | $10,000 per model |
| Allocation | $2,000 per stock (five equal initial allocations) |
| Transaction cost | 0.10% per side, as recorded in the fixture |
| Slippage | 0.00% per side, as recorded in the fixture |
| Run timestamp | Dec 8, 2026, 12:00 UTC |
| Model version | `synthetic-independent-random-signal-v1` |
| Data source label | `SyntheticFixture/seed-12092026` |
| Fit/selection cutoff fields | Per-row fields are present; latest recorded cutoff is Jan 31, 2025 |
| Authoritative market-data snapshot cutoff | Not established by these synthetic files |

The 105-call count per model equals five stocks × 21 target sessions. The current project scorecard says to explain any result with fewer than 30 scored calls; this dry-run has more than 30 per model. This does not replace the official run's coverage and eligibility checks.

### 4.3 Directional accuracy — independently recalculated from supplied CSVs

Formula: `correct predictions / scored predictions × 100`.

| Model | Correct | Scored | Recalculated accuracy | Summary scorecard value |
|---|---:|---:|---:|---:|
| Optimized Logistic Regression | 54 | 105 | 51.43% | 51.43% |
| Random Forest | 49 | 105 | 46.67% | 46.67% |

The prediction-ledger counts, distinct sessions and stock coverage were independently rechecked against the supplied CSVs and reconcile with the summary scorecard. All 105 rows per model are marked scoring-eligible and timing-eligible; `exclusions.csv` is empty. However, the `issued_at` field is blank for the prediction records, so prediction issuance timing cannot be independently established from these files.

### 4.4 Net portfolio results and transaction costs

The net profit/loss and returns below are retained from the supplied synthetic scorecard and prior reconciliation. The ending values, net profit/loss and transaction-cost totals were independently rechecked against the daily strategy and benchmark CSVs in this revision. The benchmark figures are from `benchmark_performance.csv` and the daily benchmark records. Dollar values are shown to the nearest cent; underlying CSV values contain additional precision.

| Metric | Optimized Logistic Regression | Random Forest |
|---|---:|---:|
| Starting capital | $10,000.00 | $10,000.00 |
| Strategy ending value | $9,879.88 | $9,762.94 |
| Strategy net profit/loss | **-$120.12** | **-$237.06** |
| Strategy net return | -1.20% | -2.37% |
| Strategy transaction costs | $200.01 | $210.15 |
| Benchmark ending value | $9,742.73 | $9,742.73 |
| Benchmark net profit/loss | **-$257.27** | **-$257.27** |
| Benchmark net return | -2.57% | -2.57% |
| Benchmark transaction costs | $19.74 | $19.74 |
| Total strategy + benchmark costs | $219.75 | $229.89 |
| Strategy minus benchmark return | +1.37 percentage points | +0.20 percentage points |

The strategy net profit/loss values are already after the strategy transaction costs recorded by the fixture; the benchmark net profit/loss values are after the benchmark transaction costs. Do not subtract the displayed costs a second time.

### 4.5 Trade-level results — distinct from directional accuracy

| Metric | Optimized Logistic Regression | Random Forest |
|---|---:|---:|
| Completed trades | 50 | 53 |
| Winning trades | 24 | 23 |
| Losing trades | 26 | 30 |
| Break-even trades | 0 | 0 |
| Trade win rate | 48.00% | 43.40% |
| Sum of trade-ledger net profit/loss | -$120.12 | -$237.06 |

Trade win rate is not directional accuracy. The `correct` field in the trade ledger tracks prediction correctness; winning trades are counted from positive trade net profit/loss.

### 4.6 Synthetic two-condition test

The project win definition requires both a positive strategy net return after costs and a strictly higher net return than buy-and-hold over the same period.

| Condition | Optimized Logistic Regression | Random Forest |
|---|---|---|
| Positive strategy net return | Fail: -1.20% | Fail: -2.37% |
| Outperformed net benchmark | Pass: +1.37 pp | Pass: +0.20 pp |
| Both conditions satisfied | **No** | **No** |

This is a synthetic dry-run outcome only. It is not an official pass/fail determination.

### 4.7 Limitations and items requiring clarification

1. **No model fitted.** The model-version and policy fields explicitly identify a synthetic independent random signal and state that no model was fitted.
2. **Confidence thresholds unavailable.** The `threshold` and `low_confidence` fields are unavailable in the prediction ledger. The low-confidence summary classifies all 210 predictions as `threshold_unavailable`; no low/not-low split can be assessed.
3. **Prediction issuance timestamp missing.** `issued_at` is blank, so pre-open issuance timing cannot be verified from this ledger.
4. **Market-data cutoff not established.** Fit and selection cutoffs are present per row, but the files do not establish an authoritative provider snapshot cutoff for market data.
5. **Costs are fixture assumptions.** The 0.10% per-side transaction cost and 0.00% per-side slippage are values in the synthetic CSVs. `STRATEGY.md` says the final execution/cost setup is pending technical review and sign-off; do not describe these as officially approved costs.
6. **Official configuration not frozen.** Starting capital, allocation, data source, strategy/model version, execution rules, and costs must be confirmed in the reviewed frozen strategy before an official run.

## 5. Reconciliation and reporting notes

- Directional accuracy is `correct predictions / scored predictions × 100`. Do not confuse directional accuracy with trading win rate.
- Trading win rate is winning completed trades divided by completed trades; report it separately if required by the frozen protocol.
- Pending or missing outcomes must not enter the directional-accuracy denominator. Reconcile correct + incorrect = scored calls.
- If fewer than 30 calls are scored, report the count and reason. Also report per-stock and per-session coverage and all exclusions.
- Strategy and benchmark must use the same evaluation period, starting capital, allocation basis, and approved cost assumptions.
- If compounded daily returns are the approved method, calculate cumulative return as the product of `(1 + daily return)` minus 1, not by simply adding daily returns.
- Historical and synthetic records must remain clearly labeled and separate from official evaluation results.
- Educational project; not investment advice. Profitability and predictive accuracy are not guaranteed.
