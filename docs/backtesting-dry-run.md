# Issue #4 portfolio dry run

**SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS**

This is an academic implementation check using generated fixtures. It is not a
measurement of QuantSight's predictive performance, not an official evaluation,
and must not be copied into official result fields in `RESULTS.md`.

## Reproduce the dry run

From the repository root, using the existing Windows virtual environment:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py --overwrite
```

The command writes generated records to `outputs/backtesting-dry-run/`. The
`--overwrite` option was used because this task regenerates the existing tracked
synthetic output files after the reporting changes. To repeat into another
folder without replacing those records:

```powershell
.\.venv\Scripts\python.exe scripts/backtesting_dry_run.py --output-dir "$env:TEMP\qsi4-issue4-final-repeat-20261208" --overwrite
```

Both runs produced 11 CSV files that were byte-for-byte identical. The
deterministic inputs use seed `12092026`; the script makes no network requests
and does not fit a model. A checksum can be checked in PowerShell with:

```powershell
Get-FileHash -Algorithm SHA256 outputs/backtesting-dry-run/summary_scorecard.csv
```

`reproducibility_manifest.csv` contains SHA-256 checksums for each generated
CSV, a combined checksum for `profitability.py` and `backtesting_dry_run.py`,
the full current commit ID, whether the working tree was dirty, Python and
platform versions, configuration/run IDs, dates, seed, and snapshot reference.
The recorded timestamp is a fixed synthetic fixture timestamp so output files
remain byte-for-byte reproducible; it is not the wall-clock invocation time.
The manifest's `output_reference` names the canonical checked-in output folder;
it intentionally does not claim the temporary directory used by a repeat run.
The recorded commit is the repository `HEAD`; the working tree was dirty, so
the source-file checksum is needed to identify the exact code used. It is not a
claim that this uncommitted implementation is the final PR revision.

## Dates, data, and configuration

- Evaluation period: **January 2 through February 3, 2025**, comprising 21
  valid U.S. trading sessions from `quantsight.sessions.sessions`.
- Stocks: AAPL, MSFT, NVDA, AMZN, and TSLA, each starting with USD 2,000 from
  USD 10,000 total. SPY is not traded.
- Source type: `historical_reconstruction`. The additional run label identifies
  the synthetic fixtures; it does not claim these are real historical calls.
- Snapshot reference: `synthetic-fixture-seed-12092026-v1`; per-stock snapshot
  IDs append the ticker.
- All prices, probabilities, prediction signals, and outcomes are synthetic.
  Prediction signals are generated independently of synthetic price changes.
- Transaction costs are 0.10% on each purchase and sale; extra slippage is
  zero. Up calls buy at the target open and sell at its close. Not Up calls stay
  in cash. The benchmark buys at the first open and liquidates at the final
  close with the same per-side cost.
- Optimized Logistic Regression is the primary label; Random Forest is the
  comparison label. No models are fitted and no prediction threshold is
  inferred. Thresholds are deliberately absent from these synthetic calls.
- Historical reconstructions and live forecasts now receive separate
  calculations and reporting groups for each model. The synthetic run itself
  remains separately labeled `SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION
  RESULTS`.

## Results

The figures below come from `summary_scorecard.csv`. Accuracy and trades are
per model/source group; the benchmark is independently reported for each group
using the same five stock allocations and dates.

| Measure | Primary: Optimized Logistic Regression | Comparison: Random Forest |
| --- | ---: | ---: |
| Source | historical reconstruction (synthetic) | historical reconstruction (synthetic) |
| Sample / eligible / scored | 105 / 105 / 105 | 105 / 105 / 105 |
| Correct / incorrect | 54 / 51 | 49 / 56 |
| Scored date range | Jan 2–Feb 3, 2025 | Jan 2–Feb 3, 2025 |
| Directional accuracy | 51.4286% | 46.6667% |
| Excluded or unscored predictions | 0 | 0 |
| Pending / missing outcomes | 0 / 0 | 0 / 0 |
| Completed trades | 50 | 53 |
| Wins / losses / break-even | 24 / 26 / 0 | 23 / 30 / 0 |
| Trading win rate | 48.0000% | 43.3962% |
| Strategy ending capital | $9,879.88 | $9,762.94 |
| Strategy transaction costs | $200.01 | $210.15 |
| Strategy net profit/loss | −$120.12 | −$237.06 |
| Strategy net return | −1.2012% | −2.3706% |
| Benchmark ending capital | $9,742.73 | $9,742.73 |
| Benchmark transaction costs | $19.74 | $19.74 |
| Benchmark net profit/loss | −$257.27 | −$257.27 |
| Benchmark net return | −2.5727% | −2.5727% |
| Excess return | +1.3715 percentage points | +0.2021 percentage points |
| Positive-return condition | False | False |
| Benchmark-outperformance condition | True | True |
| Overall two-condition result | **False** | **False** |

There are zero exclusions. Each model has 105 scored synthetic calls and no
pending or missing outcome labels. No threshold was supplied, so all synthetic
calls are grouped as `threshold_unavailable`; this says nothing about real
model confidence or performance. Both strategies lost money but outperformed
the same-period synthetic benchmark. The overall win condition requires both a
positive strategy return and benchmark outperformance, so it is false for both.

## Reconciliation and test evidence

Before writing files, the script independently reconciles prediction counts,
accuracy, trade counts and outcomes, strategy costs from the trade ledger,
daily strategy costs and ending capital, benchmark costs and ending capital,
net returns, and excess return. Every reconciliation passed for both model
groups in both runs. The 11 generated CSVs matched byte-for-byte.

After the requested implementation changes and dry-run reporting changes, the
focused profitability test command passed **29/29** tests:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_profitability.py -v --basetemp "$env:TEMP\qsi4-pytest-20261208-tiffany-final-2"
```

The complete project suite was not run for this uncommitted revision; the team
reserved that run for the exact final committed PR revision. Earlier suite
results do not certify this revision.

## Files in `outputs/backtesting-dry-run/`

All records are labeled `SYNTHETIC DRY RUN — NOT OFFICIAL EVALUATION RESULTS`.

- `synthetic_prices.csv` — generated synthetic OHLCV price inputs.
- `synthetic_predictions.csv` — generated calls and fixture metadata.
- `prediction_ledger.csv` — model/source-specific predictions, outcomes,
  timing and scoring eligibility.
- `trade_ledger.csv` — executed and unresolved strategy trades with costs.
- `daily_portfolio.csv` — daily strategy values, with per-stock subaccount
  details.
- `benchmark_daily.csv` — daily buy-and-hold values and per-stock records.
- `benchmark_performance.csv` — benchmark summary separated by model/source.
- `exclusions.csv` — exclusions and reasons; header-only because there were
  none in this complete synthetic fixture.
- `low_confidence.csv` — confidence categories by model/source; threshold is
  unavailable for every synthetic call.
- `summary_scorecard.csv` — scorecard-compatible counts, dates, provenance,
  returns, trade metrics, and conditions.
- `reproducibility_manifest.csv` — provenance and checksums for the other ten
  generated CSVs.

## Corrections and pending decisions

- An exact inclusive low-confidence boundary now tolerates only tiny floating
  point representation noise. The prediction signal and configured threshold
  are unchanged; regression tests include boundary values just inside and
  outside the band.
- A missing opening price still leaves the ticker's cash allocation untouched.
  When entry succeeds but the exit cannot be resolved, the position is logged,
  that ticker's allocation is locked from later trades, other ticker accounts
  continue independently, and the portfolio return is marked incomplete.
- Exact configured model identifiers are required. If one is missing, the
  module reports the requested and available names rather than picking an
  alias.
- Live forecasts and historical reconstructions are separate portfolio and
  benchmark groups, including in the prediction/trade ledgers and summaries.
  The synthetic run label is preserved in addition to its source type.
- Gross strategy return and maximum drawdown remain blank because their
  conventions require Tiffany's confirmation. Profit factor and Sharpe ratio
  also remain unreported because their definitions were not approved. No
  convention was guessed.
- These generated prices and calls do not test model quality, corporate
  actions, dividends, production thresholds, or live-data behavior. The run
  does not replace the approved December 1 dataset or establish official
  results. Official evaluation still requires authorization and the frozen
  configuration.
