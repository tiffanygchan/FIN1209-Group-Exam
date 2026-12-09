# Actual-data validation report template

**Status: NOT RUN — NO ACTUAL INPUTS VERIFIED.** This is a blank template, not
an evaluation report. Do not fill it using synthetic fixtures or inferred data.
Complete it only from the approved frozen snapshot, existing prediction
records, approved configuration, and runner validation output. A passing
validation does not by itself authorize profitability calculations.

## Run identity

| Item | Value |
|---|---|
| Validation status/date | NOT RUN / UNVERIFIED |
| Branch and exact source revision | UNVERIFIED |
| Documented final-run reference timestamp and timezone | UNVERIFIED |
| Derived last 21 completed XNYS sessions | UNVERIFIED |
| 8:15 p.m. America/New_York cutoff applied | UNVERIFIED |
| Frozen configuration version and SHA-256 | UNVERIFIED |
| Data snapshot reference | UNVERIFIED |
| December 1 original snapshot preservation confirmed | UNVERIFIED |
| December 3 verification snapshot kept separate | UNVERIFIED |
| Official updated cache SHA-256 / snapshot IDs | UNVERIFIED |

## Prediction and model inputs

| Check | Result / evidence |
|---|---|
| Prediction record file and SHA-256 | UNVERIFIED |
| Historical accuracy reference file and SHA-256 | UNVERIFIED |
| Exact primary/comparison model IDs and versions | UNVERIFIED |
| Ticker-specific thresholds or explicitly unavailable entries | UNVERIFIED |
| Historical record coverage of the required window | UNVERIFIED |
| Live source-specific coverage period, if included | UNVERIFIED |
| Source labels and prediction counts | UNVERIFIED |
| Forecasts issued before each target open | UNVERIFIED |
| Duplicate, missing, excluded, and unscored rows | UNVERIFIED |

## Market data and outcome reconciliation

| Check | Result / evidence |
|---|---|
| Existing cache schema valid and opened read-only | UNVERIFIED |
| Cache checksum matches approved configuration | UNVERIFIED |
| Snapshot IDs match per ticker | UNVERIFIED |
| Required ticker/session open and close prices present | UNVERIFIED |
| Split events available and applied consistently | UNVERIFIED |
| Supplied `actual_up` labels checked against split-consistent closes | UNVERIFIED |
| Outcome checks / mismatches / unverifiable labels | UNVERIFIED |
| Historical accuracy reference matched / mismatched rows | UNVERIFIED |

## Runner validation output

Record the exact validation-only command and preserve its JSON output alongside
this report. Do not paste sensitive paths or credentials into a public report.

```text
Command: UNVERIFIED
Exit code: UNVERIFIED
ready: UNVERIFIED
errors: UNVERIFIED
warnings: UNVERIFIED
coverage/counts by exact model and source: UNVERIFIED
```

## Disposition

- Blocking mismatches resolved by: UNVERIFIED
- Remaining blockers / warnings: UNVERIFIED
- Tiffany approval of exact frozen configuration and data snapshot: PENDING
- Separate authorization to run official profitability evaluation: PENDING
- Reviewers and date: UNVERIFIED

Do not report profitability values here. After validation passes and separate
execution authorization is granted, preserve the runner outputs and
reproducibility manifest in the designated official output folder.
