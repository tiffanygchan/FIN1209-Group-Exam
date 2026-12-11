# Profitability evaluation runner

This guide covers validation and eventual use of `scripts/backtesting_evaluation.py`.
The runner reads existing prediction records and an existing SQLite market cache,
validates them, and calls the tested `quantsight.profitability` module. It does
not train models, create or change predictions, refresh data, or write to the
cache.

**No official evaluation has been run.** Actual-data compatibility remains
unverified until Tiffany and Janelle provide the approved files and the team
confirms that their schemas and provenance match this interface. The command
templates below contain placeholders and are not executable as written.

## Confirmed rules

- Official historical period: the last 21 completed XNYS sessions before the
  documented, timezone-aware `final_run_reference_at`. Session completion uses
  the New York 8:15 p.m. publication cutoff. The end date is derived at run
  preparation time; December 1 is not hard-coded as the evaluation end.
- Five-stock portfolio: USD 10,000 total and USD 2,000 initially allocated to
  each of AAPL, MSFT, NVDA, AMZN, and TSLA. SPY is market context only.
- Long-only, fractional shares, and independent compounding within each stock
  allocation. Buy at the target open and sell at the target close on an eligible
  `predicted_up=True`; remain in cash for `False`.
- Transaction costs are 0.10% of value on each purchase and sale for both the
  strategy and benchmark. Additional slippage is 0%.
- Gross strategy return is produced by a second simulation with the same calls,
  prices, timing, dates, allocation and compounding rules but zero transaction
  costs. Gross return is not calculated by adding fees back to net return.
- The equal-weight buy-and-hold benchmark uses the same source-specific period,
  starting capital, stock allocations, and costs. It buys at the first session
  open and liquidates at the final session close.
- Coverage is `scored predictions / expected predictions * 100`, reported
  separately per exact model and prediction source. The complete historical
  five-stock, 21-session window has 105 expected slots per model. Live forecasts
  use their own separately approved configured period. The denominator comes
  from configured tickers and calendar sessions, never from observed rows.
- Eligible low-confidence predictions remain included. The rule is inclusive:
  `abs(probability_up - ticker/model threshold) <= 0.05`. Missing threshold
  values are unavailable; the runner does not invent them. Existing calls and
  model thresholds are never changed.
- The original December 1 dataset/model configuration must remain unchanged.
  Official execution requires a separately frozen updated snapshot and its
  reference, checksum, and snapshot IDs. Janelle's December 3 verification
  snapshot is a separate artifact and is not the official updated snapshot.

### Dashboard confidence boundary discrepancy

The profitability implementation follows the confirmed inclusive boundary.
The existing dashboard currently marks low confidence with
`abs(probability - threshold) < 0.05`, which excludes a value exactly 0.05 away.
That is a boundary discrepancy only; this runner preserves the saved prediction
call and does not modify dashboard behavior or model thresholds. Tiffany's
inclusive definition governs the profitability report. The dashboard owner
should align its display separately if the team wants both views to match.

## Coverage and prediction counts

For each model/source group:

```text
expected = configured ticker count * configured XNYS session count
coverage (%) = scored / expected * 100
```

| Count | Meaning |
|---|---|
| Expected | Full configured ticker/session grid for that source. |
| Supplied | Unique prediction rows found inside the grid. Duplicate ticker/date/model/source keys block validation. |
| Eligible | Supplied rows that pass the existing source-specific timing checks. |
| Scored | Eligible rows with a known outcome. Eligible low-confidence rows count. |
| Missing | Expected grid slots with no supplied row. |
| Excluded | Supplied rows that fail timing eligibility. |
| Unscored | Eligible rows without a known outcome. |

Missing, excluded, and unscored slots remain reflected in the denominator;
coverage and directional accuracy are separate. Directional accuracy is
`correct / scored`, and is unavailable when `scored` is zero. For the complete
historical period, expected is 5 * 21 = 105 per model. The configured session
period for live forecasts must be supplied and approved separately.

## What blocks a run, warns, or excludes a row

- **Blocking validation errors:** missing/unreadable/malformed cache or CSV,
  incompatible cache schema, checksum/snapshot mismatch, missing required
  fields, duplicate keys, unavailable exact model IDs, wrong model versions,
  unsupported source, invalid evaluation dates, unverifiable/mismatched actual
  outcomes, or historical accuracy reference mismatch. Validation-only returns
  structured JSON and exit code 2. A failed validation prevents output creation.
- **Warnings:** missing prediction slots, timing-ineligible rows, unavailable
  ticker/model thresholds, or price gaps. These do not always block readiness,
  but missing required exits or valuations make affected financial results
  incomplete. A missing strategy entry leaves that stock allocation in cash.
- **Record exclusions:** timing-ineligible predictions are retained in the
  ledgers/exclusions with their reasons and remain represented in expected
  coverage. Missing prediction slots appear as missing exclusions. Exclusions
  are not silently counted as scored.

The runner opens an existing SQLite cache in read-only mode and does not create
a missing database. Cache validation checks the `bars`, `coverage`, and `splits`
tables. The cache is the existing project's interface and is not a new data
format.

## Required actual input files

### Market cache (from Janelle)

`--cache` must identify the separately frozen official updated SQLite snapshot.
It must contain:

- `bars(symbol, session, open, high, low, close, volume, fetched_at)`
- `coverage(symbol, session, checked_at)`
- `splits(id, symbol, session, processed_on, ratio)`

Tiffany/Janelle must supply its approved snapshot reference, exact file, SHA-256,
snapshot IDs for all five stocks and SPY context, and snapshot cutoff metadata.
The old December 1 snapshot must be preserved. The December 3 verification
snapshot must be labeled separately and must not be silently substituted.

### Existing prediction records (from Janelle/model owner)

`--predictions` is a CSV of already-existing per-stock, per-session records.
Required columns:

```text
ticker, origin_date, target_date, model, predicted_up, actual_up, source_type,
issued_at, fit_cutoff, selection_cutoff, snapshot_id, model_version
```

Include `probability_up` and the applicable ticker/model `threshold` when
available. The runner checks identifiers and preserves the existing
`predicted_up`; it neither retrains nor regenerates signals. `source_type` must
be exactly `historical_reconstruction` or `live_forecast`.

Live `issued_at` must precede the target open. Historical records need the
existing fit/selection/origin/cutoff fields to pass the exchange calendar and
data-availability rules. It is **unverified** whether existing records cover
the newly required rolling 21-session historical window; Janelle must confirm
coverage and provide a dated export. The existing December 1 and December 3
snapshots are not evidence that the records cover the final rolling window.

### Historical accuracy reference (from Janelle)

Official validation requires a per-prediction historical accuracy CSV with:

```text
ticker, origin_date, target_date, model, source_type, predicted_up, actual_up, correct
```

The runner matches rows by ticker, origin date, target date, exact model, and
source. It checks prediction, outcome, and correctness fields. Missing rows,
duplicate keys, or conflicting labels block official readiness. An aggregate
accuracy percentage alone cannot identify which records disagree.

### Frozen configuration (approved by Tiffany)

The JSON file supplies at minimum:

- `evaluation_kind`, `run_id`, `run_label`, `configuration_version`, and
  `data_snapshot_reference`;
- `starting_capital`, `allocations`, `transaction_cost_rate`, `slippage_rate`,
  and `confidence_band`;
- exact `primary_model` / `comparison_model` IDs, per-ticker versions in
  `model_versions_by_ticker` (or the legacy flat `model_versions` mapping for
  older configurations), and `model_thresholds` keyed first by ticker then
  exact model ID;
- `expected_periods_by_source`, each with `start_date`, `end_date`, and
  `session_count` (historical must equal the rolling last-21 window; live is
  separately approved/configured);
- `final_run_reference_at` with timezone, required for official configuration;
- `snapshot_start`, `snapshot_end`, timezone-aware `snapshot_as_of`,
  `data_cutoff_at`, `approved_cache_sha256`, and `expected_snapshot_ids`;
- `official_evaluation_authorized: true` only after separate final approval.

For an official run, the runner verifies five tickers and USD 2,000 per ticker,
USD 10,000 total, 0.001 transaction rate, zero extra slippage, and a 0.05
confidence band. Exact model IDs, versions, per-ticker thresholds, snapshot,
live coverage dates, and authorization must be filled from approved artifacts,
not guessed.

### Model version configuration

The runner supports three version mapping formats:

- Legacy `model_versions`: model ID to one version string, when all tickers
  share the same approved model version.
- `model_versions`: model ID to a nested ticker-to-version map, for
  ticker-specific versions.
- `model_versions_by_ticker`: ticker to a nested model-ID-to-version map,
  also for ticker-specific versions.

When `model_versions_by_ticker` is supplied, it is authoritative. The runner
does not fall back to `model_versions` for a missing ticker/model pair. When
only nested `model_versions` is supplied, the runner likewise requires the
exact model/ticker pair and does not substitute another ticker's version. Every
prediction must match the configured exact model and ticker version; missing or
mismatched versions fail validation. The reproducibility manifest records the
provided mapping forms.

All version values must come from approved frozen artifacts.
This compatibility support does not change trained models,
prediction calls, thresholds, or evaluation outcomes.

## Validation-only command template

Use validation first; it does not calculate returns or create output files.
Replace every angle-bracket value with a path/reference confirmed by Tiffany
and Janelle. It is intentionally not executable until placeholders are filled.

```powershell
.\.venv\Scripts\python.exe -m scripts.backtesting_evaluation `
  --cache "<JANELLE_APPROVED_FROZEN_UPDATED_CACHE_PATH>" `
  --predictions "<JANELLE_EXISTING_PREDICTIONS_FOR_CONFIGURED_PERIODS.csv>" `
  --config "<TIFFANY_APPROVED_FROZEN_CONFIG.json>" `
  --historical-accuracy-reference "<JANELLE_DATED_HISTORICAL_ACCURACY_RECORDS.csv>" `
  --output-dir "<NEW_VALIDATION_OUTPUT_PATH_NOT_YET_CREATED>" `
  --validate-only
```

Exit code 0 means blocking checks passed; exit code 2 means validation is not
ready. Both outcomes produce a JSON readiness report. Validation does not
require official execution authorization and does not make an official result.

## Eventual official evaluation command template

Do not run this until Tiffany separately authorizes the evaluation after the
configuration freeze. Every placeholder must be replaced with a confirmed
value; the configuration itself must include all frozen metadata and explicit
authorization. The CLI confirmation is a second safeguard.

```powershell
.\.venv\Scripts\python.exe -m scripts.backtesting_evaluation `
  --cache "<JANELLE_APPROVED_FROZEN_UPDATED_CACHE_PATH>" `
  --predictions "<JANELLE_EXISTING_PREDICTIONS_FOR_CONFIGURED_PERIODS.csv>" `
  --config "<TIFFANY_APPROVED_FROZEN_CONFIG.json>" `
  --historical-accuracy-reference "<JANELLE_DATED_HISTORICAL_ACCURACY_RECORDS.csv>" `
  --output-dir "<NEW_OFFICIAL_OUTPUT_DIRECTORY_NOT_YET_CREATED>" `
  --confirm-official-evaluation
```

The runner refuses to overwrite output folders and requires a clean committed
source revision for official calculations. It also prevents synthetic output
from being written to an official-looking directory.

## Outputs for Rico

Each model and source receives independent strategy, gross simulation,
benchmark, counts, and scorecard rows. The new output directory contains:

- `summary_scorecard.csv`: gross/net strategy P&L and returns, benchmark P&L,
  costs/return, excess return, directional accuracy, coverage, all supporting
  counts, trade counts, low-confidence counts, and completeness fields;
- `prediction_ledger.csv`, `trade_ledger.csv`, `exclusions.csv`;
- `daily_portfolio.csv`, `benchmark_daily.csv`, `benchmark_performance.csv`;
- `low_confidence.csv`;
- `reproducibility_manifest.json`, with input hashes, snapshot reference/IDs,
  source periods, run reference, code revision, dirty state, environment, and
  output checksums.

The code revision in the manifest is the Git `HEAD` at execution time; it does
not claim to be the final tested commit. `source_revision_is_final_test_commit`
is false. To recalculate an output checksum:

```powershell
Get-FileHash -Algorithm SHA256 "<OUTPUT_DIRECTORY>\summary_scorecard.csv"
```

Maximum drawdown remains optional. Profit factor and Sharpe ratio conventions
have not been defined, so the runner does not invent them.

## Reconcile historical directional accuracy

The runner uses saved `predicted_up` calls and validates supplied `actual_up`
labels against outcomes built from the read-only split-consistent market
snapshot. It then compares historical per-prediction records against the
accuracy-reference CSV using the exact identity key above. Review the validation
report's `actual_outcome_status`, `accuracy_reference_status`, checked/matched
counts, and mismatch lists. Then compare scorecard scored/correct/incorrect
counts and accuracy with the existing historical report, using the exact model,
source, and period. Any disagreement blocks official validation pending
resolution. Aggregate-only accuracy reports require a per-prediction export
from Janelle for record-level reconciliation.

## Current verification boundary

Development tests use synthetic cache and prediction fixtures only. No actual
cache, actual rolling-window predictions, threshold package, or historical
accuracy export has been verified in this branch. Accordingly, this guide does
not claim actual-data compatibility or report official profitability figures.
