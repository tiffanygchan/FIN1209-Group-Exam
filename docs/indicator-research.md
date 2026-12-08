# Technical Indicators Reference Table and Market Regime Rules

**Project:** QuantSight AI  
**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Status:** Submitted for review; remaining confirmations identified

## 1. Objective

This document explains the technical indicators, optimization features, market-regime rules, and prediction settings used by QuantSight AI.

It includes:
- Indicator meanings and calculation windows.
- Formulas and illustrative examples.
- Market-regime thresholds.
- Project source-code references and external references.
- Verification status for settings that still require confirmation.

The document distinguishes features calculated by the source code from features confirmed as inputs to the final saved champion model.

## 2. Data Provider and Market Data Configuration

The following provider configuration was documented from the project source code in `src/quantsight/provider.py`. Janelle specifically confirmed the splits endpoint and split types. The remaining provider settings still require confirmation against the source code before being treated as fully verified.

| Item | Configuration | Verification |
|---|---|---|
| Data feed | SIP | Pending source-code confirmation |
| Timeframe | 1Day | Pending source-code confirmation |
| Price adjustment | Raw; splits applied separately | Pending source-code confirmation |
| Bars endpoint | `/v2/stocks/bars` | Pending source-code confirmation |
| Splits endpoint | `/v1/corporate-actions` | Confirmed by Janelle |
| Split types | Forward split and reverse split | Confirmed by Janelle |
| Data lookback | From 2016-01-01 or earlier | Pending source-code confirmation |
| Trading sessions | Only completed sessions requested | Pending source-code confirmation |
| Bar fields | Symbol, session, open, high, low, close, volume | Pending source-code confirmation |
| Split fields | ID, symbol, session, processed_on, ratio | Pending source-code confirmation |
| Retry handling | Up to 3 attempts for HTTP 429, 500, 502, 503, and 504 | Pending source-code confirmation |
| API credentials | `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` environment variables | Pending source-code confirmation |

**Account check:** Janelle reported that the Alpaca dashboard showed Paper Trading and the Basic (free) subscription on December 5, 2026. No paid plan was used.

**Approved dataset snapshot:** The original approved dataset snapshot runs through December 1, 2026, as documented in the project README.

**Separate application-data check:** Janelle separately reported checking application data through December 3, 2026. This application-data check is not the same as the original approved dataset snapshot.

**Project reference:** [P1]

## 3. Standard Technical Indicators and Features

The following calculations are defined in `src/quantsight/features.py`.

The examples below are illustrative calculations to explain the features. They are not claimed to be actual QuantSight AI predictions or historical observations.

| Indicator / Feature | What it measures | Calculation window and formula | Illustrative example | Reference |
|---|---|---|---|---|
| RSI | Recent upward versus downward price momentum | 14 periods using Wilder's average; RSI = 100 − 100 / (1 + RS) | RSI of 65 indicates stronger recent gains than losses | [P2], [R1] |
| MACD | Difference between short- and long-term price averages | EMA(12) − EMA(26), normalized by price | If EMA(12) is 105 and EMA(26) is 102, raw MACD is 3 before normalization | [P2], [R2] |
| MACD Signal | Smoothed MACD trend | 9-period EMA of MACD, normalized by price | If the signal value is below MACD, MACD is above its signal line | [P2], [R2] |
| MACD Histogram | Difference between MACD and its signal | (MACD − Signal) / price | A positive histogram means MACD is above its signal | [P2], [R2] |
| SMA 20 | Average closing price over 20 sessions | Sum of the last 20 closes / 20 | If the 20 closes average 100, SMA 20 = 100 | [P2], [R3] |
| SMA 50 | Average closing price over 50 sessions | Sum of the last 50 closes / 50 | If the 50 closes average 98, SMA 50 = 98 | [P2], [R3] |
| EMA 20 | More recent-price-sensitive average over 20 sessions | Exponential moving average, span 20, `adjust=False` | A recent price increase has a stronger immediate effect than an older price | [P2], [R3] |
| EMA 50 | More recent-price-sensitive average over 50 sessions | Exponential moving average, span 50, `adjust=False` | A 50-session EMA changes as new closing prices arrive | [P2], [R3] |
| SMA 20 gap | Distance between current price and SMA 20 | Current price / SMA 20 − 1 | Price 105 and SMA 20 of 100 gives a gap of +0.05, or +5% | [P2] |
| SMA 50 gap | Distance between current price and SMA 50 | Current price / SMA 50 − 1 | Price 95 and SMA 50 of 100 gives −5% | [P2] |
| EMA 20 gap | Distance between current price and EMA 20 | Current price / EMA 20 − 1 | Price 102 and EMA 20 of 100 gives +2% | [P2] |
| EMA 50 gap | Distance between current price and EMA 50 | Current price / EMA 50 − 1 | Price 98 and EMA 50 of 100 gives −2% | [P2] |
| One-session return | Price change over one trading session | Current close / previous close − 1 | Close rises from 100 to 102: return = +2% | [P2] |
| Momentum 5 | Price performance over five sessions | Current close / close five sessions earlier − 1 | Price rises from 100 to 105: momentum = +5% | [P2] |
| Momentum 20 | Price performance over twenty sessions | Current close / close twenty sessions earlier − 1 | Price falls from 100 to 95: momentum = −5% | [P2] |
| Relative volume | Current trading volume compared with its 20-session average | Current volume / 20-session average volume − 1 | 75,000 shares versus a 100,000 average gives −0.25, or 0.75x average volume | [P2] |
| Volatility 20 | Recent variability of daily log returns | 20-session rolling standard deviation of log returns × √252 | If daily-return standard deviation is 1%, annualized volatility is approximately 15.87% | [P2], [R4] |

### 3.1 Formula notes

**Price gap**

`Price gap = (Current price / Moving average) - 1`

A positive result means the current price is above the moving average. A negative result means it is below.

**Relative volume**

`Relative volume = (Current volume / 20-session average volume) - 1`

For example:
- Current volume = 75,000
- Average volume = 100,000
- Relative volume = 75,000 / 100,000 − 1 = −0.25

This means volume is 0.75 times the average, or 25% below average.

The dashboard may display the ratio as `0.75x`, while the model feature is represented as `-0.25`. These are two representations of the same comparison.

**Volatility**

`Volatility 20 = Standard deviation of 20-session log returns × √252`

The code uses daily log-price differences and a 20-session rolling standard deviation. The factor √252 annualizes the daily volatility estimate.

### 3.2 Standard model feature list

`STANDARD_FEATURES` defines these 13 feature columns:

1. `rsi_14`
2. `macd`
3. `macd_signal`
4. `macd_histogram`
5. `sma_20_gap`
6. `sma_50_gap`
7. `ema_20_gap`
8. `ema_50_gap`
9. `return_1d`
10. `momentum_5`
11. `momentum_20`
12. `relative_volume`
13. `volatility_20`

These are the standard feature columns defined in code. Their definition does not prove that all 13 are selected by the final saved champion model.

## 4. Additional Optimization Features

The following features are defined in `src/quantsight/optimization_features.py`.

| Feature | What it measures | Calculation | Illustrative example | Reference |
|---|---|---|---|---|
| Relative return 5 | Five-session stock performance compared with SPY | Stock 5-session return − SPY 5-session return | Stock return +3%, SPY return +1% gives +2 percentage points | [P3] |
| Relative return 20 | Twenty-session stock performance compared with SPY | Stock 20-session return − SPY 20-session return | Stock return +4%, SPY return +5% gives −1 percentage point | [P3] |
| Volume change 1d | Change in volume from the previous session | Current volume / previous volume − 1 | Volume rises from 80,000 to 100,000: +25% | [P3] |
| Volume trend 5/20 | Recent average volume compared with the longer average | 5-session average volume / 20-session average volume − 1 | Five-day average 120,000 and 20-day average 100,000 gives +20% | [P3] |
| Return 10 | Ten-session price momentum | Current close / close ten sessions earlier − 1 | Price rises from 100 to 103: +3% | [P3] |
| Return 60 | Sixty-session price momentum | Current close / close sixty sessions earlier − 1 | Price falls from 100 to 92: −8% | [P3] |
| Volatility-adjusted momentum 20 | Twenty-session return relative to recent volatility | 20-session return / (annualized 20-session volatility × √(20/252)) | Return of 4% divided by period volatility of 5% gives 0.8 | [P3] |
| Stock SMA 50 slope 5 | Recent direction of the stock's 50-session average | Percentage change in the 50-session SMA over five sessions | SMA rises from 100 to 102: +2% | [P3] |
| Market SMA 50 gap | Distance of SPY from its 50-session SMA | SPY close / SPY 50-session SMA − 1 | SPY close 505 and SMA 500 gives +1% | [P3] |
| Market SMA 50 slope 5 | Recent direction of SPY's 50-session average | Percentage change in SPY's 50-session SMA over five sessions | SMA falls from 500 to 495: −1% | [P3] |

### 4.1 Interaction features

Two additional interaction features are calculated.

| Feature | Calculation | Illustrative example | Reference |
|---|---|---|---|
| `bearish_x_rsi` | `regime_bearish × (rsi_14 − 50) / 50` | Bearish flag = 1 and RSI = 40 gives −0.20 | [P3] |
| `high_volatility_x_momentum_20` | `high_volatility × momentum_20` | High-volatility flag = 1 and momentum = 0.05 gives 0.05 | [P3] |

These features combine market conditions with other indicators so the model can represent interactions between them.

### 4.2 Optimization feature groups

The optimization code defines six feature groups.

| Feature group | Included features |
|---|---|
| Technical | Standard features |
| Relative volume | Standard + relative-volume features |
| Momentum trend | Standard + momentum-trend features |
| Expanded | Standard + relative-volume + momentum-trend features |
| Expanded regime | Expanded + regime features |
| Expanded interactions | Expanded + regime + interaction features |

These groups are available for model comparison. Their existence does not mean every group or feature is used by the final saved champion.

The final champion's selected columns are stored in the model artifact and manifest.

## 5. Market-Regime Rules

The market-regime calculations are defined in `src/quantsight/features.py`.

The market proxy is SPY, as specified by `MARKET_PROXY`.

| Regime input | What it measures | Calculation or threshold | Illustrative example | Reference |
|---|---|---|---|---|
| Trend moving average | Broader market direction | SPY 50-session simple moving average | Average of the latest 50 SPY closes is 500 | [P2] |
| Trend slope | Direction of the moving average | Percentage change of the 50-session SMA over five sessions | SMA increases from 490 to 500: positive slope | [P2] |
| Bullish | Market trend with positive direction | SPY is more than 1% above its 50-session SMA and SMA slope is positive | SPY close 510, SMA 500, positive slope: Bullish | [P2] |
| Bearish | Market trend with negative direction | SPY is more than 1% below its 50-session SMA and SMA slope is negative | SPY close 490, SMA 500, negative slope: Bearish | [P2] |
| Sideways | Neither bullish nor bearish condition applies | Default classification when slope is available and neither threshold is met | SPY close 502, SMA 500, but slope is negative: Sideways | [P2] |
| Market volatility | Recent variability in SPY returns | 20-session annualized volatility | Daily-return standard deviation of 1% gives approximately 15.87% annualized volatility | [P2] |
| High volatility | Unusually high market volatility compared with its history | Current volatility above the previous 252-session rolling 80th percentile | If the historical 80th-percentile threshold is 20% and current volatility is 24%, High volatility applies | [P2] |

The high-volatility calculation uses `volatility.shift(1)` before calculating the rolling percentile. This excludes the current session from its historical comparison window.

### 5.1 Regime feature columns

The four regime features are:

- `regime_bullish`
- `regime_bearish`
- `regime_sideways`
- `high_volatility`

They are included in the expanded regime and expanded interaction feature groups.

Their presence in the feature-generation code does not prove that all four are selected by the final champion model.

### 5.2 Reported application conditions

Janelle reported these application observations:

- Trend: Bearish
- Volatility: High

These are observations from the application at the time reported, not permanent market conditions.

## 6. Model Selection and Prediction Rules

The following settings were recorded from the project-code review of `src/quantsight/optimization.py`, `src/quantsight/models.py`, and `src/quantsight/dashboard.py`.

| Item | Setting or behavior | Verification |
|---|---|---|
| Model families | Logistic Regression, Random Forest, and shallow gradient boosting | Reported as verified in code |
| Logistic scaling | StandardScaler before Logistic Regression | Reported as verified in code |
| Logistic regularization candidates | C = 0.1, 1.0, and 10.0 | Reported as verified in code |
| Logistic maximum iterations | 1,000 | Reported as verified in code |
| Random Forest trees | 200 estimators | Reported as verified in code |
| Random Forest random state | 42 | Reported as verified in code |
| Decision thresholds tested | 0.45, 0.50, and 0.55 | Reported as verified in code |
| Calibration options | Raw probabilities or sigmoid calibration | Reported as verified in code |
| Final model selection | Candidates are ranked by balanced accuracy, then Brier score, then closeness of the decision threshold to 0.50 | Confirmed in reviewer code review |
| Champion artifact | Stores model specification, feature columns, calibration, and threshold | Reported as verified in code |

**Important:** The settings above describe the optimization configuration. They should not be confused with the final selected model settings. The selected specification, feature columns, calibration, and threshold must be checked in the saved champion manifest.

### 6.1 Prediction threshold

The optimization process tests three possible thresholds:

- 45%
- 50%
- 55%

The selected threshold is determined by the validation process.

The prediction rule is:

`Predicted Up = Probability of Up > selected threshold`

For example, if the selected threshold is 55% and the model probability is 58%, the prediction is Up.

The 55% value is a candidate threshold, not necessarily the fixed threshold for every prediction.

### 6.2 Low-confidence flag

The dashboard calculates low confidence when:

`abs(probability - selected_threshold) < 0.05`

For example, if the selected threshold is 55% and the probability is 57%, the difference is two percentage points, so the low-confidence condition is met.

The historical optimization prediction output also contains a low-confidence calculation using probabilities between 45% and 55%. These are separate code contexts and should not be treated as identical rules.

### 6.3 Feature influence method

The dashboard identifies the top three feature influences.

It replaces one feature at a time with that feature's training median and recalculates the prediction probability.

For example, if replacing one feature changes the predicted probability from 58% to 54%, the change is four percentage points.

This measures model sensitivity to an input. It does not establish cause and effect.

### 6.4 Forecast target

The code defines the outcome using the next session's split-neutral closing price compared with the current session's split-neutral closing price.

`Actual return = Next-session close / Current-session close - 1`

A positive return is classified as Up.

Therefore, the forecast target is next-session close-to-close direction, not open-to-close trading return.

## 7. Model Evaluation and Research Notes

The project README reports the following AAPL matched validation result.

| Evaluation item | Reported result |
|---|---|
| Stock | AAPL |
| Correct predictions | 109 out of 189 |
| Directional accuracy | 57.67% |

**Source:** Project README, Methodology and Results:  
https://github.com/tiffanygchan/FIN1209-Group-Exam/blob/main/README.md

These are reported project evaluation results. The 57.67% figure is the matched validation directional accuracy reported in the README. It has not been independently reproduced in this document.

The previously listed Always-Up and Persistence baseline figures have been removed because the reviewer could not trace those figures to the evaluation output provided for review.

### 7.1 Validation design

The following validation details were recorded in the project-code review and should be checked against the final saved evaluation artifact before being treated as final run results:

- Three outer validation folds.
- 63 scheduled sessions per fold.
- 189 scheduled validation sessions in total.
- Training observations must precede the corresponding validation period.
- The code excludes overlapping future outcomes from training.
- The minimum training history is 756 usable rows.

This is a chronological held-out validation design. The reported AAPL result should be interpreted cautiously and should not be presented as proof of future performance.

### 7.2 Ticker cohort

The optimization code defines this five-ticker cohort:

- AAPL
- MSFT
- NVDA
- AMZN
- TSLA

The reported result above is for AAPL. Results for the other cohort tickers have not yet been supplied.

## 8. December 5 Application Prediction Evidence

The following application result was reported by Janelle.

| Item | Result |
|---|---|
| Stock | AAPL |
| Prediction | Up |
| Probability of Up | 57.9% |
| Confidence | Low-confidence flag |
| Application data cutoff | December 3, 2026 |
| Prediction context | Historical reconstruction |

The application labels this prediction as a historical reconstruction because the pre-open prediction window had already passed.

The December 3 application-data cutoff is separate from the original approved dataset snapshot through December 1, 2026, described in Section 2.

This is one recorded prediction, not evidence of general model accuracy.

## 9. Remaining Items for Confirmation

The following items remain open until the relevant artifacts or results are checked:

1. Exact feature columns selected in the saved champion model manifest.
2. Actual selected threshold and calibration setting in the saved manifest.
3. Exact final champion specification and training-row count for the reported AAPL run.
4. Validation results for MSFT, NVDA, AMZN, and TSLA.
5. The saved evaluation output supporting the reported AAPL result of 109 correct predictions out of 189, so the README result can be independently reproduced.
6. Provider configuration details in `src/quantsight/provider.py` that Janelle did not specifically confirm, including the bars endpoint, timeframe, feed, price adjustment, lookback, completed-session handling, bar fields, retry behavior, and API credential handling.
7. The exact author and publication metadata for the R3 technical-indicator reference should be checked against the linked repository document before final submission.

These items should remain pending until the relevant source code, saved artifacts, or evaluation outputs have been checked. Remaining confirmations should be coordinated with Janelle and JVNZ.

## 10. References and Source Files

### 10.1 Project source-code references

These files are the primary references for QuantSight AI's actual implementation and custom settings.

- **[P1]** `src/quantsight/provider.py` — data provider, endpoints, feed, timeframe, split handling, and retries.
- **[P2]** `src/quantsight/features.py` — standard indicators, moving averages, RSI, MACD, returns, volatility, and market-regime calculations.
- **[P3]** `src/quantsight/optimization_features.py` — additional optimization features, interaction features, and feature groups.
- **[P4]** `src/quantsight/models.py` — model definitions and model configuration.
- **[P5]** `src/quantsight/optimization.py` — optimization, validation, model selection, and threshold configuration.
- **[P6]** `src/quantsight/optimization_run.py` — optimization execution and saved model artifacts and manifest.
- **[P7]** `src/quantsight/dashboard.py` — dashboard prediction, low-confidence flag, and feature influence calculations.

### 10.2 External technical references

The following references support the general indicator definitions and calculation concepts. QuantSight's actual periods, thresholds, and implementation details are determined by its project source code, not by generic textbook defaults.

- **[R1] RSI:** London Stock Exchange Group, *Technical Analysis Indicators: Customisable Relative Strength Indices*. Explains RSI calculation and Wilder smoothing.  
  https://developers.lseg.com/en/article-catalog/article/technical-analysis-indicators-customisable-relative-strength-indices

- **[R2] MACD:** Trading Compendium, *Technical Indicator Reference: Formulas and Parameters*. Provides the conventional MACD 12/26 calculation and 9-period signal-line formula, with references to Gerald Appel's work.  
  https://tradingcompendium.com/en/technical-indicators/referencia

- **[R3] Moving averages:** Universidade NOVA de Lisboa (NOVA University Lisbon), RUN institutional repository. The linked document is hosted in this repository and includes technical-indicator formula material. The exact document author and title should be confirmed from its metadata before final submission.  
  https://run.unl.pt/server/api/core/bitstreams/c5eb5a40-e46a-43e7-916d-703a535d076a/content

- **[R4] Volatility:** Economatica, *Formulas for Indicators*. Explains volatility calculated from log returns and annualization using 252 trading sessions for daily data.  
  https://quickguide.economatica.com/ENG/Formulas%20for%20indicators.html

## 11. Review and Handoff

**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Pull Request:** #15  
**Status:** Submitted for review; remaining confirmations listed in Section 9.

This document provides calculation examples and references while distinguishing standard indicator definitions from QuantSight-specific implementation settings.

Unconfirmed model-artifact details, provider settings, and unavailable ticker evaluation results are explicitly identified rather than assumed.
