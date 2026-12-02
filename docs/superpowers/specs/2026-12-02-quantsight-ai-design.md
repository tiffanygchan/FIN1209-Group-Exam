# QuantSight AI Design

**QuantSight AI: A Machine Learning-Based Stock Movement Prediction and Backtesting System with Market Regime Detection**

*See beyond the numbers.*

FIN1209 Technical Analysis for Investments final project · December 2, 2026 · Proposed design

## Objective

QuantSight AI is a web application for the FIN1209 class and professor. After a stock's latest completed session, it estimates the probability that its next trading-session close will be higher. It replays forecasts across user-selected historical dates and grades them against actual market outcomes. The research questions are whether machine learning improves on simple technical rules and whether knowing the broader market regime adds predictive value.

The demonstration succeeds when a user can choose a stock, see a dated forecast and estimated probability, reproduce a historical score from the prediction rows, and see how that model compares with the baselines. A measured result at or below a baseline is a valid research outcome. The scope ends at direction forecasting and evaluation. Price targets, order execution, portfolio P&L, and intraday signals are outside this release.

## Approaches considered

| Approach | What it buys | Trade-off |
| --- | --- | --- |
| Fixed holdout replay | One fitted model per candidate and an easily reproduced benchmark | Historical date selection is confined to the holdout, and model weights remain fixed as markets change |
| Scheduled walk-forward replay with a fixed benchmark | Flexible dates with period-appropriate training and a stable score for the report | Requires tracking model cutoffs, caching forecasts, and explaining two evaluation views |
| Refit and retune each session | Updates the model as quickly as labels mature | Repeats closely similar fits, makes an interactive demo harder to run, and adds little value for testing the regime features |

The proposal is scheduled walk-forward replay plus a fixed final benchmark. Fit one model per ticker so each forecast can be explained and reproduced independently. Pooling across symbols could add training examples, but would require controlling shared dates and testing whether the pooled model generalizes across stocks. Python 3.12, pandas, scikit-learn, Streamlit, Plotly, SQLite, and pytest provide one stack for the demo. Keep provider, feature generation, model evaluation, and UI code separate within one repository and one process.

## Data and session timing

- **Provisional market.** U.S.-listed `AAPL`, `MSFT`, `AMZN`, `JPM`, and `XOM` as the initial searchable ticker list. Use `SPY` as a broad-market proxy. Use the same universe for the class report and disclose that it represents a few preselected, liquid stocks. The market choice is pending confirmation.
- **Proposed provider.** Use Alpaca's authenticated historical stocks API with `timeframe=1Day`, `feed=sip`, and `adjustment=raw`, plus forward and reverse split records. Obtain the longest validated common history starting as early as January 2016. The first implementation task verifies access, volume semantics, close agreement with exchange closes on sampled ordinary and shortened sessions, split coverage, and the latest available bars. The app names the source, feed, and latest available session. [Alpaca historical bars](https://docs.alpaca.markets/us/v1.1/reference/stockbars) · [Corporate actions](https://docs.alpaca.markets/us/reference/corporateactions-1) · [Market Data API coverage](https://docs.alpaca.markets/us/v1.1/docs/about-market-data-api)
- **Session availability.** Store dates in `America/New_York` session terms and use the exchange calendar for trading dates and session closes. Use 20:15 ET as the conservative daily publication cutoff for the candidate feed, including shortened sessions. Verify that availability rule in the first task. November 26, 2026 is Thanksgiving, and the NYSE closes its regular session early on November 27. Exclude in-progress sessions even when the provider returns a partial daily bar. The next eligible target is the next scheduled session after the most recent available input session. If its open has passed and no forecast was issued before the open, mark the live forecast unavailable and show the data date. [NYSE hours and holiday calendar](https://www.nyse.com/trade/hours-calendars) · [Alpaca bar aggregation](https://docs.alpaca.markets/us/v1.4.2/docs/market-data-faq)
- **Price definition.** The label is `UP` when the target session's close is higher than the previous session's close in equivalent share units. `NOT UP` includes lower and unchanged closes. Use raw closes and causally chain split factors from their effective sessions. Keep cash-dividend moves in the price target. Retain raw display closes, their split-neutral change, and any split annotation. A feature row at session `t` cannot depend on a split effective after `t`. A split on the target date can normalize the observed outcome once that date completes. When a split or close fails validation, skip affected forecasts or outcomes and report the coverage loss.
- **Data quality and caching.** Normalize dates to the exchange calendar, reject invalid or conflicting bars, deduplicate exact repeats, and preserve gaps. Never forward-fill prices or let a missing bar turn a later close into a one-session label. Reset affected rolling features at a gap and require warm-up again. Cache validated bars and split records in SQLite, batch symbols and paginate, then refresh missing or newly eligible dates. Cache feature/model results by data snapshot, ticker, and model-policy version. A date-range change filters cached predictions without calling the provider again. Preserve the last successful snapshot and clearly date it if refresh fails.
- **Provenance.** Record provider, feed, fetch time, snapshot ID, covered session dates, and model policy with results. Historical replay reconstructs what could have been calculated from completed sessions using the current historical snapshot. Provider corrections are a limitation unless archival vintages are available. Record live forecasts with their issuance and input timestamps before outcomes arrive so later corrections cannot rewrite what was actually issued.

## Features and market regimes

Use causal calculations on completed daily bars. At origin `t`, all inputs are from sessions through `t`. Derive features from split-neutral closes and split-normalized share volume.

| Feature | Initial specification |
| --- | --- |
| RSI | 14-session Wilder RSI, with 50 for a flat window |
| MACD | EMA 12 minus EMA 26, EMA 9 signal, and histogram, expressed as ratios to closing price |
| SMA and EMA | Close divided by SMA 20, SMA 50, EMA 20, and EMA 50, each minus one |
| Momentum | 1-, 5-, and 20-session percentage returns |
| Volume | Volume divided by its trailing 20-session mean, minus one |
| Historical volatility | Sample standard deviation of trailing 20 daily log returns, annualized with `sqrt(252)` |

On `SPY`, define (d_t = C_t / SMA_{50,t} - 1) and (s_t = SMA_{50,t} / SMA_{50,t-5} - 1). Classify the trend as **Bullish** when (d_t > 1\%) and (s_t > 0), **Bearish** when (d_t < -1\%) and (s_t < 0), and **Sideways** otherwise. A separate **High volatility** flag is true when the current 20-session annualized volatility exceeds the 80th percentile of the previous 252 available consecutive volatility observations. The threshold excludes the current observation. A bullish, bearish, or sideways trend can have high volatility. The regime-aware model receives one-hot trend flags and this volatility flag. The dashboard describes these as broad-market signals and uses the same session as the forecast input.

## Models and selection

| Model family | Design |
| --- | --- |
| Always Up | Predict `UP` on every eligible row |
| Direction persistence | Predict `UP` when the latest completed return was positive, otherwise `NOT UP` |
| Training majority | Use the most frequent label in the admissible training window, resolving ties to `NOT UP` |
| Technical rule | Predict `UP` when the MACD histogram is positive, close is above SMA 20, and RSI is between 50 and 70 inclusive, otherwise `NOT UP` |
| Logistic Regression | Standardize inside the training pipeline, use L2 regularization, and validate `C` in `{0.1, 1, 10}` |
| Random Forest | Use 200 trees, seed `42`, and validate `max_depth` in `{3, 6}` and `min_samples_leaf` in `{10, 30}` |

Fit standard and regime-aware versions of both ML families. Use aligned dates for all candidates. For each family, choose a common hyperparameter setting on standard-model chronological validation and use it for both versions in the paired comparison. This keeps estimator settings and dates fixed while testing the feature contribution. Also select a headline ML candidate from the four resulting variants on validation. Report the score of the strongest validation-selected baseline alongside it.

Use expanding training history with at least 756 labeled feature rows before the first chronological validation fold. Score three consecutive 63-session folds, with each training label's outcome strictly before the first forecast origin in its validation fold. Use mean validation balanced accuracy for selection, then lower Brier score for ML ties, then a deterministic order favoring standard Logistic Regression, regime-aware Logistic Regression, standard Random Forest, and regime-aware Random Forest. Resolve tuning ties toward lower `C`, shallower trees, or larger leaves. Resolve baseline ties in the order in the table. Calibration uses sigmoid fitting on out-of-fold probabilities from chronological splits of the selected configuration that precede the consuming fit cutoff. Raw probabilities used for validation ranking must be explicitly identified when Brier score breaks a tie. Apply the resulting calibrator only to later predictions. Require both classes for all model fits and calibration, and surface insufficient history when the requirements fail. [scikit-learn time-series validation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) · [Probability calibration](https://scikit-learn.org/stable/modules/calibration)

Display estimated `P(UP)` and direction. `P(UP) > 0.50` predicts `UP`. Flag **Low confidence** when `max(P(UP), 1 − P(UP)) < 0.55`. Keep low-confidence predictions in evaluation denominators. Report Brier score on probability estimates and show a reliability plot for the fixed benchmark when there are enough predictions to populate bins. These are probability and confidence rules for the prototype, subject to design review.

## Replay and final evaluation

Each prediction record includes ticker, model and variant, forecast origin date, target date, model fit and configuration selection cutoffs, estimated probability when available, predicted direction, regime, high-volatility flag, actual direction when known, and correctness. The usual input/output timing is:

```text
Latest available inputs through session t
    → form features and issue forecast for the next exchange session
    → after that target session completes and its bar is available, assign actual direction
    → count the outcome and show the original forecast beside it
```

**Custom backtest.** Date inputs refer to inclusive target-session dates. On the first eligible forecast origin of each calendar month, train from eligible labels available before that origin. Score each subsequent origin using its current features and reuse the monthly model until the next fit. A window beginning mid-month reuses the same model as a broader window containing those dates. Historical anchors before the benchmark choose configurations using only their own earlier validation periods. At and after the benchmark boundary, preserve the pre-benchmark configuration choice. Monthly replay and live fits may learn weights from earlier outcomes available before their origins. This routine produces replay results, with its own visible date bounds, separate from the fixed benchmark artifact.

**Final benchmark.** Freeze the ticker universe, feature definitions, model and baseline policies, fitted weights, calibration, and data snapshot before scoring target dates November 3, 2025 through October 30, 2026 inclusive. Fit and validate using only data before the first benchmark forecast origin. All candidates score the same eligible target sessions with the same grading rules. Present the final metrics for every candidate and the same-family regime-aware minus standard balanced-accuracy differences. Preserve the predictions, counts, cutoffs, and source metadata behind the report. These final outcomes never select a champion, hyperparameters, confidence threshold, or modeling rules. A revised experiment requires a fresh future evaluation period to support a new out-of-sample claim.

**November 2–December 2, 2026 demo.** Offer those input dates as a preset. Use only completed, provider-available targets in the range, and disclose the requested dates, latest graded date, and number of outcomes. The sample can show whether predictions matched actual closes, while the longer benchmark supplies the comparison across ML variants and baselines.

**Metrics.** Report directional accuracy `(TP + TN) / N`, balanced accuracy `(UP recall + NOT UP recall) / 2`, UP precision, UP recall, UP F1, and a confusion matrix with actual rows and predicted columns in `[NOT UP, UP]` order. Show `N`, each class's count, and eligible-session coverage. Return `N/A` for undefined metrics, including balanced accuracy when either actual class is missing and precision when there are no predicted positives. Compute F1 as `2TP / (2TP + FP + FN)` when its denominator is positive. An empty range produces a dated availability message and no numeric scores. Show regime and volatility breakdowns with sample counts so a small subgroup cannot masquerade as general evidence.

## Web experience

```text
QuantSight AI                                            See beyond the numbers.
[Search supported ticker]                Source: Alpaca SIP · Data through: [date]

Forecast       [Target session]   [UP / NOT UP]   [P(UP)]   [Low confidence if applicable]
Market regime  [Bullish / Bearish / Sideways]     [High volatility if applicable]

Backtest       [Start date] [End date] [Run backtest]   [Nov 2–Dec 2 preset]
               [Accuracy cards] [Confusion matrix]   [Graded sessions / coverage]
               [Price and forecast markers]          [Forecast / actual / correct table]

Model comparison  [Fixed test dates] [Baselines and both variants per ML family]
                  [Regime value by family]            [Evaluation method and cutoffs]
```

The forecast view reports the ticker, input session, target session, probability, model, and data timestamp. The backtest view uses an accessible correct/incorrect label as well as chart markers and supports sorting the rows without recomputing results. The benchmark view makes the date bounds, sample size, metric definitions, and regime comparison visible. Use explicit states for unavailable credentials, unsupported ticker, reversed dates, missing bars, insufficient training history, no completed outcomes, and stale data.

## Verification and GitHub collaboration

- Verify the feature frame is invariant on past dates if later prices, volume, splits, or proxy observations change. Verify future observations cannot alter an already issued forecast.
- Cover ties in closing price, splits, missing adjacent sessions, weekends, Thanksgiving, early closes, incomplete bars, the monthly anchor, the date-range filter, exact metric denominators, and single-class samples with deterministic fixtures.
- Fit both estimators on chronological fixtures. Verify fold ordering, model/threshold selection, calibration, and matching paired evaluation rows. Change benchmark labels in a test and verify the chosen configuration, weights, and probabilities stay the same while the measured scores can change.
- Verify the UI using deterministic test fixtures and conduct a separate live-data smoke test with team-provided credentials. Keep synthetic fixtures in tests. Store credentials and provider snapshots outside version control. Store sanitized benchmark results or fingerprints as permitted by the data agreement.
- Use topic branches and PRs targeting `main`. Each PR documents the change, checks, and any effect on feature timing or evaluation. A teammate reviews each PR and checks pass before merge. Suggested order is data and sessions, features and regimes, models and replay, then the web UI and demo documentation. Keep API secrets out of PRs and run fixture-based checks without credentials. [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow)
- The course deliverables are a runnable dashboard, a reproducible benchmark report and prediction table, a README with setup and demo instructions, and PR evidence of collaboration. The first implementation milestone is a genuine data round trip for one ticker and `SPY` before model or UI work proceeds.
