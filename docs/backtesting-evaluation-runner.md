# Profitability evaluation runner

This document describes the command-line runner for Issue #4. The runner is a
wrapper around `quantsight.profitability.run_profitability`: it validates the
supplied prediction and market-cache files, then calls the tested calculator.
It does not train models, create predictions, change model thresholds, refresh
market data, or write to the market cache.

**An official evaluation has not been run.** The actual approved input paths,
exact model IDs and versions, frozen evaluation dates, thresholds, snapshot
references, and final authorization must be supplied and confirmed by the team.
The templates below contain placeholders and cannot be copied as-is.

## Coverage proposal from Rico — pending Tiffany's confirmation

Coverage is reported separately for each exact model ID and prediction source.
The proposed formula is:

```text
expected predictions = configured stock count × configured source session count
coverage (%) = scored predictions / expected predictions × 100
```

The expected count is taken from the configured source-specific date range and
the U.S. exchange calendar. It is not inferred from the number of rows found.
For example, five stocks and 21 configured sessions would produce 105 expected
predictions for that model/source group; **105 is an example, not a hard-coded
denominator**. Historical reconstructions and live forecasts may have different
configured periods and therefore different denominators.

Counts have these definitions:

| Field | Definition |
|---|---|
| Expected | Configured stock tickers multiplied by configured exchange sessions for this source. |
| Supplied | Unique input rows for the exact model/source and configured ticker/session grid. Duplicate keys fail validation; they cannot increase this count. |
| Eligible | Supplied rows that pass the existing source-specific timing rules. |
| Scored | Eligible rows with a known `actual_up` outcome. Eligible low-confidence rows are included when the outcome is known. |
| Missing | Expected ticker/session rows with no supplied record. |
| Excluded | Supplied unique rows that fail timing eligibility. Such rows are also reported in the prediction ledger/exclusions with a reason. |
| Unscored | Eligible rows whose outcome is unavailable. |

Coverage and directional accuracy are distinct. Coverage uses **scored / expected**.
Directional accuracy uses **correct / scored** and is unavailable when there are
no scored records. The existing profitability summary expresses accuracy as a
fraction from 0 to 1; coverage is expressed as a percentage from 0 to 100.
Timing-ineligible records remain in the expected denominator and supplied
count, but not in eligible or scored counts. They increment the excluded count
and retain their timing reason. Missing expected records also remain in the
denominator, increment the missing count, and appear in the exclusions. Thus
neither an ineligible nor a missing prediction can increase coverage.

### Validation errors, warnings, and exclusions

- **Blocking validation errors** mean the runner cannot safely calculate from
  the supplied inputs. Examples include missing required columns/tables,
  duplicate prediction keys, an unknown source, unavailable exact model IDs,
  out-of-period records, inconsistent cache or prediction snapshot IDs, a
  cache checksum mismatch, or an invalid configured session count. The
  validation-only command exits with code 2, and evaluation does not proceed.
- **Warnings** describe issues that can be reported without changing the
  supplied predictions. Missing expected prediction rows, timing-ineligible
  records, and missing or invalid market bars are reported here. Warnings do
  not by themselves block execution. Missing prices can still make the
  affected portfolio or benchmark result incomplete.
- **Record-level exclusions** are written to the prediction/exclusion records
  with a reason. Timing-ineligible predictions are excluded from scoring and
  trading; missing prediction slots have no supplied row and are recorded as
  missing. A missing entry for an otherwise eligible Up call follows the
  documented cash-retention rule. Required unresolved exits or valuations
  leave affected return results incomplete.

This coverage proposal is implemented for validation and synthetic tests only.
It remains provisional until Tiffany confirms the definition. Do not use it for
official reporting before that confirmation. Tiffany's approval is also still
needed for the official coverage denominator/period policy, source-specific
expected periods, and the final timing/source eligibility policy (including the
cutoff and evidence accepted for historical reconstruction). The runner applies
the current module's timing rules but does not make them official policy.

## Input files and required fields

### Existing cached market data

`--cache` points to the existing SQLite database. The runner opens it in
read-only mode and expects the repository cache tables:

- `bars`: `symbol`, `session`, `open`, `high`, `low`, `close`, `volume`, `fetched_at`
- `coverage`: `symbol`, `session`, `checked_at`
- `splits`: `id`, `symbol`, `session`, `processed_on`, `ratio`

The JSON configuration must contain the approved cache SHA-256 and the expected
snapshot ID for every configured ticker. The runner reconstructs the repository
snapshot fingerprint and checks both references. The relevant cache interface
is currently internal (`quantsight.data._snapshot`); a future public snapshot
reader could make this dependency less coupled to implementation details.

### Existing per-prediction records

`--predictions` is a CSV of already-issued or already-reconstructed calls. The
required columns are:

```text
ticker, origin_date, target_date, model, predicted_up, actual_up, source_type,
issued_at, fit_cutoff, selection_cutoff, snapshot_id, model_version
```

Optional existing output fields such as `probability_up`, `threshold`, and
`policy` are retained by the profitability module. `source_type` must explicitly
be `historical_reconstruction` or `live_forecast`; the runner will not infer it.
The `model` value must exactly equal a configured model identifier. No aliases
or same-family substitutions are attempted. `predicted_up` is reused unchanged.

Live records need an issuance timestamp strictly before the target session open.
Historical records need origin, fit, and selection cutoffs that pass the
existing exchange-calendar checks. A timing-ineligible row is a warning and a
record-level exclusion, not a blocking readiness error; it remains in the
coverage denominator where applicable and its reason is preserved. The runner
does not retrain or regenerate either kind of prediction.

### Approved JSON configuration

`--config` supplies every evaluation-specific value. It must include:

- `evaluation_kind` (`official` or `synthetic_test`), `run_id`, `run_label`, and `configuration_version`;
- `starting_capital`, ticker-to-dollar `allocations`, `transaction_cost_rate`, `slippage_rate`, and `confidence_band`;
- exact `primary_model` and `comparison_model` IDs, `model_versions`, and `model_thresholds` keyed by ticker then model;
- `expected_periods_by_source`, with `start_date`, `end_date`, and an explicit
  exchange-session `session_count` for each source;
- `snapshot_start`, `snapshot_end`, timezone-aware `snapshot_as_of`, and
  timezone-aware `data_cutoff_at`;
- `approved_cache_sha256` and `expected_snapshot_ids` keyed by ticker.

The runner verifies each configured session count against the exchange
calendar. It also checks that records are in their source's configured period,
that ticker/model/source keys are unique, that all configured model IDs appear
exactly, that model versions and snapshot IDs match, and that required bars are
present. Missing prices are reported as warnings. A missing entry can leave the
strategy allocation in cash; a missing required exit, benchmark price, or
valuation makes the affected return incomplete. The runner never fills in
prices.

No official JSON configuration is included because its values require the
team's final freeze. Do not fill placeholders by guessing. In particular, the
five-stock universe is expected for the eventual official portfolio, but the
official model identifiers, per-stock thresholds, source periods, exact cache
snapshot, cutoff, and official authorization remain external inputs to confirm.

## Validation-only command

This checks input files and reports readiness, timing warnings, price warnings,
and per-model/source coverage counts. It does not call the profitability
calculation and does not write evaluation outputs:

```powershell
.\.venv\Scripts\python.exe -m scripts.backtesting_evaluation `
  --cache "<CONFIRMED_EXISTING_CACHE_PATH>" `
  --predictions "<CONFIRMED_EXISTING_PREDICTION_RECORDS_CSV>" `
  --config "<APPROVED_FROZEN_CONFIG_JSON>" `
  --output-dir "<NEW_SEPARATE_OUTPUT_DIRECTORY>" `
  --validate-only
```

The output directory is required by the command interface but is not created in
validation-only mode. Exit code 0 means readiness checks passed; exit code 2
means blocking validation errors prevented readiness. Warnings such as
timing-ineligible records or missing bars remain visible but do not alone make
the input unready.

## Eventual evaluation command template

Do not run this command until the official inputs and configuration have been
frozen and Tiffany has separately authorized the official evaluation. It also
requires both an authorization field in the configuration and an explicit
confirmation flag. Replace every angle-bracketed path with a confirmed value.
The referenced frozen JSON must also contain the approved evaluation dates and
per-source session counts, exact model IDs/versions, approved thresholds or
their explicitly unavailable status, capital/allocation/cost settings,
snapshot dates and IDs, cache checksum, data cutoff, and
`official_evaluation_authorized: true`. Those values are placeholders for team
confirmation; none are supplied by this template.

```powershell
.\.venv\Scripts\python.exe -m scripts.backtesting_evaluation `
  --cache "<CONFIRMED_EXISTING_CACHE_PATH>" `
  --predictions "<CONFIRMED_EXISTING_PREDICTION_RECORDS_CSV>" `
  --config "<APPROVED_FROZEN_CONFIG_JSON>" `
  --output-dir "<NEW_OFFICIAL_OUTPUT_DIRECTORY>" `
  --confirm-official-evaluation
```

The command refuses to overwrite an existing output directory. Official runs
also require a clean, committed source tree and cannot write into the synthetic
dry-run directory. Synthetic configurations must use a run label containing
`SYNTHETIC` and cannot write into a path labeled `official`.

## Outputs

The runner creates these files in the new output directory:

- `summary_scorecard.csv`: separate model/source metrics, including expected,
  supplied, eligible, scored, missing, excluded and unscored counts, coverage,
  accuracy, profitability, costs and completion flags;
- `prediction_ledger.csv`, `trade_ledger.csv`, and `exclusions.csv`;
- `daily_portfolio.csv`, `benchmark_daily.csv`, and `benchmark_performance.csv`;
- `low_confidence.csv`;
- `reproducibility_manifest.json`: input SHA-256 hashes, snapshot references,
  configured periods, source revision, dirty-tree state, output CSV hashes,
  runtime Python/platform metadata, run time, and incomplete-result reasons.

The manifest's source revision is the Git `HEAD` when execution starts. It is
not a claim that the code at that revision has passed the final full test suite;
`source_revision_is_final_test_commit` is explicitly false. For official runs,
the clean-tree rule means the recorded revision corresponds to the committed
code used. The manifest excludes its own hash because it contains the hashes of
the generated CSV outputs.

To independently check a generated CSV checksum in PowerShell, run:

```powershell
Get-FileHash -Algorithm SHA256 "<OUTPUT_DIRECTORY>\summary_scorecard.csv"
```

The runner preserves Rico-compatible fields already emitted by the calculation
module. Gross return and maximum drawdown remain unpopulated, and profit factor
and Sharpe ratio are not inferred because their conventions are still pending.

## Reconciling historical directional accuracy

The runner uses the saved `predicted_up` calls and their supplied `actual_up`
outcomes; it does not retrain or recreate predictions. For each exact model and
source, its scorecard counts correct and incorrect scored rows and calculates
`correct / scored`. To reconcile this with the existing historical accuracy
report:

1. Use the same frozen prediction records and compare by exact `model`,
   `source_type`, `ticker`, and `target_date`.
2. In `prediction_ledger.csv`, compare `predicted_up`, `actual_up`, `correct`,
   `scoring_eligible`, and `exclusion_reason` with the corresponding historical
   records. Only timing-eligible rows with a known actual outcome contribute to
   directional accuracy.
3. Compare each model/source's scored count, correct count, incorrect count,
   and accuracy with the historical report. Investigate any date, outcome,
   eligibility, or source differences before presenting a reconciliation.

This is a record-based reconciliation, not an automatic comparison to a
separate aggregate report file. If the historical report has only aggregate
counts, its per-prediction records (or an equivalent dated export) are still
needed to identify the cause of a mismatch. The runner currently trusts the
provided `actual_up` field; matching it to the approved historical outcome
records is an integration check that Janelle and Tiffany must confirm.

## Synthetic tests

The runner tests build a tiny SQLite cache and prediction CSV entirely inside
pytest temporary folders. They cover validation-only behavior, end-to-end file
generation, refusal to overwrite, cache/snapshot/model/source/timing failures,
missing prices, complete and partial coverage, zero scored coverage, zero
supplied coverage, duplicate protection, and source-specific session ranges.
No live market data or official prediction records are used by these tests.
