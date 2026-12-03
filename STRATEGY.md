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
