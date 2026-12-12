# Fixed-model historical reconstruction

## Purpose and status

This adapter reconstructs historical prediction rows from frozen, ticker-specific model artifacts and an existing local market cache. It does not fit, optimize, calibrate, retune, fetch market data, or calculate portfolio profitability. Its CSV is passed to the existing profitability runner only after a separate authorization.

All reconstructed rows use `source_type=historical_reconstruction` and an empty `issued_at`; artifact creation time is provenance, not a claim that a forecast was issued at that historical time. Genuine live forecasts remain a separate source.

The provisional dataset reference is `alpaca-sip-2026-12-09-a347729d`, for 2016-01-04 through 2026-12-09. The supplied SQLite cache matches the reported whole-file SHA-256 `ba703d225c6df7eeeae569ddb54d012ad0c4b2a0a6e9880b6e677e75717e5c3e`, passes SQLite integrity/schema checks, and has 2,750 bars for AAPL, MSFT, NVDA, AMZN, TSLA, and SPY. Ticker-specific evaluation snapshot IDs were derived for the provisional run and recorded in its reconstruction manifest. The cache identity is verified; its freeze timestamp and approval for any official evaluation remain separate requirements.

`official_evaluation_authorized` must remain `false`. December 1 data remains preserved; the reported December 9 data is a separate proposed snapshot. The December 3 verification snapshot, if supplied, must also be identified separately.

## Confirmed assumptions and values still to verify

- Portfolio symbols are AAPL, MSFT, NVDA, AMZN, and TSLA; SPY is market context only.
- Tiffany approved fixed ticker-specific models without re-optimization or threshold retuning. The Logistic Regression champion threshold is 0.55 and the Random Forest baseline threshold is 0.50, each subject to the corresponding ticker/component manifest. Weights and calibration remain ticker-specific.
- Preserve the component's `predicted_up` signal. Confidence is within 0.05 of the applicable threshold, inclusive. The dashboard still uses strict `< 0.05`; it may label a boundary observation differently and is intentionally unchanged.
- Training and model-selection outcomes have an exclusive 2025-10-31 cutoff. Latest training target and each outer validation fold must be earlier than that cutoff.
- Profitability assumptions remain USD 10,000 total, USD 2,000 initially per stock, long-only, fractional shares, independent allocation compounding, 0.10% cost per purchase and sale, and 0% additional slippage.
- Historical evaluation is the last 21 completed XNYS sessions before a documented timezone-aware final-run reference, using the 20:15 America/New_York publication cutoff. The calendar confirms November 10 through December 9, 2026 is a 21-session window when the reference follows the Dec. 9 cutoff and precedes the Dec. 10 cutoff. The actual reference remains unresolved; the runner derives the window from it. Reconfirm if execution occurs after December 11, 2026 at 9:15 AM Manila time (December 10 at 8:15 PM New York).
- Historical coverage denominator is 105 expected ticker-session predictions per model for a complete five-stock, 21-session period. Source periods are evaluated independently.
- Official profitability and the updated snapshot remain pending their own approvals.

The provisional reconstruction used Tiffany-approved reporting IDs `champion-1-logistic` and `baseline-1-forest`, with each ticker artifact's verified SHA-256 as its version reference. For a future official run, the team still needs the separately frozen and approved evaluation snapshot, its final-run reference timestamp, and any required reconfirmation of the 21-session window. Historical market-data vintages are unavailable, so later vendor revisions to old bars cannot be ruled out. Rico's independent historical accuracy reference is also still needed for an independent accuracy reconciliation.

## Existing code and compatibility

`cached_research_frame()` in `src/quantsight/optimization.py` returns the ticker's pre-cutoff market snapshot and feature frame. Its `snapshot_id` is the training snapshot identity and is preserved from the artifact manifest. `fit_fixed_models(frame, manifest)` in `src/quantsight/cohort.py` applies fixed champion/baseline specifications, calibration modes, and thresholds; it returns the `champion`/`baseline` bundle with `training_rows` and `latest_training_target`. The bundle has the shape consumed by `score_frozen()` in `src/quantsight/optimization.py`.

`dashboard.read_frozen()` in `src/quantsight/dashboard.py` reads the existing `frozen-models.pkl` layout and checks ticker plus binary checksum. It does not perform the stricter approvals, cutoff, component version, or runtime checks this adapter requires. The dashboard is unchanged. The `optimization_run.py` command runs optimization and must not be used to prepare approved fixed-model artifacts. No existing repository CLI packages `fit_fixed_models()` output into a complete approved artifact handoff. Janelle must use a reviewed fixed-settings preparation process; this adapter only validates and consumes the resulting files.

The existing AAPL manifest records Python, pandas, and scikit-learn but not component model IDs/versions or NumPy/SciPy versions. Tiffany approved the narrowly scoped AAPL exception for these absences. The exception does not fill in historical values: the adapter reports them unavailable and requires an explicit per-artifact flag. For other tickers, missing environment or component version metadata remains a validation error. A checksummed supplementary manifest can add verified component identities/versions or omitted runtime metadata, bound to the SHA-256 and key training metadata of the unchanged original manifest and to the unchanged pickle SHA-256. The original manifest and pickle checks remain mandatory. The artifact source revision is optional because the existing producer does not record it; when unavailable it remains blank and triggers a warning. The artifact's original ticker-specific training `snapshot_id`, the runner's evaluation `snapshot_id`, and the full data snapshot reference are separate values and are never substituted for each other.

Manifest compatibility is deliberately limited to verified aliases and shapes: the exclusive cutoff may be `exclusive_outcome_cutoff`, `exclusive_training_cutoff`, or `training_metadata.exclusive_training_cutoff`; multiple supplied cutoff values must agree. Model identity may be recorded under `component_model_ids`/`component_versions` or in `model_metadata`, keyed by component (`champion[index]`/`baseline`), exact model ID, ticker then component/model ID, or as a list of component metadata objects selected by exact `model_identifier` (with a unique `role` fallback). Janelle's list form uses `role`, `model_identifier`, `family`, `threshold`, and `estimator_version`; `estimator_version` is the installed scikit-learn version, not a frozen-model version, and is never substituted for one. Model metadata artifact references are local file paths (or `{ "path": ..., "sha256": ... }`) and must resolve to the same configured artifact and hash. Validation evidence can be top-level or attached to the selected component metadata. It must explicitly identify chronological ordering through a boolean/scheme or a method name containing `chronological`; folds can be under `folds`/`outer_folds` and use `validation_target_start`/`validation_target_end` or the documented date-range aliases. Fold order, non-overlap, and strict pre-cutoff ends are checked. Conflicting aliases or flat/nested fold evidence block validation.

The original AAPL bundle has no independently verified NumPy/SciPy versions or separate component model identifiers/versions. Tiffany approved a narrowly scoped AAPL-only compatibility exception. It permits those specific omissions only when the AAPL artifact entry explicitly sets `enable_aapl_legacy_metadata_exception: true`; the exception never applies to another ticker. The verified AAPL bundle loaded and scored a synthetic zero-feature smoke-test row under the current environment, while reporting all three omissions. No historical versions or identifiers are fabricated. All hashes, ticker, component, threshold, saved model declarations, training cutoff, fold checks, runtime fields that are present, and exact configured identifiers remain enforced.

The local environment was inspected as Python 3.12.16, pandas 3.1.2, NumPy 2.5.5, SciPy 1.18.1, and scikit-learn 1.9.1. Before unpickling, the adapter requires exact recorded versions for all five to match the current environment, except the approved AAPL-only exception for unavailable historical NumPy/SciPy versions. It verifies every available version and never fills the missing historical values with current versions. It also verifies manifest and pickle SHA-256 values before deserialization. A mismatch blocks loading; the adapter does not upgrade or downgrade packages.

## December 9 input validation status

The supplied Downloads archive was checksummed before deserialization; both included checksum lists matched all 18 data/handoff files and the five model pickle files. Its SQLite database passed `PRAGMA quick_check`, has the expected `bars`, `coverage`, and `splits` tables, and matches the proposed cache SHA-256. All six symbols contain 2,750 bars from January 4, 2016 through December 9, 2026. The five artifacts passed bundle/manifest consistency checks and loaded under the installed environment; synthetic smoke scoring succeeded for both components in every ticker. This is runtime compatibility evidence only, not prediction performance or an official evaluation.

For MSFT, NVDA, AMZN, and TSLA, the list-based metadata supplies the exact component IDs `champion-1-logistic` and `baseline-1-forest`, thresholds 0.55/0.50, and three chronological folds ending October 30, 2025. The source manifests do not contain component artifact versions; the provisional run therefore used the team-approved SHA-256 content references, without treating the recorded scikit-learn `estimator_version` as an artifact version.

### Completed provisional reconstruction

The fixed-model reconstruction completed for the provisional November 10–December 9, 2026 window, which contains 21 XNYS sessions. It exported 210 historical reconstruction predictions: 105 per model, with 100% coverage for each model. There were zero exclusions and zero timing-ineligible rows. The generated directional accuracy was 45/105 (42.86%) for each model. These accuracy figures remain provisional pending Rico's independent historical accuracy reconciliation; they are not independently validated results.

Outcome alignment was checked for all 210 rows against the supplied validated cache, with zero outcome mismatches. All rows are tagged `historical_reconstruction`; they are separate from genuine live forecasts. No portfolio profitability calculation or official profitability evaluation was run. `official_evaluation_authorized` remains `false`.

The provisional run used reference timestamp `2026-12-10T19:49:33+00:00` to derive its window. This is run provenance for the provisional reconstruction, not a final official-run timestamp or authorization. Reconfirm the window if official execution occurs on or after December 11, 2026 at 9:15 AM Manila time. Although the current cache checksum and data range are verified, original point-in-time historical data vintages are unavailable; subsequent vendor revisions to historical bars cannot be ruled out.

## Point-in-time safeguards

For each ticker and forecast origin, features are built from the stock and SPY bars whose sessions were completed and published by that origin's 20:15 New York cutoff. Split rows are limited to those with `processed_on` no later than the origin. The target must be the next XNYS session. Later bars cannot enter the feature frame. All model signals are produced before target outcomes are attached; actual direction is derived separately from adjacent split-consistent closes. Trade prices remain the target-session open and close in the profitability runner.

`snapshot_as_of` controls which published sessions are included when the adapter calculates the evaluation snapshot IDs. `data_cutoff_at` is the configured data-availability cutoff and is checked against `snapshot_as_of` and `final_run_reference_at`. Neither field records when a local copy was physically retrieved. Optional timezone-aware `data_retrieved_at` is separate provenance: retrospective reconstruction may use a cache received after the reference timestamp, but that receipt time must not change the reference-derived historical window. Later retrieval also does not establish that the cache contains point-in-time historical bar vintages.

The adapter requires the model training cutoff no later than the first prediction origin, latest training target strictly before the exclusive cutoff, matching training-row metadata in manifest and frozen bundle, and nonempty outer selection folds ending strictly before the cutoff. These checks do not prove how an external party performed preprocessing; the reviewed manifest, source revision, code provenance, and training data snapshot must substantiate the process. Since the cache contains revised current bars rather than historical vintages, origin-bounded features prevent future dates from entering but cannot establish that later corrections to earlier bars were absent at the historical time. Report this limitation.

## Artifact handoff

Each ticker must have a separately frozen bundle with `manifest.json` and `frozen-models.pkl`. The original manifest must include ticker, policy, original training `snapshot_id`, exclusive outcome cutoff, latest training target, training row count, artifact SHA-256, champion/baseline specifications, feature columns, calibration, thresholds, outer validation folds, and its available environment metadata. A separate checksummed supplementary manifest may add exact `component_model_ids`, `component_versions`, and missing environment versions. It must reference the original manifest SHA-256 and match its ticker, artifact SHA, training snapshot, exclusive cutoff, latest target, and training row count. It cannot override conflicting original values. The configuration repeats the exact model ID/version, family, component, paths, original manifest hash, supplementary manifest hash when used, artifact hash, threshold, and approval for every ticker/model. Mismatches block reconstruction.

Provide `validation-scores.csv`, `validation-folds.csv`, `validation-predictions.csv`, and `inner-search.csv` when available so reviewers can audit selection and calibration. These support evidence; they are not substitutes for the required manifest fields. The existing AAPL files are not, by themselves, team approval for the other tickers.

## Prediction export contract

The adapter writes `prediction_records.csv`, `reconstruction_exclusions.csv`, and `reconstruction_manifest.json`. The prediction CSV includes:

| Field | Meaning |
|---|---|
| `ticker`, `origin_date`, `target_date` | Configured ticker, forecast origin, next XNYS target session. |
| `model`, `model_version` | Exact model identifier and approved ticker-specific version. |
| `predicted_up`, `probability_up`, `threshold` | Frozen component output and manifest/config-verified decision settings. The call is not changed. |
| `actual_up` | Outcome independently derived from the validated cache and attached after scoring. |
| `source_type`, `issued_at` | `historical_reconstruction`; blank issue time because a historical issuance time is not fabricated. |
| `fit_cutoff`, `selection_cutoff` | Verified exclusive cutoff dates for frozen fitting and selection. |
| `training_snapshot_id` | Original ticker-specific training snapshot ID from the artifact manifest. |
| `snapshot_id`, `evaluation_snapshot_id` | Per-ticker evaluation snapshot ID expected by the profitability runner; both identify the evaluation snapshot. |
| `data_snapshot_reference` | Full input dataset reference, separate from training/evaluation snapshot IDs. |
| `origin_feature_snapshot_id` | Digest of the causal feature snapshot at that origin. |
| `artifact_sha256`, `artifact_manifest_sha256`, `supplementary_manifest_sha256`, `policy`, `artifact_created_at`, `artifact_source_revision` | Artifact provenance. The supplementary hash is blank when no sidecar is needed. Unavailable source revision remains blank and is reported as a warning. |

The profitability runner accepts the additional provenance fields and continues to validate `snapshot_id`, exact `model`, `model_version`, source, ticker, dates, and outcomes. The adapter refuses to export if coverage or required outcomes are incomplete and refuses to overwrite an existing output directory.

## Independent accuracy reconciliation for Rico

Supply a reference prepared independently of the adapter's new export, with columns:

```text
ticker,origin_date,target_date,model,source_type,predicted_up,actual_up,correct
```

Use identity `(ticker, origin_date, target_date, exact model, source_type)`. Reject duplicate keys and compare prediction calls, actual outcomes, and correctness row by row. A copy of the generated predictions is not an independent reference. If no prior predictions exist for this new period, state that historical row-level comparison is unavailable; independently derive `actual_up` from the approved split-consistent cache and recompute correctness from the preserved calls. Reconcile directional accuracy separately from open-to-close trade returns.

## Configuration template (intentionally non-executable)

This template remains intentionally non-executable for an official run. The cache checksum and stored date range were verified for the provisional reconstruction, and that run's ticker evaluation snapshot IDs are recorded in its output manifest. The official snapshot freeze/approval, final-run timestamp, and official configuration values remain separate unresolved inputs. Do not replace placeholders with guesses, and keep official authorization false.

```json
{
  "evaluation_kind": "official",
  "run_id": "UNRESOLVED",
  "run_label": "UNRESOLVED",
  "configuration_version": "UNRESOLVED",
  "data_snapshot_reference": "alpaca-sip-2026-12-09-a347729d",
  "snapshot_metadata_status": "reported_unverified",
  "snapshot_approved": false,
  "snapshot_start": "2016-01-04",
  "snapshot_end": "2026-12-09",
  "snapshot_symbols": ["AAPL", "MSFT", "NVDA", "AMZN", "TSLA", "SPY"],
  "reported_bars_per_symbol": 2750,
  "approved_cache_sha256": "ba703d225c6df7eeeae569ddb54d012ad0c4b2a0a6e9880b6e677e75717e5c3e",
  "snapshot_as_of": "UNRESOLVED_TIMEZONE_AWARE_TIMESTAMP",
  "data_cutoff_at": "UNRESOLVED_TIMEZONE_AWARE_TIMESTAMP",
  "final_run_reference_at": "UNRESOLVED_TIMEZONE_AWARE_TIMESTAMP",
  "expected_snapshot_ids": {"AAPL": "UNRESOLVED", "MSFT": "UNRESOLVED", "NVDA": "UNRESOLVED", "AMZN": "UNRESOLVED", "TSLA": "UNRESOLVED"},
  "starting_capital": 10000,
  "allocations": {"AAPL": 2000, "MSFT": 2000, "NVDA": 2000, "AMZN": 2000, "TSLA": 2000},
  "transaction_cost_rate": 0.001,
  "slippage_rate": 0.0,
  "confidence_band": 0.05,
  "primary_model": "UNRESOLVED_EXACT_ID",
  "comparison_model": "UNRESOLVED_EXACT_ID",
  "model_versions_by_ticker": {
    "AAPL": {"UNRESOLVED_PRIMARY_ID": "UNRESOLVED_VERSION", "UNRESOLVED_COMPARISON_ID": "UNRESOLVED_VERSION"},
    "MSFT": {"UNRESOLVED_PRIMARY_ID": "UNRESOLVED_VERSION", "UNRESOLVED_COMPARISON_ID": "UNRESOLVED_VERSION"},
    "NVDA": {"UNRESOLVED_PRIMARY_ID": "UNRESOLVED_VERSION", "UNRESOLVED_COMPARISON_ID": "UNRESOLVED_VERSION"},
    "AMZN": {"UNRESOLVED_PRIMARY_ID": "UNRESOLVED_VERSION", "UNRESOLVED_COMPARISON_ID": "UNRESOLVED_VERSION"},
    "TSLA": {"UNRESOLVED_PRIMARY_ID": "UNRESOLVED_VERSION", "UNRESOLVED_COMPARISON_ID": "UNRESOLVED_VERSION"}
  },
  "model_artifacts_by_ticker": {
    "AAPL": {"UNRESOLVED_PRIMARY_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_PRIMARY_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}, "UNRESOLVED_COMPARISON_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_COMPARISON_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}},
    "MSFT": {"UNRESOLVED_PRIMARY_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_PRIMARY_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}, "UNRESOLVED_COMPARISON_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_COMPARISON_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}},
    "NVDA": {"UNRESOLVED_PRIMARY_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_PRIMARY_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}, "UNRESOLVED_COMPARISON_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_COMPARISON_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}},
    "AMZN": {"UNRESOLVED_PRIMARY_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_PRIMARY_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}, "UNRESOLVED_COMPARISON_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_COMPARISON_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}},
    "TSLA": {"UNRESOLVED_PRIMARY_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_PRIMARY_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}, "UNRESOLVED_COMPARISON_ID": {"manifest_path": "UNRESOLVED", "manifest_sha256": "UNRESOLVED", "artifact_path": "UNRESOLVED", "sha256": "UNRESOLVED", "component": "UNRESOLVED", "model_id": "UNRESOLVED_COMPARISON_ID", "version": "UNRESOLVED_VERSION", "family": "UNRESOLVED", "approved": false}}
  },
  "model_thresholds": {
    "AAPL": {"UNRESOLVED_PRIMARY_ID": 0.55, "UNRESOLVED_COMPARISON_ID": 0.50},
    "MSFT": {"UNRESOLVED_PRIMARY_ID": 0.55, "UNRESOLVED_COMPARISON_ID": 0.50},
    "NVDA": {"UNRESOLVED_PRIMARY_ID": 0.55, "UNRESOLVED_COMPARISON_ID": 0.50},
    "AMZN": {"UNRESOLVED_PRIMARY_ID": 0.55, "UNRESOLVED_COMPARISON_ID": 0.50},
    "TSLA": {"UNRESOLVED_PRIMARY_ID": 0.55, "UNRESOLVED_COMPARISON_ID": 0.50}
  },
  "expected_periods_by_source": {
    "historical_reconstruction": {"start_date": "PROVISIONAL_2026-11-10_VERIFY_FROM_REFERENCE", "end_date": "PROVISIONAL_2026-12-09_VERIFY_FROM_REFERENCE", "session_count": 21}
  },
  "official_evaluation_authorized": false
}
```

In the actual configuration, use the exact approved primary/comparison model IDs as keys for every ticker, with versions and artifact entry objects. Each artifact entry must include `manifest_path`, `manifest_sha256`, `artifact_path` or a verified model-metadata artifact reference, `sha256`, `component`, `model_id`, `version`, `family`, and `approved: true`. Add `enable_aapl_legacy_metadata_exception: true` only to AAPL's entry that needs the approved exception; do not use it for another ticker. Threshold values above are configurable examples of Tiffany-approved values; the adapter verifies each against the selected component manifest rather than supplying defaults. The non-ISO period/reference placeholders intentionally prevent execution until a timezone-aware reference independently derives the approved 21 sessions.

For each existing artifact bundle whose original manifest lacks supplemental fields, Janelle can provide one sidecar JSON and its SHA-256. Example for one ticker (replace each placeholder from the artifact handoff; repeat separately for each ticker):

```json
{
  "schema_version": "quantsight-artifact-supplement/v1",
  "ticker": "AAPL",
  "source_manifest_sha256": "<SHA256_OF_UNCHANGED_ORIGINAL_MANIFEST_JSON>",
  "frozen_artifact_sha256": "<SHA256_OF_UNCHANGED_FROZEN_MODELS_PICKLE>",
  "snapshot_id": "<EXACT_TICKER_TRAINING_SNAPSHOT_ID_FROM_ORIGINAL_MANIFEST>",
  "exclusive_outcome_cutoff": "<EXACT_CUTOFF_FROM_ORIGINAL_MANIFEST>",
  "latest_training_target": "<EXACT_TARGET_FROM_ORIGINAL_MANIFEST>",
  "training_rows": "<EXACT_ROW_COUNT_FROM_ORIGINAL_MANIFEST>",
  "component_model_ids": {
    "champion[0]": "<TIFFANY_APPROVED_EXACT_PRIMARY_MODEL_ID>",
    "baseline": "<TIFFANY_APPROVED_EXACT_COMPARISON_MODEL_ID>"
  },
  "component_versions": {
    "champion[0]": "<JANELLE_VERIFIED_PRIMARY_ARTIFACT_VERSION>",
    "baseline": "<JANELLE_VERIFIED_COMPARISON_ARTIFACT_VERSION>"
  },
  "environment": {
    "numpy": "<EXACT_NUMPY_VERSION_WHEN_PICKLE_WAS_CREATED>",
    "scipy": "<EXACT_SCIPY_VERSION_WHEN_PICKLE_WAS_CREATED>"
  },
  "source_revision": "<VERIFIED_CREATOR_REVISION_OR_OMIT_IF_UNAVAILABLE>"
}
```

Use a numeric JSON value for `training_rows` in the delivered sidecar; the string above is only an unresolved placeholder. Add `supplementary_manifest_path` and `supplementary_manifest_sha256` to each affected configuration artifact entry. The loader checks the sidecar checksum and its bindings to the original manifest and pickle. It rejects conflicts and does not modify or regenerate the pickle. Python, pandas, and scikit-learn remain sourced from the original manifest and must match the current environment. Do not substitute current NumPy/SciPy versions for the artifact's producing versions; obtain them from Janelle's build environment or leave validation blocked.

## Validation commands and workflow

First validate model and data readiness without producing predictions:

```powershell
.\.venv\Scripts\python.exe -m scripts.historical_reconstruction `
  --cache "<APPROVED_LOCAL_SQLITE_PATH>" `
  --config "<APPROVED_RECONSTRUCTION_CONFIG.json>" `
  --validate-only
```

After all blocking errors are resolved and a new output directory is chosen, export historical prediction records:

```powershell
.\.venv\Scripts\python.exe -m scripts.historical_reconstruction `
  --cache "<APPROVED_LOCAL_SQLITE_PATH>" `
  --config "<APPROVED_RECONSTRUCTION_CONFIG.json>" `
  --output-dir "<NEW_RECONSTRUCTION_OUTPUT_DIRECTORY>"
```

Then validate the generated rows against the profitability runner without computing profitability:

```powershell
.\.venv\Scripts\python.exe -m scripts.backtesting_evaluation `
  --cache "<APPROVED_LOCAL_SQLITE_PATH>" `
  --predictions "<RECONSTRUCTION_PREDICTION_RECORDS.csv>" `
  --config "<TIFFANY_APPROVED_EVALUATION_CONFIG.json>" `
  --historical-accuracy-reference "<INDEPENDENT_ACCURACY_REFERENCE.csv>" `
  --output-dir "<NEW_VALIDATION_DIRECTORY>" `
  --validate-only
```

Replace every angle-bracketed item with an approved local path. Validation-only checks readiness; it is not official evaluation. Actual cache/artifact compatibility remains unverified until the handed-off files pass checksum, schema, cutoff, identity, coverage, runtime, and snapshot validation. Never overwrite the December 1 data or the December 3 verification snapshot. Keep all resulting reconstruction files separate from official results until the team authorizes the next stage.
