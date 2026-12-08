# Backtesting and profitability configuration

**Scope:** Implementation and the authorized December 8 dry run for Issue #4. This document defines configuration and reporting rules; it contains no run results. Official evaluation remains unauthorized until separately approved and its configuration is frozen.

The calculation plan was approved by Tiffany through PR #20, and the assumptions below are authorized for implementation and dry-run use, as communicated for this task. This approval does not make a dry run an official evaluation or replace the official evaluation freeze.

## 1. Approved implementation assumptions

These settings may be used when implementing the simulation and running the December 8 dry run.

### Portfolio

| Setting | Configuration |
|---|---|
| Starting capital | USD 10,000 |
| Stocks | AAPL, MSFT, NVDA, AMZN, TSLA |
| Initial allocation | USD 2,000 per stock; equal-weight |
| SPY | Market context only; not a traded portfolio position |
| Share quantities | Fractional shares permitted |
| Compounding | Compound independently within each stock's USD 2,000 allocation; no transfers between allocations |
| Leverage, short sales, cash interest | None |

At each date, total portfolio value is the sum of the five stock allocations' cash and marked holdings. A gain or loss in one allocation does not change another allocation's starting or available capital.

### Prediction rules

- Use the existing `predicted_up` value for each model. Do not change prediction thresholds, model parameters, or calls inside the profitability calculation.
- Use Optimized Logistic Regression as the proposed primary model and Random Forest as the comparison model. Keep their prediction results separate in outputs.
- Identify each configured model by its exact model identifier. If that exact identifier is unavailable, stop with an error listing the requested and available identifiers; do not substitute an alias or another model.
- Include low-confidence predictions in accuracy and trading eligibility checks; do not filter them out. Report their counts and results separately.
- For dry-run reporting, a prediction is low confidence when its probability is within **five percentage points, inclusive**, of that model's applicable decision threshold:

  `abs(probability_up - threshold) <= 0.05`

- Obtain the applicable threshold from the corresponding approved model configuration or saved artifact. If it cannot be identified, record the threshold and low-confidence classification as unavailable. Do not infer a threshold from a probability or model name.

### Trading rules

- **Up:** buy at the target session's open, then sell at that session's close.
- **Not Up:** remain in cash for that session.
- Use a signal for a trade only if it was eligible strictly before the target session opens.
- Label each record as a live issued forecast or a historical reconstruction. Keep those sources separate in reporting; never backdate a forecast or describe a reconstruction as a live issuance.
- Calculate each model and source type as an independent strategy, benchmark, ledger, and summary group. For example, live forecasts and historical reconstructions must not share portfolio balances or be counted together. A synthetic dry run keeps its own synthetic run label in addition to its `historical_reconstruction` source type.

### Transaction costs

- Charge **0.10% of transaction value on each purchase and each sale** (`cost_rate = 0.001` per side).
- This is the combined cost allowance for the dry run. Additional slippage is zero; do not add a second slippage charge.
- Include purchase costs when sizing an affordable position. With available cash `C`, opening price `O`, and per-side cost rate `f`:

  `shares = C / (O * (1 + f))`

- For sale price `P`, gross proceeds are `shares * P`, sale cost is `shares * P * f`, and net proceeds are `shares * P * (1 - f)`.
- Keep full precision during calculations; round only for display. Report strategy and benchmark costs separately, and provide their combined total if the scorecard needs one total.
- Cash earns zero and incurs no transaction cost.

### Buy-and-hold benchmark

- Use the same USD 10,000 starting capital, five stocks, initial USD 2,000 allocations, and evaluation dates as the strategy.
- Buy each stock at its first evaluation-session open and sell at its final evaluation-session close. Do not rebalance between stocks.
- Apply the same 0.10% transaction cost on initial purchases and final sales.
- Use raw bar prices and adjust held share quantities for each applicable split exactly once. Do not also split-adjust those same raw prices in the benchmark calculation.
- Exclude dividends from both strategy and benchmark returns.

## 2. Calculation definitions

These formulas define the reported figures. For a strategy that sells after every eligible Up signal, the ticker allocation is cash at each session close. The benchmark may retain holdings overnight.

### Directional accuracy

The existing `actual_up` label is the outcome for a scored prediction; equality in the underlying split-neutral close comparison is Not Up. Do not use an open-to-close trading result as the prediction label.

`directional accuracy = correct scored predictions / scored predictions`

Report the number of scored predictions with accuracy. If there are none, accuracy is unavailable, not zero. Track whether a prediction has a known outcome separately from whether its price data permits a trade. A missing entry price can prevent trading without changing an otherwise known directional outcome. A missing prediction, late/ineligible signal, or unknown outcome is logged with its reason and is not silently counted as correct or incorrect.

### Net portfolio return and excess return

For either portfolio:

`net profit/loss = ending portfolio value - starting capital`

`net return = ending portfolio value / starting capital - 1`

`excess return (percentage points) = 100 * (strategy net return - benchmark net return)`

The percent values are subtracted directly. For example, a 5% strategy return minus a 4% benchmark return is 1 percentage point of excess return.

At each session close:

`daily return = ending portfolio value / prior ending portfolio value - 1`

The initial portfolio value is the USD 10,000 starting capital. The daily-return series must compound to the same terminal value as the ledger. Benchmark exit costs are applied on final liquidation, as in the calculation plan.

### Trade results

- A completed trade is one eligible Up buy followed by its same-session close sale.
- Trade net profit/loss is net sale proceeds minus the cash spent on purchase, including purchase and sale costs.
- Winning trade: net profit/loss greater than zero. Losing trade: less than zero. Break-even trade: exactly zero.
- Proposed dry-run win rate: `winning completed trades / completed trades`. Break-even trades remain in the denominator and are reported separately. If no trades completed, win rate is unavailable.

### Win conditions

- Positive-return condition: strategy net return is strictly greater than zero.
- Benchmark-outperformance condition: excess return is strictly greater than zero.
- Overall backtest win: both conditions are true. Show both conditions even when either fails.

## 3. Operational interpretations for the dry run

These interpretations make the approved assumptions usable in a repeatable dry run. They are not additional official-evaluation approvals.

1. **Timing evidence:** For a live forecast, require its recorded issuance timestamp to be strictly earlier than the target open. For a historical reconstruction, require that its simulated origin, inputs, fit, selection, and information cutoff precede the target open under the exchange calendar and data-availability rules. Mark it as reconstruction in every output. Do not treat a target bar's publication time as the forecast's issuance time.
2. **Missing entry price:** Keep the allocation in cash, make no trade, and record an exclusion with the prediction and reason. A prediction with a known actual direction may still count in directional accuracy if its timing meets the scoring policy.
3. **Missing required exit or valuation price:** Mark the affected result incomplete. If a trade entry was possible but its exit is unresolved, record the unresolved position and lock that ticker's subaccount against later trades; do not reuse its stale cash balance. Other tickers remain independent. Do not invent a value, silently drop the holding, or publish a complete return for an unresolved position. A missing entry remains cash and does not, by itself, invalidate the strategy portfolio.
4. **Duplicates and matching:** Match predictions to prices by `(ticker, target_date)`. Reject duplicate primary-model predictions or duplicate price bars for the same ticker and date rather than choosing one arbitrarily.
5. **Trade counts:** Count only completed buy-and-sell pairs as completed trades. Report break-even trades separately. An excluded prediction is not a trade.
6. **Low confidence:** Compare the existing probability with its recorded applicable model threshold using the inclusive formula above. If either value is unavailable, report the classification as unavailable, while retaining the prediction itself.
7. **Daily values and costs:** Keep per-stock subaccount values, then sum them for the portfolio record. Show strategy costs, benchmark costs, and combined costs distinctly to avoid ambiguity in Rico's total-cost field.

## 4. Required records and outputs

### Prediction and trade ledger

Retain one auditable prediction record per ticker, target date, and model, including:

- Origin and target dates; ticker; model name/version; `predicted_up`; probability; applicable threshold; low-confidence status.
- Source type (live issuance or historical reconstruction), timing evidence, and snapshot/configuration identifiers.
- `actual_up`, correctness, scoring eligibility, trading eligibility, and any exclusion reason.
- Matched raw target open/close, shares, action, entry/exit costs, cash before/after, and trade net profit/loss when a trade completes.

### Daily portfolio records

For each evaluation session, retain the date, beginning portfolio value, ending value, daily return, and per-stock cash/holdings/value for both strategy and benchmark. Include transaction costs applied that day and note final benchmark liquidation.

### Summary outputs

Report at minimum:

- First/last evaluation dates, run timestamp, data source/frequency, snapshot reference, strategy/configuration version, and model version.
- Scored prediction count, correct count, directional accuracy, coverage/exclusions, and low-confidence counts/results (including unavailable-threshold counts).
- Strategy and benchmark ending values, net profit/loss, net returns, and excess return in percentage points.
- Completed trade count; winning, losing, and break-even trade counts; and trade win rate.
- Strategy costs, benchmark costs, and total costs.
- Daily portfolio records, prediction/trade ledger, exclusions and reasons.
- Positive-return and benchmark-outperformance conditions, plus the overall two-condition result.

### Compatibility with Rico's scorecard

Populate the fields in `origin/results-scorecard-draft:RESULTS.md` from run outputs: tested dates, explicit prediction source, instruments/frequency, strategy version/commit, run date/environment, starting capital, position sizing, costs, benchmark, output reference, ending value, net profit/loss, strategy return, benchmark return, excess return, eligible/scored/correct/incorrect prediction counts, pending/missing outcome counts where known, trades, wins/losses, win rate, and total costs. Keep units consistent and link or preserve the supporting output. `sample_size` is the number of supplied prediction rows; `eligible_predictions` is the number eligible by forecast timing; `scored_predictions` is the number with a known outcome that pass scoring eligibility. Scored first/last dates and completed exchange sessions are reported separately. The implementation's reproducibility manifest records run/configuration IDs, evaluation dates, snapshot reference, code revision, source-file SHA-256, and SHA-256 checksums for generated CSVs. Recalculate an output checksum with PowerShell `Get-FileHash -Algorithm SHA256 <path>` or Python's standard-library `hashlib.sha256`.

Rico's draft also lists **profit factor, gross strategy return, maximum drawdown, and Sharpe ratio**. The approved calculation plan and required outputs do not define those measures or all their calculation conventions. In particular, gross return needs an agreed treatment of transaction costs, and maximum drawdown needs an agreed valuation frequency and missing-value policy. Leave gross return and maximum drawdown unpopulated until Tiffany confirms conventions. Report profit factor and Sharpe ratio as `N/A` with an explanation unless their definitions and required inputs are separately agreed; do not estimate or invent them.

## 5. Data provenance and evaluation governance

- Preserve the original approved dataset through **December 1, 2026** and its existing model configuration. Do not overwrite or refresh those artifacts for the dry run.
- Janelle's revised documentation on `origin/feature/data-strategy-report` describes a separate local Alpaca refresh through **December 3, 2026**. It explicitly says that refresh does not replace the approved snapshot, was not committed, and changed no model configuration or artifact. Treat it as a verification report, not as the approved dataset or as dry-run results.
- For the December 8 dry run, use synthetic fixtures or older historical data. Label dry-run records and output paths clearly; do not write them into official results or present them as official performance.
- Use the existing exchange calendar and data-availability rules. Record the source, snapshot ID/reference, exact evaluation dates, run timestamp/time zone, configuration version, model version, and code commit for every run.
- Official evaluation requires separate authorization. Before it, confirm and freeze the exact data snapshot, date window (the strategy card requires the last 21 completed U.S. trading sessions), model/configuration and thresholds, timing eligibility, corporate-action treatment, and all assumptions. Do not change rules after inspecting official outcomes; report results even if the win conditions fail.

### Items to confirm before official evaluation

1. The exact approved snapshot reference and that the December 1 dataset/model artifacts remain the official inputs.
2. The optimized Logistic Regression artifact/version and applicable threshold for each ticker; Janelle's report says it was not confirmed whether the 55% cutoff is shared or ticker-specific. Confirm the Random Forest comparison configuration too.
3. How official low-confidence flags are defined. The inclusive five-percentage-point rule in this document is approved for dry-run reporting; Janelle documented differences among current application/model confidence rules.
4. The exact official run cutoff, source type, and evidence accepted for historical replay timing. Janelle's report says the 8:15 p.m. ET publication cutoff was not verified by her.
5. Whether any scorecard metrics beyond the required outputs (profit factor, maximum drawdown, Sharpe ratio) should be defined and reported.

## 6. Source documents

- [`docs/backtesting-calculation-plan.md`](backtesting-calculation-plan.md) — approved arithmetic and proposed simulation rules.
- [`STRATEGY.md`](../STRATEGY.md) and [`RESULTS.md`](../RESULTS.md) — current-branch strategy and scorecard requirements.
- `origin/feature/data-strategy-report:docs/data-report.md` and `origin/feature/data-strategy-report:STRATEGY.md` — Janelle's revised data and strategy documentation, read without switching or merging branches.
- `origin/results-scorecard-draft:RESULTS.md` — Rico's scorecard draft, read without switching or merging branches.
