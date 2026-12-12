# Results scorecard

**Status — Awaiting official evaluation.** All official performance fields remain **Pending** until the strategy and evaluation configuration are reviewed, frozen, and signed off; the authorized official run is completed; and its output is independently reconciled. The historical records and synthetic dry-run below are retained for traceability only and are not official evaluation results.

## 1. Approved implementation assumptions versus official configuration freeze

**Confirmed for implementation/reporting, not official execution:** Tiffany approved the following rules in the [merged profitability runner PR #29](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/29), [backtesting configuration](docs/backtesting-configuration.md), and [evaluation runner guide](docs/backtesting-evaluation-runner.md). The exact approved updated data snapshot, configuration/model versions, per-ticker thresholds, source-specific periods, timing evidence and **separate official-run authorization remain Pending**. PR #29 merged implementation code; it did not run the official evaluation.

| Requirement | Confirmed rule | Official run status |
|---|---|---|
| Historical date window | Last **21 completed XNYS trading sessions** before timezone-aware `final_run_reference_at`, using the **8:15 p.m. America/New_York** publication cutoff; derive actual dates at run time, do not hard-code December 1 | **Pending** dates and cutoff |
| Live forecast period | Separately configured and approved; never combine with historical reconstruction | **Pending** |
| Stock universe | AAPL, MSFT, NVDA, AMZN, TSLA; **SPY is market context only**, not a traded benchmark constituent | Agreed; actual-data validation **Pending** |
| Starting capital | **USD 10,000** per model and prediction-source portfolio | Agreed; official freeze **Pending** |
| Initial allocation | **USD 2,000 per stock**, equal-weight, fractional shares, independent ticker compounding | Agreed; official freeze **Pending** |
| Trading rule | Eligible `predicted_up=True` buys at target open, sells at target close; otherwise remains in cash; unchanged original calls | Agreed; eligibility validation **Pending** |
| Transaction costs | **0.10% per side** on every purchase and sale, strategy and benchmark; costs included in affordable share sizing | Agreed; official freeze **Pending** |
| Additional slippage | **0%** | Agreed; official freeze **Pending** |
| Buy-and-hold benchmark | Same model/source period, five $2,000 allocations, starting capital and transaction costs; first-session-open buy, last-session-close sale, split-aware shares, no dividends | Agreed; official results **Pending** |
| Historical expected predictions | 5 stocks × 21 sessions = **105 expected slots per model**; explain fewer than **30 scored calls** | Agreed for complete historical grid; actual counts **Pending** |
| Data/model source | Exact model identifiers and versions, ticker-specific thresholds, updated frozen SQLite cache SHA-256, snapshot IDs, cutoff and historical accuracy reference | **Pending** |
| Official authorization | Frozen JSON config, validated inputs, explicit separate authorization, manifest and hashes | **Pending** |

**Gross strategy return/P&L:** use a *second simulation* with unchanged signals, prices, period, timing, allocations and compounding, but with transaction costs and additional slippage both set to zero. `gross P&L = gross ending value − initial capital`; `gross return = gross ending value / initial capital − 1`. **Never approximate gross return by adding fees back to net return.**

**Net strategy return/P&L:** use agreed transaction costs. `net P&L = net ending value − initial capital`; `net return = net ending value / initial capital − 1`. Report **net** benchmark P&L/return and net strategy-minus-benchmark excess return in percentage points for each same-period model/source group.

**Win conditions:** both (1) net strategy return strictly positive, and (2) net strategy return strictly greater than same-period net benchmark return. Official pass/fail remains Pending. **Maximum drawdown** is optional; **profit factor and Sharpe ratio** are `N/A — definitions not approved` until separately defined. Nothing authorizes an official run yet.

## 2. Official results — Pending

**Official run not authorized or independently reconciled.** All performance figures below must remain **Pending**, never zero or a copied synthetic number, until the frozen configuration, actual-input validation, separately authorized run and evidence-based independent checks are complete.

### 2.1 Official run identity and evidence

| Field | Official status |
|---|---|
| Approval, frozen strategy/configuration, authorized run ID | **Pending** |
| Last 21 completed historical XNYS sessions and timestamp / cutoff / time zone | **Pending** |
| Separately configured live forecast period | **Pending** |
| Exact primary and comparison model IDs, versions and ticker-specific thresholds | **Pending** |
| Official updated market cache: SHA-256, snapshot IDs, snapshot and data cutoffs | **Pending** |
| Dated existing predictions; per-prediction historical accuracy reference; source-specific timing evidence | **Pending** |
| Actual-data validation-only readiness report, outcomes and reference matches | **Pending** |
| Authorized `summary_scorecard.csv`, ledgers, benchmark data and manifest with hashes | **Pending** |

### 2.2 Separate model/source official scorecard

The labels below identify proposed model families, **not independently verified exact official identifiers**. Every source has its own portfolio, separate zero-cost gross simulation, buy-and-hold benchmark, coverage and scorecard. Keep historical reconstruction and live forecast entirely separate; do not combine their dates or values.

| Model | Prediction source | Dates | Gross strategy P&L | Gross strategy return | Net strategy P&L | Net strategy return | Net benchmark P&L | Net benchmark return | Excess net return | Both win conditions |
|---|---|---|---|---|---|---|---|---|---|---|
| Optimized Logistic Regression (proposed primary) | `historical_reconstruction` | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| Optimized Logistic Regression (proposed primary) | `live_forecast` | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| Random Forest (proposed comparison) | `historical_reconstruction` | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |
| Random Forest (proposed comparison) | `live_forecast` | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

For every model/source also report gross and net ending values, transaction costs (strategy, benchmark, total), completed/winning/losing/break-even trades, trade win rate, both separate win conditions, eligibility, exclusions and incomplete valuations — **all Pending** until the official run. `SPY` is context, not the five-stock benchmark portfolio.

### 2.3 Approved coverage, counts, and directional accuracy

Compute **per exact model ID and prediction source**, using configured ticker/session slots (not the observed rows):

`expected = configured ticker count × configured session count`

`coverage (%) = scored / expected × 100`

A full 21-session historical grid has **105 expected predictions per model**, but the **live forecast denominator uses its own approved source-specific period**, not automatically 105.

| Count | Definition | Official value for each model/source |
|---|---|---|
| **Expected** | Configured stock-session grid slots | **Pending** |
| **Supplied** | Unique prediction rows within that grid | **Pending** |
| **Eligible** | Supplied predictions passing source-specific pre-open timing checks | **Pending** |
| **Scored** | Eligible predictions with known actual outcome, including eligible low-confidence calls | **Pending** |
| **Missing** | Expected slots with no supplied prediction | **Pending** |
| **Excluded** | Supplied predictions failing timing eligibility | **Pending** |
| **Unscored** | Eligible predictions without known outcome | **Pending** |
| **Correct / incorrect** | Counts among scored predictions; `correct + incorrect = scored` | **Pending** |
| **Coverage** | `scored / expected × 100`; missing, excluded and unscored remain in expected denominator | **Pending** |
| **Directional accuracy** | `correct / scored × 100`; `N/A` if zero scored | **Pending** |

Validate the partition identities `expected = supplied + missing`, `supplied = eligible + excluded`, and `eligible = scored + unscored` for each complete configured grid; reject duplicate keys instead of inflating counts. Missing and excluded records belong in the evidence and exclusion log. Accuracy and trading win rate are **not coverage**.

### 2.4 Approved inclusive low-confidence reporting

The confirmed rule is `abs(probability_up - applicable_ticker_model_threshold) <= 0.05`, **inclusive of exactly ±0.05**. Report for every model/source: low-confidence prediction count, scored/correct low-confidence predictions and directional accuracy; not-low-confidence count; and **threshold unavailable / unclassifiable count** (all **Pending** for official run). Missing probability/approved threshold must be marked unavailable, **not guessed**. Eligible low-confidence predictions are not excluded solely for low confidence, and `predicted_up` remains unchanged. The dashboard's strict `< 0.05` boundary is a known display discrepancy, not the runner's approved rule.

| Model/source | Low-confidence count | Low-confidence scored/correct/accuracy | Not-low count | Threshold unavailable / unclassifiable |
|---|---|---|---|---|
| Primary / historical reconstruction | **Pending** | **Pending** | **Pending** | **Pending** |
| Primary / live forecast | **Pending** | **Pending** | **Pending** | **Pending** |
| Comparison / historical reconstruction | **Pending** | **Pending** | **Pending** | **Pending** |
| Comparison / live forecast | **Pending** | **Pending** | **Pending** | **Pending** |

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
5. **Fixture values versus agreed implementation rules.** The synthetic fixture uses 0.10% per side and zero additional slippage. These assumptions are now **approved for implementation/reporting** by merged PR #29, but official configuration freeze and execution authorization are separate and still Pending.
6. **Official configuration not frozen.** Capital, allocation and costs are agreed implementation assumptions; exact official snapshot, model versions/thresholds, source dates, timing and frozen configuration remain Pending before an authorized run.

## 5. Official reported-versus-verified audit trail and reviewer sign-off

**Official reconciliation has not been performed.** Preserve separate rows for each exact model and `historical_reconstruction`/`live_forecast` group. Never treat reported output as independently verified merely because a CSV exists.

### 5.1 Reported versus independently verified results

| Official measure (repeat per exact model/source) | Runner-reported | Independently recalculated | Difference / disposition | Evidence ref |
|---|---|---|---|---|
| Expected, supplied, eligible, scored, missing, excluded, unscored counts | **Pending** | **Pending** | **Pending** | **Pending** |
| Correct/incorrect, accuracy and coverage | **Pending** | **Pending** | **Pending** | **Pending** |
| Low-confidence, not-low and threshold-unavailable counts | **Pending** | **Pending** | **Pending** | **Pending** |
| Gross strategy ending value, P&L and return (second zero-cost simulation) | **Pending** | **Pending** | **Pending** | **Pending** |
| Net strategy ending value, P&L and return | **Pending** | **Pending** | **Pending** | **Pending** |
| Strategy costs, benchmark costs, total costs | **Pending** | **Pending** | **Pending** | **Pending** |
| Net benchmark ending value, P&L, return and net excess return | **Pending** | **Pending** | **Pending** | **Pending** |
| Completed trades, wins/losses/break-evens, win rate, both win conditions | **Pending** | **Pending** | **Pending** | **Pending** |
| Daily portfolio/benchmark ledger reconciliation and completeness | **Pending** | **Pending** | **Pending** | **Pending** |

Recalculate predictions from records, gross return from the zero-cost rerun, and net strategy/benchmark returns from daily values and ledgers. Reconcile each independently against output fields, same-date benchmark records and manifest hashes. Document any mismatches, missing valuations or exceptions.

### 5.2 Evidence references

| Evidence | Reference / status |
|---|---|
| [Merged runner PR #29](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/29), [runner guide](docs/backtesting-evaluation-runner.md), [configuration rules](docs/backtesting-configuration.md) | **Implementation evidence only — not official performance evidence** |
| Frozen JSON config, written approval, final authorization | **Pending** |
| Updated approved SQLite cache and reference, SHA-256, per-ticker snapshot IDs, cutoff | **Pending** |
| Dated five-stock prediction export and historical accuracy-reference CSV with checksums | **Pending** |
| [Actual-data validation template](docs/backtesting-actual-data-validation-template.md) and completed validation JSON | **Pending — validation not yet run** |
| `summary_scorecard.csv` from authorized run | **Pending** |
| `prediction_ledger.csv`, `trade_ledger.csv`, `exclusions.csv`, `low_confidence.csv` | **Pending** |
| `daily_portfolio.csv`, `benchmark_daily.csv`, `benchmark_performance.csv` | **Pending** |
| `reproducibility_manifest.json` with source revision and input/output SHA-256 | **Pending** |
| Independent verification workpapers / reproducible calculation | **Pending** |

The historical documentation links in Section 3 and the fixture file names in Section 4 are **not** official output evidence.

### 5.3 Discrepancy log

| ID | Model/source and metric | Reported vs verified difference | Explanation / owner | Resolution / evidence |
|---|---|---|---|---|
| OFF-01 | **Pending official run** | **Pending — not assessed** | Record each mismatch in counts, timing, source, prices, return, costs, confidence or benchmark separately | **Pending** |

Do not write 'no discrepancies' before reconciliation. If none are found after actual verification, record that conclusion, reviewer, date, and linked evidence.

### 5.4 Reviewer sign-off and handover

| Role | Sign-off |
|---|---|
| Results documentation and independent verification (Rico) | **Pending official reconciliation** |
| Runner and latest scorecard-output definitions (JVNZ) | **Pending official output handoff** |
| Reviewer (Toni Anne Iglesias) | **Pending** |
| Frozen configuration and official-run authorization (Tiffany / designated lead) | **Pending** |
| Verified results handover to Cleon | **Pending** |

**Sign-off requires** matching model/source period and benchmark, independently recalculated figures, documented discrepancies, approved configuration, authorized run, evidence references and reviewer confirmation. All official figures stay Pending until then.

### 5.5 JVNZ coordination checklist

Confirm the latest `summary_scorecard.csv` columns and groups, gross zero-cost simulation convention, missing/eligible/scored/coverage counts, unavailable-threshold classifications, approved live source dates, validation-only readiness report, and hash/manifest references. Request actual authorized outputs **only once separate official run authorization is given**. PR #29 being merged does not itself authorize the run.

## 6. Reconciliation and reporting notes

- Directional accuracy is `correct predictions / scored predictions × 100`. Do not confuse directional accuracy with trading win rate.
- Trading win rate is winning completed trades divided by completed trades; report it separately if required by the frozen protocol.
- Pending or missing outcomes must not enter the directional-accuracy denominator. Reconcile correct + incorrect = scored calls.
- If fewer than 30 calls are scored, report the count and reason. Also report per-stock and per-session coverage and all exclusions.
- Strategy and benchmark must use the same evaluation period, starting capital, allocation basis, and approved cost assumptions.
- If compounded daily returns are the approved method, calculate cumulative return as the product of `(1 + daily return)` minus 1, not by simply adding daily returns.
- Historical and synthetic records must remain clearly labeled and separate from official evaluation results.
- Educational project; not investment advice. Profitability and predictive accuracy are not guaranteed.

## Provisional retrospective results — Not official

A separate completed provisional retrospective calculation is documented
in [Provisional retrospective results](docs/provisional-retrospective-results.md).

The official results above remain Pending. No official execution was
authorized.
