# Technical Indicators Reference Table and Market Regime Rules

**Project:** QuantSight AI  
**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Status:** Ready for review, pending remaining confirmations

## 1. Objective

This document explains the technical indicators, model features, market-regime rules, and prediction settings used by QuantSight AI.

It identifies calculation windows, formulas, meanings, and verification status. It distinguishes features calculated in the source code from features confirmed as inputs to the final saved model.

## 2. Data Provider and Market Data Configuration

The following information was reported by Janelle as verified in `provider.py`.

| Item | Configuration | Verification |
|---|---|---|
| Data feed | SIP | Verified in code, reported by Janelle |
| Timeframe | 1Day | Verified in code, reported by Janelle |
| Price adjustment | Raw; splits applied separately by the app | Verified in code, reported by Janelle |
| Bars endpoint | `/v2/stocks/bars` | Verified in code, reported by Janelle |
| Splits endpoint | `/v1/corporate-actions` | Verified in code, reported by Janelle |
| Split types | Forward split and reverse split | Verified in code, reported by Janelle |
| Data lookback | From 2016-01-01 or earlier | Verified in code, reported by Janelle |
| Trading sessions | Only completed sessions requested | Verified in code, reported by Janelle |
| Bar fields | Symbol, session, open, high, low, close, volume | Verified in code, reported by Janelle |
| Split fields | ID, symbol, session, processed_on, ratio | Verified in code, reported by Janelle |
| Retry handling | Up to 3 attempts for HTTP 429, 500, 502, 503, and 504 | Verified in code, reported by Janelle |
| API credentials | `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` environment variables | Verified in code, reported by Janelle |

**Account check:** Janelle reported that the Alpaca dashboard showed Paper Trading and the Basic (free) subscription on December 5, 2026. No paid plan was used.

**Data note:** The application uses completed trading sessions. The reported data cutoff was December 3, 2026.

## 3. Standard Technical Indicators and Features

The following calculations are verified in `src/quantsight/features.py`.

| Indicator / Feature | Meaning | Actual calculation | Verification |
|---|---|---|---|
| RSI | Measures recent price momentum | 14 periods, using Wilder's average | Verified in code |
| MACD | Measures the difference between short- and long-term exponential averages | EMA(12) − EMA(26), divided by price | Verified in code |
| MACD Signal | Smooths the MACD value | 9-period EMA of MACD, divided by price | Verified in code |
| MACD Histogram | Measures the difference between MACD and its signal | (MACD − Signal) / price | Verified in code |
| SMA 20 | Average price over 20 sessions | 20-session rolling mean | Verified in code |
| SMA 50 | Average price over 50 sessions | 50-session rolling mean | Verified in code |
| EMA 20 | Exponential average over 20 sessions | EMA with span 20, `adjust=False` | Verified in code |
| EMA 50 | Exponential average over 50 sessions | EMA with span 50, `adjust=False` | Verified in code |
| SMA 20 gap | Distance between price and SMA 20 | Price / SMA 20 − 1 | Verified in code |
| SMA 50 gap | Distance between price and SMA 50 | Price / SMA 50 − 1 | Verified in code |
| EMA 20 gap | Distance between price and EMA 20 | Price / EMA 20 − 1 | Verified in code |
| EMA 50 gap | Distance between price and EMA 50 | Price / EMA 50 − 1 | Verified in code |
| One-session return | Previous-session price change | Price percentage change over 1 session | Verified in code |
| Momentum 5 | Five-session price momentum | Price percentage change over 5 sessions | Verified in code |
| Momentum 20 | Twenty-session price momentum | Price percentage change over 20 sessions | Verified in code |
| Relative volume | Compares current volume with its 20-session average | Current volume / 20-session average volume − 1 | Verified in code |
| Volatility 20 | Measures recent price variability | 20-session standard deviation of log returns, annualized using √252 | Verified in code |

### 3.1 Formula notes

**Price gap formula**

For the moving-average distance features:

`Price gap = (Current price / Moving average) - 1`

A positive value means the price is above the moving average. A negative value means it is below.

**Relative volume formula**

`Relative volume = (Current volume / 20-session average volume) - 1`

For example, a relative-volume value of -0.25 corresponds to current volume being 0.75 times the 20-session average.

**Volatility formula**

`Volatility 20 = Standard deviation of 20-session log returns × √252`

The code uses daily log-price differences and a 20-session rolling standard deviation.

### 3.2 Model feature list

`STANDARD_FEATURES` explicitly defines the following 13 features:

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

These are the standard feature columns defined in code. The final saved champion model's actual selected columns depend on the optimization result.

## 4. Additional Optimization Features

The following additional features are verified in `src/quantsight/optimization_features.py`.

| Feature | Meaning | Actual calculation | Verification |
|---|---|---|---|
| Relative return 5 | Stock performance compared with SPY | Stock 5-session return − SPY 5-session return | Verified in code |
| Relative return 20 | Stock performance compared with SPY | Stock 20-session return − SPY 20-session return | Verified in code |
| Volume change 1d | One-session volume change | Current volume / previous volume − 1 | Verified in code |
| Volume trend 5/20 | Recent volume trend | 5-session average volume / 20-session average volume − 1 | Verified in code |
| Return 10 | Ten-session price momentum | Price percentage change over 10 sessions | Verified in code |
| Return 60 | Sixty-session price momentum | Price percentage change over 60 sessions | Verified in code |
| Volatility-adjusted momentum 20 | Momentum relative to volatility | 20-session return / 20-session volatility | Verified in code |
| Stock SMA 50 slope 5 | Change in stock's 50-session SMA | 50-session SMA percentage change over 5 sessions | Verified in code |
| Market SMA 50 gap | Distance of SPY from its 50-session SMA | SPY close / SPY 50-session SMA − 1 | Verified in code |
| Market SMA 50 slope 5 | Change in SPY's 50-session SMA | 50-session SMA percentage change over 5 sessions | Verified in code |

### 4.1 Interaction features

Two additional interaction features are calculated:

- `bearish_x_rsi`: Bearish regime indicator × (RSI − 50) / 50.
- `high_volatility_x_momentum_20`: High-volatility indicator × 20-session momentum.

### 4.2 Optimization feature groups

The optimization code defines six feature groups:

| Feature group | Included features |
|---|---|
| Technical | Standard features |
| Relative volume | Standard + relative-volume features |
| Momentum trend | Standard + momentum-trend features |
| Expanded | Standard + relative-volume + momentum-trend features |
| Expanded regime | Expanded + regime features |
| Expanded interactions | Expanded + regime + interaction features |

**Important:** These feature groups are available for model comparison. Their existence does not mean every group or feature is used by the final saved model.

The final champion's selected columns are stored in the model artifact and manifest.

## 5. Market-Regime Rules

The market-regime calculations are verified in `src/quantsight/features.py`.

The market proxy is SPY, as defined by `MARKET_PROXY`.

| Market Regime | Meaning | Actual calculation | Verification |
|---|---|---|---|
| Trend moving average | Measures broader market direction | SPY 50-session simple moving average | Verified in code |
| Trend slope | Measures moving-average direction | Percentage change of the 50-session SMA over 5 sessions | Verified in code |
| Bullish | Indicates an upward market trend | SPY is more than 1% above its 50-session SMA and SMA slope is positive | Verified in code |
| Bearish | Indicates a downward market trend | SPY is more than 1% below its 50-session SMA and SMA slope is negative | Verified in code |
| Sideways | Default trend classification when neither bullish nor bearish condition applies | Assigned when the slope is available and neither condition is met | Verified in code |
| Market volatility | Measures SPY price variability | 20-session annualized volatility | Verified in code |
| High volatility | Identifies unusually high market volatility | Current volatility is above the previous 252-session rolling 80th percentile | Verified in code |

The volatility threshold uses `volatility.shift(1)` before calculating the rolling percentile. This excludes the current session from its historical comparison window.

### 5.1 Current observed conditions

Janelle reported the following application observations:

- Trend: Bearish
- Volatility: High

These are observations from the application, not permanent market conditions.

### 5.2 How regimes enter the model

The four regime features are:

- `regime_bullish`
- `regime_bearish`
- `regime_sideways`
- `high_volatility`

They are included in the expanded regime and expanded interaction feature groups. The optimization process compares feature groups, so their presence in the code does not prove that the final champion uses all of them.

## 6. Model Selection and Prediction Rules

The following implementation details are verified in `src/quantsight/optimization.py`, `src/quantsight/models.py`, and `src/quantsight/dashboard.py`.

| Item | Actual setting or behavior | Verification |
|---|---|---|
| Model families | Logistic Regression, Random Forest, and shallow gradient boosting | Verified in code |
| Logistic scaling | StandardScaler before Logistic Regression | Verified in code |
| Logistic regularization candidates | C = 0.1, 1.0, and 10.0 | Verified in code |
| Logistic maximum iterations | 1,000 | Verified in code |
| Random Forest trees | 200 estimators | Verified in code |
| Random Forest random state | 42 | Verified in code |
| Decision thresholds tested | 0.45, 0.50, and 0.55 | Verified in code |
| Calibration options | Raw probabilities or sigmoid calibration | Verified in code |
| Final model selection | Based on validation performance and the Up-call-bias rule | Verified in code |
| Champion artifact | Saves model specification, feature columns, calibration, and threshold | Verified in code |

### 6.1 Prediction threshold

The optimization code tests three possible thresholds:

- 45%
- 50%
- 55%

The selected threshold is determined by the validation process. Therefore, 55% should not be described as a fixed threshold for every prediction.

The prediction rule is:

`Predicted Up = Probability of Up > selected threshold`

### 6.2 Low-confidence flag

The dashboard calculates low confidence when:

`Absolute difference between probability and selected threshold < 0.05`

This means the probability is less than five percentage points away from the selected threshold.

The historical optimization prediction output also contains a low-confidence calculation using probabilities between 45% and 55%. These are two separate code contexts and should not be treated as identical rules.

### 6.3 Influence method

The dashboard identifies the top three feature influences.

It does this by replacing one feature at a time with that feature's training median and recalculating the prediction probability.

This measures model sensitivity to an input. It does not establish cause and effect.

### 6.4 Forecast target

The code defines the outcome using the next session's split-neutral closing price compared with the current session's split-neutral closing price:

`Actual return = Next-session close / Current-session close - 1`

A positive return is classified as Up.

Therefore, the forecast target is next-session close-to-close direction, not open-to-close trading return.

## 7. Model Evaluation and Research Notes

Janelle reported the following AAPL optimization results:

| Evaluation item | Reported result |
|---|---|
| Methods compared | 8 |
| Eligible sessions | 189 |
| Selected method | Logistic Regression |
| Logistic Regression accuracy | 57.7% |
| Always-Up baseline accuracy | 54.5% |
| Persistence baseline accuracy | 54.0% |

Additional observations reported by Janelle:

- The matched Phase 3 Forest predicted Up on every session, giving it the same accuracy as the Always-Up baseline.
- Logistic Regression's advantage over Always-Up was approximately 3 percentage points on 189 sessions.
- These results should not be presented as proof that the model is reliable or consistently profitable.

### 7.1 Validation design verified in code

The model evaluation uses chronological validation:

- Three outer validation folds.
- 63 scheduled sessions per fold.
- 189 scheduled validation sessions in total.
- Training observations must precede the corresponding validation period.
- The code excludes overlapping future outcomes from training.
- The minimum training history is 756 usable rows.

This is a chronological held-out validation design. The reported AAPL results should still be interpreted cautiously and should not be presented as proof of future performance.

### 7.2 Ticker cohort

The optimization code defines this five-ticker cohort:

- AAPL
- MSFT
- NVDA
- AMZN
- TSLA

Janelle's reported results above are for AAPL. Results for the other cohort tickers have not yet been supplied.

## 8. December 5 Prediction Evidence

The following application result was reported by Janelle.

| Item | Result |
|---|---|
| Stock | AAPL |
| Prediction | Up |
| Probability of Up | 57.9% |
| Confidence | Low-confidence flag |
| Data cutoff | December 3, 2026 |
| Prediction context | Historical reconstruction |

The application labels this prediction as a historical reconstruction because the pre-open prediction window had already passed.

This is one recorded prediction, not evidence of general model accuracy.

## 9. Remaining Items for Confirmation

The following items should remain open until the relevant artifacts or results are checked:

1. Exact feature columns selected in the saved champion model manifest.
2. Actual selected threshold and calibration setting in the saved manifest.
3. Exact final champion specification and training-row count for the reported AAPL run.
4. Validation results for MSFT, NVDA, AMZN, and TSLA.
5. Whether the reported 57.7% accuracy is the exact metric from the final saved evaluation output.
6. Whether the dashboard's current prediction artifact matches the same optimization run used for the reported research results.

## 10. References and Source Files

Project source files consulted:

- `src/quantsight/provider.py`
- `src/quantsight/features.py`
- `src/quantsight/optimization_features.py`
- `src/quantsight/models.py`
- `src/quantsight/optimization.py`
- `src/quantsight/optimization_run.py`
- `src/quantsight/dashboard.py`

Additional information supplied by Janelle:

- Alpaca account and subscription check.
- Data provider configuration verification.
- Application observations and prediction evidence.
- AAPL optimization research results.

## 11. Review and Handoff

**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Status:** Ready for review, with remaining confirmations listed above.

This document distinguishes code-verified calculations from reported application observations and outstanding model-artifact details. Unconfirmed settings and results are not presented as established facts.
