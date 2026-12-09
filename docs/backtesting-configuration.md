# Backtesting and profitability configuration

**Scope:** Approved implementation rules and requirements for a future official
Issue #4 evaluation. This document does not contain actual evaluation results.
The official evaluation has not been authorized or run.

Tiffany has confirmed the assumptions below for implementation and reporting.
Approval of assumptions does not constitute approval to execute the official
evaluation. The original December 1 dataset and model configuration must remain
unchanged. Official execution requires a separately frozen updated snapshot,
final source-specific periods, and separate execution authorization.

## Confirmed assumptions

### Portfolio and trading

- Starting capital: USD 10,000, allocated USD 2,000 initially to each of AAPL,
  MSFT, NVDA, AMZN, and TSLA. SPY is context only.
- Long-only; fractional shares; compound independently within each stock's
  allocation. No transfers between tickers, leverage, short selling, or cash
  interest.
- Use the existing `predicted_up` call unchanged. Eligible Up buys at the target
  session open and sells at that session close. Not Up remains in cash.
- A signal is usable only if its source-specific timing evidence is eligible
  before the target session opens. Keep live forecasts and historical
  reconstructions entirely separate in all calculations and reports.
- Transaction costs are 0.10% of transaction value per purchase and per sale
  for both strategy and benchmark. Additional slippage is 0%. Fees count when
  computing affordable fractional share quantity.
- The equal-weight buy-and-hold benchmark uses the same capital, allocations,
  and evaluation period, buys at the first evaluation open, and sells at the
  final evaluation close. Apply the same costs. Adjust shares once for splits;
  exclude dividends for both portfolios.

### Prediction confidence

- Low confidence is `abs(probability_up - applicable_threshold) <= 0.05`,
  inclusive. This classification is reporting only; it does not filter records
  or alter the existing `predicted_up` call.
- Thresholds are ticker- and model-specific. Use the threshold on the validated
  record or approved configuration/artifact. If none is available, mark the
  threshold and classification unavailable; never infer a value or assume the
  same threshold for all stocks.
- **Known dashboard difference:** `src/quantsight/dashboard.py` uses strict
  `< 0.05`, which excludes a record exactly at the boundary. The profitability
  reports use Tiffany's confirmed inclusive rule. Prediction calls and
  thresholds remain untouched; the dashboard display should be aligned in a
  separately reviewed change if the team wants identical boundary labels.

### Gross and net returns

- Report net return using approved transaction costs.
- Report gross strategy return from a second run of the same simulation with
  transaction costs and additional slippage set to zero. Keep signals, price
  inputs, timing, initial allocation, periods, and compounding identical.
- Do not estimate gross return by adding costs to a net result. Gross P&L is
  gross ending value less the same starting capital.
- Benchmark reporting remains the approved net buy-and-hold comparison with
  matching dates and transaction costs.
- Maximum drawdown is optional. Profit factor and Sharpe ratio conventions are
  not defined and must not be invented.

### Coverage and accuracy

Coverage is approved as:

```text
coverage (%) = scored predictions / expected predictions * 100
expected predictions = configured stock count * configured source sessions
```

- Report coverage separately for every exact model ID and prediction source.
- A complete five-stock historical window of 21 XNYS sessions has 105 expected
  slots per model. Do not hard-code 105 as a universal denominator.
- Live forecasts use their separately approved and configured coverage period.
- Missing, timing-ineligible, excluded, and otherwise unscored expected slots
  remain reflected in the expected denominator. Eligible low-confidence rows
  count in scored predictions when outcomes are available.
- Reject duplicate ticker/session/model/source records so they cannot inflate
  supplied or scored counts.
- Report supplied, eligible, scored, missing, excluded, and unscored counts.
  Coverage is not directional accuracy. Accuracy is correct/scored and is
  unavailable with zero scored rows.

### Official evaluation dates and cutoff

- The official historical window is the last 21 completed U.S. trading sessions
  before a documented, timezone-aware `final_run_reference_at`.
- Use the verified XNYS calendar and the 8:15 p.m. `America/New_York`
  publication cutoff to determine whether a session is complete and published.
- Derive the end date from that final-run reference. Do not hard-code December 1
  as the evaluation end date.
- Source-specific live coverage period remains separately configured and must
  be approved. Do not combine live and historical records or their portfolios.

## Data snapshots and provenance

- Preserve the original approved December 1 snapshot and model configuration
  unchanged.
- The official evaluation must use a separately approved and frozen updated
  snapshot, identified by its explicit reference, cache SHA-256, snapshot IDs,
  and cutoff metadata. The runner must validate these references before any
  result is written.
- Janelle's December 3 verification snapshot remains a separate verification
  artifact. Do not use it as the official updated snapshot unless Tiffany
  explicitly approves that exact artifact.
- No actual official input has been verified in this branch. Whether existing
  historical prediction records cover the dynamic 21-session window is
  **unverified** until Janelle supplies and confirms a dated per-prediction
  export.
- No dataset may be created, refreshed, overwritten, or silently substituted
  during this implementation task. The actual cache remains read-only.

## Data integrity and reconciliation

- Never invent prices or outcomes. Missing entry prices mean no strategy trade
  and cash remains allocated. Missing exit or valuation prices make affected
  portfolio results incomplete; never reuse a stale balance as if resolved.
- Evaluate prediction scoring eligibility independently from trade eligibility.
- Rebuild `actual_up` from the approved snapshot's split-consistent close series
  and compare it with every supplied label. A mismatch or unverifiable supplied
  label blocks official readiness; do not silently trust inconsistent labels.
- Live issue timestamps must be strictly before the target open. Historical
  reconstruction must pass the existing XNYS and data-availability checks.
- Reconcile saved historical prediction records against Janelle's dated
  accuracy records by ticker, origin date, target date, exact model, source,
  prediction, outcome, and correctness. Aggregate-only accuracy cannot provide
  record-level reconciliation.

## Required records and scorecard outputs

Each model/source gets an independent prediction ledger, trade ledger, daily
portfolio, buy-and-hold comparison, exclusions, and summary. Rico's scorecard
fields should be supplied where supported:

- exact source label, model/version, evaluation dates and session counts;
- expected/supplied/eligible/scored/correct/incorrect/missing/excluded/unscored
  counts, coverage and directional accuracy;
- strategy gross and net profit/returns, transaction costs, benchmark net
  profit/return/cost, excess return, ending values, and completeness status;
- completed/winning/losing/break-even trade counts and win rate;
- confidence counts and unavailable-threshold counts;
- snapshot/configuration/run references, source revision, checksums, and output
  records sufficient to reproduce the result.

Do not report an incomplete portfolio return as valid. Leave optional
maximum-drawdown fields unpopulated if not implemented. Do not invent profit
factor or Sharpe conventions.

## Items still required before official execution

The calculation rules above are confirmed. These are artifact/integration and
execution prerequisites, not permission to guess:

1. **From Tiffany:** separate authorization after configuration freeze; exact
   primary/comparison model identifiers and versions; approved ticker-specific
   thresholds or explicit unavailable values; frozen JSON settings; final-run
   reference timestamp; approved live coverage period; approval of the exact
   frozen updated snapshot reference.
2. **From Janelle:** read-only cache path and frozen updated snapshot; cache
   SHA-256, snapshot IDs and cutoff metadata; existing per-prediction records
   for the required rolling dates; historical accuracy per-prediction export;
   origin/source/timing evidence; confirmation of the applicable actual outcome
   and split-adjusted market data schema. Existing historical record coverage
   for the newly required window is not yet verified.
3. **From the team:** confirm the supplied artifacts agree on model/version,
   threshold, snapshot, source labels, periods, and exact records before the
   December 9 configuration freeze. Resolve any validation mismatches without
   inspecting or changing prediction outcomes to improve results.

The runner guide contains required schemas and placeholder command templates.
All official paths, references, IDs, dates, and authorization must be supplied
from approved artifacts; none are fabricated here.

## Source documents

- [`docs/backtesting-calculation-plan.md`](backtesting-calculation-plan.md)
- [`docs/backtesting-evaluation-runner.md`](backtesting-evaluation-runner.md)
- [`STRATEGY.md`](../STRATEGY.md) and [`RESULTS.md`](../RESULTS.md)
- Janelle's revised data/strategy documentation on
  `origin/feature/data-strategy-report` and Rico's scorecard on
  `origin/results-scorecard-draft` (read-only references; not modified here).
