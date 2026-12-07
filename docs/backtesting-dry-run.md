# Issue #4 portfolio dry run

**SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS**

This is an academic implementation check for December 8, 2026. It is not a
measurement of QuantSight's predictive performance, not an official evaluation,
and must not be copied into the official fields in `RESULTS.md`.

## Run it again

From the repository root, using the installed Windows virtual environment:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py
```

The script refuses to replace files in a non-empty output folder. It writes the
CSV records to `outputs/backtesting-dry-run/`. To reproduce into a separate
folder instead:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py --output-dir "$env:TEMP\quantsight-backtesting-dry-run-repeat-20261208"
```

The exact check run on December 8 used those two commands, once per folder.
The repeat produced 10 CSV files that matched the first run byte-for-byte.
No live market data, credentials, official data, or model artifacts were used.
After retaining all per-stock daily fields, the default folder was deliberately
regenerated with:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py --overwrite
```

The final byte-for-byte repeat used:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py --output-dir "$env:TEMP\quantsight-backtesting-dry-run-repeat-final-20261208"
```

## Dates and synthetic dataset

- Evaluation sessions: **January 2 through February 3, 2025**, 21 valid U.S.
  trading sessions selected by `quantsight.sessions.sessions`.
- Stocks: AAPL, MSFT, NVDA, AMZN, TSLA; USD 2,000 initial cash allocation each.
- Starting portfolio: USD 10,000. SPY was not traded or used to generate these
  fixtures.
- Synthetic snapshot reference: `synthetic-fixture-seed-12092026-v1` (per-stock
  snapshot IDs append the ticker).
- Synthetic generator seed: `12092026`. It makes positive raw OHLC bars using
  seeded, bounded price shocks; synthetic Up/Not Up calls are generated
  independently of those shocks. The synthetic outcome label is whether the
  synthetic target close is above the prior session's synthetic close.
- There are 105 calls per model (five tickers × 21 sessions), 210 calls total.
  Both `optimized_logistic_regression` and `random_forest` are labels for
  independently generated synthetic calls; neither model was fitted or run.
- Each call is labeled `historical_reconstruction` because the module requires
  an eligible origin before the target open. The origins are the prior valid
  exchange sessions; fit and selection cutoff fields are synthetic fixture
  metadata, not model training evidence.
- Synthetic probabilities are recorded. Model thresholds are left unavailable
  because no applicable fitted model or approved saved threshold was used.
  The module therefore reports low-confidence classification as unavailable;
  it does not invent a threshold.
- Run label timestamp: **2026-12-08 12:00 UTC (20:00 Asia/Manila)**, a fixed
  timestamp in the script so output records are repeatable.
- Environment: Windows, Python 3.12.16, project `.venv`.
- Repository base revision: `5f97733af4092de47a83ecc7bc9b02e560aa4a8b`.
  The profitability module and dry-run script were untracked working-tree files
  during this run, so the base revision alone does not reproduce the code; use
  the checked-out working tree and the seed above.

The generated inputs and every output CSV carry the exact run label shown at
the top of this report. Reproducibility depends on the project calendar and
installed Python environment as well as the fixed seed.

## Configuration applied

The script passed the actual `ProfitabilityConfig` and synthetic snapshots to
`quantsight.profitability.run_profitability`:

- USD 10,000 starting capital; USD 2,000 per stock, independently compounded.
- Fractional shares, no leverage, short sales, or interest on cash.
- A 0.10% transaction cost per purchase and sale; zero additional slippage.
- Existing synthetic `predicted_up` values are used without a second threshold
  calculation. Up signals buy at the target open and sell at its close; Not Up
  signals remain in cash.
- Equal-weight buy-and-hold uses the same five allocations, period, and costs.
- No splits or dividends are generated in this fixture. Threshold-based
  confidence cannot be classified because synthetic thresholds are unavailable.

These are simulated assumptions and generated fixture values, not observations
about future returns or the behavior of either model.

## Results

The table reports the two model-labeled synthetic runs separately. Amounts are
USD; returns and accuracy are percentages. Costs include the transaction costs
for that strategy and its matching benchmark.

| Measure | Synthetic primary: optimized Logistic Regression | Synthetic comparison: Random Forest |
| --- | ---: | ---: |
| Scored calls / correct calls | 105 / 54 | 105 / 49 |
| Directional accuracy | 51.4286% | 46.6667% |
| Excluded or unscored calls | 0 | 0 |
| Completed trades | 50 | 53 |
| Winning / losing / break-even trades | 24 / 26 / 0 | 23 / 30 / 0 |
| Trade win rate | 48.0000% | 43.3962% |
| Strategy ending capital | $9,879.88 | $9,762.94 |
| Strategy transaction costs | $200.01 | $210.15 |
| Strategy net profit/loss | −$120.12 | −$237.06 |
| Strategy net return | −1.2012% | −2.3706% |
| Benchmark ending capital | $9,742.73 | $9,742.73 |
| Benchmark transaction costs | $19.74 | $19.74 |
| Benchmark net profit/loss | −$257.27 | −$257.27 |
| Benchmark net return | −2.5727% | −2.5727% |
| Excess return | +1.3715 percentage points | +0.2021 percentage points |
| Strategy positive-return condition | False | False |
| Benchmark-outperformance condition | True | True |
| Overall two-condition result | **False** | **False** |

There are **zero exclusion records** and zero unscored predictions. All 210
synthetic calls have a known synthetic outcome and eligible fixture timing.
The breakdown assigns all 210 predictions to `threshold_unavailable` groups
(105 per model); these are not treated as low or ordinary confidence.

Neither strategy produced a positive return. Each finished above the
same-period benchmark, but that does not satisfy the two-part win rule because
the positive-return condition failed. These outcomes are generated by the
seeded fixtures and say nothing about real model performance.

## Independent reconciliation and test evidence

The script re-computes metrics from the returned prediction, trade, daily, and
benchmark ledgers before writing files. It checked scored/correct counts,
trade outcomes and costs, daily strategy ending balances, benchmark ending
balances and costs, and both returns and excess return. All checks passed for
both model labels. The second run's 10 CSV files matched the first run byte for
byte.

After adding the dry run, this command passed **22/22** profitability tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_profitability.py -v
```

The full project suite had previously passed **86/86** after the two
profitability defect corrections. It was not rerun for this dry-run-only
addition. The two corrected defects were (1) floating-point rounding making an
exact inclusive low-confidence boundary appear just outside the band, fixed
with a narrowly bounded numerical tolerance, and (2) a missing opening price
incorrectly invalidating strategy capital even though no purchase occurred,
fixed by retaining that allocation in cash. Regression tests cover exact,
inside, and outside confidence-boundary values and the no-entry cash behavior.

## Output files

Every CSV contains a `run_label` field; each populated row carries the exact
label `SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS`. The exclusions
file has only its labeled schema because no exclusions occurred.

- [`synthetic_prices.csv`](../outputs/backtesting-dry-run/synthetic_prices.csv) — generated OHLCV inputs.
- [`synthetic_predictions.csv`](../outputs/backtesting-dry-run/synthetic_predictions.csv) — generated calls and fixture metadata.
- [`prediction_ledger.csv`](../outputs/backtesting-dry-run/prediction_ledger.csv) — scored predictions and eligibility.
- [`trade_ledger.csv`](../outputs/backtesting-dry-run/trade_ledger.csv) — completed strategy trades and costs.
- [`daily_portfolio.csv`](../outputs/backtesting-dry-run/daily_portfolio.csv) — strategy daily values and returns.
- [`benchmark_daily.csv`](../outputs/backtesting-dry-run/benchmark_daily.csv) — benchmark daily values and returns.
- [`benchmark_performance.csv`](../outputs/backtesting-dry-run/benchmark_performance.csv) — benchmark summary by model label.
- [`exclusions.csv`](../outputs/backtesting-dry-run/exclusions.csv) — exclusion reasons; header-only because none occurred.
- [`low_confidence.csv`](../outputs/backtesting-dry-run/low_confidence.csv) — confidence groups, including unavailable thresholds.
- [`summary_scorecard.csv`](../outputs/backtesting-dry-run/summary_scorecard.csv) — summary fields compatible with Rico's scorecard.

## Limitations

- Random synthetic calls and synthetic price movements are for wiring and
  arithmetic checks only; accuracy is not model predictive performance.
- No production model artifacts, verified thresholds, live forecasts, or
  market data were used. The five-percentage-point rule could not be applied
  without thresholds, so confidence groups remain unavailable.
- The generated period predates the official evaluation window. Its dates must
  not be substituted for the official last-21-session evaluation.
- The fixture has no missing bars, duplicate records, corporate actions, or
  dividends. Those cases remain covered by automated tests or require separate
  real-data validation.
- Profit factor, maximum drawdown, and Sharpe ratio are not reported because
  the approved plan does not define their calculation conventions.
- This run does not freeze or establish official data, model configuration,
  timing policy, or evaluation results. Separate authorization is still
  required for the official evaluation.
