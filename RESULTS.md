# Results scorecard

**Status: Draft — official evaluation pending.** This version incorporates the requested revisions. It preserves the historical/exploratory figures available from the previous working notes, restores the reproducibility fields, and keeps all official performance figures pending until the final authorized Jvnz run output is available and independently reconciled.

**Related issue:** #8  
**Prepared by:** Rico Niño Braga  
**Reviewer requested:** Toni  
**Repository:** [FIN1209-Group-Exam](https://github.com/tiffanygchan/FIN1209-Group-Exam)  
**Document status:** Draft — not an official result

> **Important:** Historical/exploratory results below are retained for traceability only. They are not the official final evaluation and must not be substituted for, or combined with, the final run.

## 1. Official test identification and reproducibility

Complete these fields from the authorized final Jvnz run output and supporting source artifacts. Do not infer missing values from historical demonstrations.

| Required field | Official run record |
|---|---|
| Run ID / output filename | Pending final Jvnz output |
| Run timestamp (include timezone) | Pending final Jvnz output |
| Data cutoff timestamp (include timezone) | Pending final Jvnz output |
| Data source / provider | Pending confirmation |
| Data snapshot ID / file / checksum | Pending source artifact |
| Model name / version | Pending final run |
| Model/config commit (full hash) | Pending final run |
| Strategy version / commit | Pending frozen strategy |
| Approved strategy rules reference | Pending frozen `STRATEGY.md` / approved rules |
| Approved transaction-cost rules reference | Pending approved cost rules |
| Instrument(s) / universe | Pending final run |
| Evaluation frequency / timeframe | Pending final run |
| Exact first scored trading session | Pending raw scored-call ledger |
| Exact last scored trading session | Pending raw scored-call ledger |
| Evaluation period (calendar dates) | Pending reconciliation |
| Number of completed trading sessions | Pending; verify against session calendar |
| Total sample size / eligible observations | Pending raw output |
| Total scored calls | Pending raw scored-call ledger |
| Correct calls | Pending raw scored-call ledger |
| Incorrect calls | Pending raw scored-call ledger |
| Excluded / unscored calls | Pending; record count and reasons |
| Pending / missing outcomes | Pending; exclude from scored-call denominator |
| Source of truth / evidence location | Pending link to immutable Jvnz output and raw data |

**Reproducibility requirements:** Record the exact first and last *actual scored trading sessions*, not only the requested calendar date range. Record the run timestamp and data cutoff separately, including their time zones. Distinguish the total sample size, completed trading sessions, and total scored calls; these are not interchangeable. Document excluded, pending, and missing observations and their treatment.

## 2. Official performance results

**Status: Pending final run and independent reconciliation.**

| Metric | Jvnz reported result | Independently verified result | Evidence / notes |
|---|---:|---:|---|
| Total sample size / eligible observations | Pending | Pending | |
| Completed trading sessions | Pending | Pending | |
| Total scored calls | Pending | Pending | |
| Correct calls | Pending | Pending | |
| Incorrect calls | Pending | Pending | |
| Excluded / unscored calls | Pending | Pending | |
| Prediction accuracy (%) | Pending | Pending | Correct calls ÷ scored calls × 100 |
| Strategy gross return (%) | Pending | Pending | |
| Strategy costs / fees | Pending | Pending | Apply approved cost rules |
| Strategy net return (%) | Pending | Pending | |
| Buy-and-hold / benchmark net return (%) | Pending | Pending | Same evaluation period and approved comparison basis |
| Excess net return (percentage points) | Pending | Pending | Strategy net return less benchmark net return |
| Maximum drawdown (%) | Pending | Pending | If produced and approved |
| Other approved metrics | Pending | Pending | State definition and source |

### Official verification checklist

- [ ] Confirm `STRATEGY.md` and strategy version/commit are reviewed and frozen.
- [ ] Confirm approved transaction-cost and execution assumptions.
- [ ] Obtain the final authorized Jvnz run output and preserve its original file/link.
- [ ] Record run timestamp, data cutoff, data source, snapshot, and model/config commit.
- [ ] Record exact first and last scored trading sessions from the raw scored-call ledger.
- [ ] Record sample size, completed sessions, scored calls, exclusions, and missing outcomes separately.
- [ ] Verify correct calls + incorrect calls = total scored calls.
- [ ] Exclude pending/missing outcomes from the scored-call accuracy denominator.
- [ ] Independently recalculate key figures from raw output or a spreadsheet.
- [ ] Verify strategy and benchmark use the same evaluation period and approved comparison basis.
- [ ] Verify costs are applied according to the approved rules.
- [ ] Resolve discrepancies and have Toni review the evidence.

### Official win decision

The project task guide states that a strategy is a **WIN only if both conditions hold**:

1. Strategy net return is positive.
2. Strategy net return is higher than the benchmark's net return.

| Condition | Evidence | Status |
|---|---|---|
| Strategy net return > 0 | Pending final reconciled output | Pending |
| Strategy net return > benchmark net return | Pending final reconciled output | Pending |
| Overall win status | Pending both conditions | Pending |

Prediction accuracy alone does not establish a win. Do not declare a win until both approved return conditions are verified.

## 3. Historical and exploratory results — preserved for traceability

The following figures are retained from the previous working notes. They are **historical/exploratory**, not official final results.

| Historical experiment / label | Model or recipe | Correct / total recorded | Accuracy recorded |
|---|---|---:|---:|
| AAPL matched validation | Phase 3 Random Forest recipe | 103 / 189 | 54.50% |
| AAPL matched validation | Optimized Logistic Regression | 109 / 189 | 57.67% |
| AAPL historical benchmark | Original Random Forest | 140 / 250 | 56.00% |
| AAPL walk-forward demo | Original Random Forest | 9 / 21 | 42.86% |
| Five-stock exploratory benchmark | Optimized Logistic Regression | 640 / 1,250 | 51.20% |
| Five-stock exploratory benchmark | Fixed Random Forest | 637 / 1,250 | 50.96% |
| Five-stock exploratory demo | Optimized Logistic Regression | 43 / 105 | 40.95% |
| Five-stock exploratory demo | Fixed Random Forest | 50 / 105 | 47.62% |

### Historical date windows previously noted

These calendar windows were also present in the earlier working notes, but their exact mapping to each experiment above has not been verified from the original run artifacts:

- January 31–October 30, 2025
- November 3, 2025–October 30, 2026
- November 2–December 1, 2026

**Historical data limitation:** The exact first and last scored trading sessions, run timestamps, data cutoffs, data snapshot identifiers, and model/config commit hashes for these historical experiments were not available in the material used to prepare this revision. They are therefore not invented or presented as verified. Add them only after checking the original run outputs or repository history.

### Historical archive references

| Archived artifact | Link / location | Status |
|---|---|---|
| Previous `RESULTS.md` version / repository commit | Add exact GitHub commit or file-history URL | To be located |
| AAPL matched-validation raw output | Add original artifact link | To be located |
| AAPL historical benchmark raw output | Add original artifact link | To be located |
| AAPL walk-forward demo output | Add original artifact link | To be located |
| Five-stock exploratory benchmark output | Add original artifact link | To be located |
| Five-stock exploratory demo output | Add original artifact link | To be located |

To preserve the original version, use the repository's `RESULTS.md` file history and link the exact prior commit. If raw output files exist, retain them as separate archived artifacts rather than overwriting them. Do not add a guessed archive URL.

## 4. Verification calculations and definitions

- **Prediction accuracy:** `correct calls / total scored calls × 100`.
- **Count reconciliation:** `correct calls + incorrect calls = total scored calls`.
- Pending or missing outcomes are not included in the scored-call denominator.
- Trading win rate is different from prediction accuracy; report it separately only if the approved output defines it.
- Compare strategy and benchmark net returns over the same evaluation period, using the approved capital allocation and cost treatment.
- If the approved method uses compounded returns, verify using the product of `(1 + daily return)` minus 1, rather than simply adding daily returns.
- Record units, rounding, exclusions, and any discrepancy between reported and independently calculated values.

## 5. Evidence and sign-off

| Evidence / review item | Reference / status |
|---|---|
| Final Jvnz run output (immutable file or link) | Pending |
| Raw scored-call ledger | Pending |
| Data snapshot / checksum | Pending |
| Frozen strategy rules and commit | Pending |
| Approved cost rules | Pending |
| Independent calculation workbook | Pending |
| Discrepancy log / resolution | Pending |
| Reviewer | Toni — review requested |
| Reviewer decision / date | Pending |
| Prepared by | Rico Niño Braga |
| Date independently checked | Pending |

## 6. Change log

| Date | Change | Status |
|---|---|---|
| 2026-12-07 | Initial draft scorecard created; official metrics left pending | Draft |
| 2026-12-08 | Restored reproducibility fields; preserved eight historical/exploratory result rows and three previously noted calendar windows; added official reconciliation and archive-reference sections | Draft; historical source artifacts still need verification |
