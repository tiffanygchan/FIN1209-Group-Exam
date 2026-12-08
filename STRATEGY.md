# Strategy card

**Status — Draft.** This card records the approved project idea and win definition, and describes rules in the existing code for technical review. The final model configuration and evaluation rules are pending verification and sign-off before the official backtest. Numerical settings below describe the existing implementation unless explicitly marked as proposed.

## Scope and forecast

QuantSight AI predicts **Up** when the next completed U.S. trading session closes higher than the previous session in split-neutral share units. A lower or equal close is **Not Up**. The program forecasts AAPL, MSFT, NVDA, AMZN, and TSLA. SPY provides market context.

The proposed data source is **Alpaca Basic**, pending a successful free-tier check for historical SIP daily bars and stock split records. Janelle will record the results, data-integrity checks, and API limits. If access is insufficient, she will document the limitations and propose a free alternative for approval before any change. Keep credentials private and preserve the existing snapshots and model artifacts. [Course data rules](https://github.com/benjiesotelo-sudo/fin1209-vibe-coder-starter-pack/blob/ae76814/docs/data.md) · [Current provider implementation](src/quantsight/provider.py)

## Rule 1 — Historical market inputs

- **Rationale** — Recent price movement, trend, trading activity, and volatility provide inputs the models can test for a relationship with next-session direction.
- **Source** — Wilder RSI, MACD, SMA, EMA, and standard return and volatility measures. Price normalization and the relative inputs follow the team's implementation. Additional research citations and justification of the window choices are pending. [Base indicators](src/quantsight/features.py) · [Additional features](src/quantsight/optimization_features.py)
- **Parameters** — RSI over 14 sessions. MACD uses 12- and 26-session EMAs with a 9-session signal. MACD, its signal, and histogram are divided by price. SMA and EMA inputs measure price gaps against 20- and 50-session averages. Other base inputs are 1-session return, 5- and 20-session momentum, volume relative to its 20-session average, and 20-session log-return volatility annualized over 252 sessions.
- **Additional inputs in the archived Logistic Regression** — Stock return minus SPY return over 5 and 20 sessions, 1-session volume change, and the ratio of 5-session to 20-session average volume minus one.
- **Example trigger** — A 5-session stock return of 3% and SPY return of 1% produce a 2-percentage-point relative-return input. The model combines it with the other inputs to make the call.

## Rule 2 — SPY market regime

- **Rationale** — A stock's signal may behave differently in a rising, falling, or volatile market. The app displays that context, and regime-aware model variants can use it as an input.
- **Source** — Team-defined SPY trend and volatility rules using a moving average, its slope, and a trailing volatility percentile. Parameter rationale is pending technical review. [Regime implementation](src/quantsight/features.py)
- **Parameters** — Bullish when SPY is more than 1% above its 50-session SMA and the SMA's 5-session change is positive. Bearish when it is more than 1% below and the SMA's 5-session change is negative. Otherwise Sideways when history is sufficient. High volatility is a separate flag when current 20-session volatility exceeds the 80th percentile of the previous 252 volatility observations.
- **Example trigger** — SPY at 2% above its 50-session SMA with a positive 5-session SMA change is Bullish. The high-volatility flag is evaluated separately.

## Rule 3 — Logistic Regression classifier

- **Rationale** — A regularized Logistic Regression estimates how the inputs relate to the probability of Up. The archived candidate was selected using earlier chronological validation.
- **Source** — Logistic Regression, feature standardization, and sigmoid calibration as implemented in the existing optimization. [Optimization record](docs/superpowers/plans/2026-12-03-quantsight-optimization.md)
- **Parameters** — The archived candidate uses `C=1`, balanced class weights, sigmoid calibration, and the base indicators plus the four additional relative-return and volume inputs in Rule 1. It calls Up if `P(Up) > 0.55`.
- **Example trigger** — A calibrated probability of 0.58 produces Up. A probability of exactly 0.55 produces Not Up.

## Rule 4 — Random Forest classifier

- **Rationale** — A Random Forest provides a comparison model that can capture relationships among inputs that a linear model may miss.
- **Source** — Random Forest as implemented and compared in the existing project. [Model implementation](src/quantsight/models.py) · [Phase 3 record](docs/phase-3-verification.md) · [Optimization code](src/quantsight/optimization.py)
- **Parameters** — The archived fixed comparison uses the base technical inputs, 200 trees, depth 6, minimum leaf size 10, seed 42, sigmoid calibration, and an Up cutoff of `P(Up) > 0.50`. The existing project also has regime-aware variants.
- **Example trigger** — A calibrated probability of 0.53 produces Up under the archived comparison rule.

## Combining rules (if more than one)

The technical and market inputs feed each selected classifier. Each classifier applies its own probability threshold to issue its call. The archived dashboard uses Logistic Regression for its optimized forecast and a separate Random Forest comparison. SPY is the market proxy. The official primary model, comparison model, feature lists, training and refit schedule, calibration, and thresholds must be confirmed and recorded before the official run.

## Fundamentals caution

The current strategy uses historical price, volume, and split records. It does not use earnings, revenue, or valuation ratios. Use only information available at each simulated forecast time. The current replay uses completed exchange sessions, an 8:15 p.m. ET publication cutoff, and chronological fitting on earlier available outcomes. Document historical data vintage and any uncertainty about provider corrections in the official run. [Session handling](src/quantsight/sessions.py) · [Replay implementation](src/quantsight/backtest.py)

## Official evaluation and freeze

**Approved requirements.** Use the last 21 completed U.S. trading sessions before the final run. Both strategies use the same evaluation period and capital allocation with consistent applicable trading-cost assumptions. A backtest win requires a positive net strategy return after agreed costs and a strictly higher net return than buy-and-hold. Record and freeze the strategy and evaluation rules before running the official test. Keep strategy and model parameters fixed after seeing the results, and report the outcome even if either condition is missed. [Course backtesting rules](https://github.com/benjiesotelo-sudo/fin1209-vibe-coder-starter-pack/blob/ae76814/docs/backtesting.md)

**Pending technical sign-off.** Confirm the final setup in a reviewed strategy version, including the data source, as-of cutoff, model configuration, execution and holding rules, weights and starting capital, trading cost and slippage assumptions, dividend and cash treatment, and handling of unavailable calls or fills. The proposed trading rule opens a long position at the next session's open on an Up call available before that open, then exits at the close. A Not Up call stays in cash. The proposed benchmark is equal-weight buy-and-hold over the same test window. These execution and benchmark details are subject to technical verification and sign-off.


## Data and strategy verification (draft, for technical review)

Added by Janelle Dela Cruz for issue #3. Checked against `provider.py`, `data.py`, `features.py`, `models.py`, `optimization.py`, `optimization_features.py` and `backtest.py`. Not yet approved. Full data results: [data report](docs/data-report.md).

### Data source result

- Alpaca Basic (free) returned completed daily SIP bars and split records for AAPL, MSFT, NVDA, AMZN, TSLA and SPY.
- Range 2016-01-04 to 2026-12-03, 2,746 bars per symbol, 0 missing sessions against the app calendar, 0 invalid prices or volumes.
- Prices are stored raw. `features.py` builds split-neutral close and volume from the split table, applying each split factor forward only.

### Details confirmed in code

- **Target:** next close / today's close - 1 > 0. Returns within 1e-12 of zero count as 0.
- **Warm-up and gaps:** indicators need full windows. A missing bar starts a new segment, so no rolling window spans a gap. A row is usable only when all of its feature columns are complete.
- **RSI:** Wilder smoothing. The first average is the mean of the first 14 changes. RSI is 50 when there are no gains and no losses.
- **EMA:** `span = period`, `adjust = False`, full window required.
- **Archived Logistic inputs (`relative_volume` set, 17 inputs):** the 13 base inputs plus `relative_return_5`, `relative_return_20`, `volume_change_1d` and `volume_trend_5_20`.
- **High-volatility threshold:** the 80th percentile of the previous 252 volatility values, shifted one day so a day never sets its own cutoff.

### Validation and tuning

- Chronological validation only. Minimum 756 training rows, 3 folds of 63 sessions, training rows with overlapping outcomes excluded.
- Logistic C grid: 0.1, 1.0, 10.0. Forest (max depth, min leaf) grid: (3,30), (3,10), (6,30), (6,10), with 200 trees and seed 42.
- Threshold and calibration tuning (`tune_decision`): tries raw or sigmoid calibration with thresholds 0.50, 0.45 and 0.55. It ranks by mean balanced accuracy, then Brier score, then closeness to 0.50, then raw over sigmoid. Calibrators are fit only on earlier blocks.
- Selection and optimization use data before `BENCHMARK_ORIGIN` = 2025-10-31.

### Live forecast rule

`backtest.py` refuses a live forecast once the target session has opened. After that, the app labels the result a historical reconstruction.

### Flags for sign-off

1. **Low-confidence band is inconsistent.** `dashboard.py` and `cohort.py` use threshold +/- 0.05. `models.py` and `optimization.py` use a fixed 0.45 to 0.55 band.
2. **Threshold per ticker:** the archived Logistic cutoff is 0.55, but it is not yet confirmed whether the tuning code applies it to every ticker or chooses it per ticker.
3. **Final calibrator** is refit on all data passed to the tuning step.
4. **Not verified by me:** the 8:15 p.m. ET publication cutoff in `sessions.py`, and any trading return, cost or capital logic. No cost, capital or fee settings were found in `backtest.py`.
5. **Duplicate check** is structural (the bars table's primary key is symbol and session), not an independent test.
6. Raw price jumps at splits were checked for AAPL and NVDA only.

### Dec 5 example (historical reconstruction)

AAPL, target session Dec 4, 2026, inputs through Dec 3, 2026. Optimized Logistic Regression gave Up with P(Up) = 57.9% against a 55.0% cutoff, low confidence. SPY regime: Bearish, High volatility.


### Verification status: verified vs pending

**Verified** (checked against the code or a run on December 5, 2026):

| Item | Basis |
|---|---|
| Feature definitions and windows (13 standard, 10 extra, 2 interactions) | `features.py`, `optimization_features.py` |
| SPY regime and high-volatility rules | `features.py` |
| Forecast target is next-session close-to-close, not open-to-close | `features.py` |
| Chronological validation design (3 folds of 63 sessions, minimum 756 rows) | `models.py` |
| Threshold tuning tries 0.50, 0.45 and 0.55 and ranks by balanced accuracy, then Brier score, then closeness to 0.50 | `optimization.py` |
| Alpaca Basic data pull and integrity checks for the six symbols | Local run, see `docs/data-report.md` |
| December 5 AAPL result (Up, 57.9%, low confidence, historical reconstruction) | Recorded from the app |

**Agreed configuration** (confirmed by Tiffany in Teams for backtesting and the dry run; Jvnz implements the simulation):

| Item | Agreed setting |
|---|---|
| Starting capital and allocation | $10,000 total, equal $2,000 per stock across the five stocks |
| Direction | Long-only |
| Transaction cost | 0.10% per side |
| Primary model | Optimized Logistic Regression |
| Comparison model | Random Forest |
| Signal | Existing Up/Not Up calls, with no additional probability threshold |
| Low-confidence predictions | Included and reported separately |
| Execution | Up: buy at the target session's open and sell at its close. Not Up: stay in cash. |
| Shares and returns | Fractional shares, with returns compounded within each stock's allocation |
| Splits and dividends | Splits handled consistently. Dividends excluded from both strategies. |
| Missing data | Documented, and incomplete transactions flagged where the exit price is unavailable |
| Signal timing | Signals must be available before the target session opens |
| Dry run | Clearly labeled historical reconstructions, kept separate from the official evaluation |
| Evaluation window | Last 21 completed U.S. trading sessions before the final run (approved requirement above) |
| Benchmark and win rule | Equal-weight buy-and-hold over the same window. A win needs a positive net return after costs and a strictly higher net return than buy-and-hold. |
| Preservation | The original approved dataset (through December 1, 2026) and the existing model configuration are preserved. |

**Still open** (to settle with Jvnz before the official run):

| Item | Status |
|---|---|
| Exact low-confidence classification rule (dashboard threshold +/- 0.05, or the fixed 0.45 to 0.55 band) | Open. Tiffany asked to coordinate with Jvnz. |
| Slippage assumptions | Open |
| Consistent transaction cost treatment for both strategies, including how the buy-and-hold benchmark is charged | Open |
| Whether the 55% threshold applies to all stocks or varies per stock | Open. The saved champion manifest has not been checked. |
| 8:15 p.m. ET publication cutoff in `sessions.py` | Not verified by me |
| Raw price jumps at splits for AMZN and TSLA | Not checked |
| Validation results for tickers other than AAPL | Not available to me |

No existing model configuration or project snapshot was modified by this PR.
