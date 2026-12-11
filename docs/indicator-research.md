# Technical Indicators Reference Table and Market Regime Rules

**Project:** QuantSight AI  
**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Status:** Revised for follow-up review

## 1. Objective

This document explains the technical indicators, optimization features, market-regime rules, model-selection process, and prediction settings used by QuantSight AI.

It includes:
- Indicator meanings and calculation windows.
- Formulas and illustrative examples.
- Market-regime thresholds.
- Optimization feature groups.
- Model-selection and calibration rules.
- Project source-code references and external references.
- Verification status for saved model details and remaining limitations.

The document distinguishes features calculated by the source code from features confirmed as inputs to the final saved AAPL champion model.

## 2. Data Provider and Market Data Configuration

The following configuration is based on `src/quantsight/provider.py`.

| Item | Configuration | Verification |
|---|---|---|
| Data provider | Alpaca | Confirmed by project configuration and saved AAPL manifest |
| Data feed | SIP | Confirmed in provider code and AAPL manifest |
| Timeframe | `1Day` | Confirmed in provider code |
| Price adjustment | Raw prices; split information retrieved separately | Confirmed in provider code |
| Bars endpoint | `/v2/stocks/bars` | Confirmed in provider code |
| Corporate-actions endpoint | `/v1/corporate-actions` | Confirmed in provider code |
| Split types | `forward_split` and `reverse_split` | Confirmed in provider code |
| History start constant | `2016-01-01` (`HISTORY_START`) | Confirmed in provider code; used as the lower bound for split-history retrieval |
| Trading sessions | Only completed sessions are requested | Confirmed in provider code |
| Bar fields | Symbol, session, open, high, low, close, volume | Confirmed in provider data structure |
| Split fields | ID, symbol, session, processed date, ratio | Confirmed in provider data structure |
| Request attempts | Up to 3 attempts, subject to retry conditions | Confirmed in provider code |
| Retryable HTTP statuses | 429, 500, 502, 503, and 504 | Confirmed in provider code |
| Connection errors and timeouts | Retried, subject to retry conditions | Confirmed in provider code |
| API credentials | `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` environment variables | Confirmed in provider code |

**Retry clarification:** The provider allows up to three request attempts. It retries the listed HTTP statuses and connection errors/timeouts. A retry may stop early if it is the final attempt or the calculated delay exceeds the configured limit. Therefore, not every request failure is guaranteed to receive three attempts.

**History clarification:** `HISTORY_START` is used as the lower bound when retrieving corporate-action split information. It should not be interpreted as proof that every market-bar request is restricted to data beginning on that date.

**Account check:** Janelle reported that the Alpaca dashboard showed Paper Trading and the Basic subscription on December 5, 2026. No paid plan was reported.

**Data note:** The application uses completed trading sessions. The reported data cutoff for the December 5 prediction evidence was December 3, 2026.

**Project reference:** [P1]

## 3. Standard Technical Indicators and Features

The following calculations are defined in `src/quantsight/features.py`.

The examples are illustrative calculations to explain the features. They are not claimed to be actual QuantSight AI predictions or historical observations.

| Indicator / Feature | What it measures | Calculation window and formula | Illustrative example | Reference |
|---|---|---|---|---|
| RSI | Recent upward versus downward price momentum | 14 periods using Wilder's average; RSI = 100 − 100 / (1 + RS) | RSI of 65 indicates stronger recent gains than losses | [P2], [R1] |
| MACD | Difference between short- and long-term price averages | EMA(12) − EMA(26), normalized by price | EMA(12) of 105 and EMA(26) of 102 gives raw MACD of 3 before normalization | [P2], [R2] |
| MACD Signal | Smoothed MACD trend | 9-period EMA of MACD, normalized by price | If the signal is below MACD, MACD is above its signal line | [P2], [R2] |
| MACD Histogram | Difference between MACD and its signal | (MACD − Signal) / price | A positive histogram means MACD is above its signal | [P2], [R2] |
| SMA 20 | Average closing price over 20 sessions | Sum of the last 20 closes / 20 | If the 20 closes average 100, SMA 20 = 100 | [P2], [R3] |
| SMA 50 | Average closing price over 50 sessions | Sum of the last 50 closes / 50 | If the 50 closes average 98, SMA 50 = 98 | [P2], [R3] |
| EMA 20 | More recent-price-sensitive average over 20 sessions | Exponential moving average, span 20, `adjust=False` | A recent price increase has a stronger immediate effect than an older price | [P2], [R3] |
| EMA 50 | More recent-price-sensitive average over 50 sessions | Exponential moving average, span 50, `adjust=False` | A 50-session EMA changes as new closing prices arrive | [P2], [R3] |
| SMA 20 gap | Distance between current price and SMA 20 | Current price / SMA 20 − 1 | Price 105 and SMA 20 of 100 gives +5% | [P2] |
| SMA 50 gap | Distance between current price and SMA 50 | Current price / SMA 50 − 1 | Price 95 and SMA 50 of 100 gives −5% | [P2] |
| EMA 20 gap | Distance between current price and EMA 20 | Current price / EMA 20 − 1 | Price 102 and EMA 20 of 100 gives +2% | [P2] |
| EMA 50 gap | Distance between current price and EMA 50 | Current price / EMA 50 − 1 | Price 98 and EMA 50 of 100 gives −2% | [P2] |
| One-session return | Price change over one trading session | Current close / previous close − 1 | Close rises from 100 to 102: return = +2% | [P2] |
| Momentum 5 | Price performance over five sessions | Current close / close five sessions earlier − 1 | Price rises from 100 to 105: momentum = +5% | [P2] |
| Momentum 20 | Price performance over twenty sessions | Current close / close twenty sessions earlier − 1 | Price falls from 100 to 95: momentum = −5% | [P2] |
| Relative volume | Current trading volume compared with its 20-session average | Current volume / 20-session average volume − 1 | 75,000 shares versus a 100,000 average gives −0.25 | [P2] |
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

The optimization code defines six feature groups. The following table maps each group to its actual feature additions.

| Feature group | Included feature columns |
|---|---|
| `technical` | `STANDARD_FEATURES` only |
| `relative_volume` | `STANDARD_FEATURES` + `relative_return_5`, `relative_return_20`, `volume_change_1d`, `volume_trend_5_20` |
| `momentum_trend` | `STANDARD_FEATURES` + `return_10`, `return_60`, `volatility_adjusted_momentum_20`, `stock_sma_50_slope_5`, `market_sma_50_gap`, `market_sma_50_slope_5` |
| `expanded` | `STANDARD_FEATURES` + all relative-volume and momentum-trend features |
| `expanded_regime` | `expanded` + `regime_bullish`, `regime_bearish`, `regime_sideways`, `high_volatility` |
| `expanded_interactions` | `expanded_regime` + `bearish_x_rsi`, `high_volatility_x_momentum_20` |

These groups are available for model comparison. Their existence does not mean every group or feature is used by the final saved champion.

**AAPL champion feature group:** The saved AAPL manifest identifies `relative_volume` as the selected feature set. The champion contains 17 selected feature columns: the 13 standard features plus the four relative-volume additions.

The exact selected columns are:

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
14. `relative_return_5`
15. `relative_return_20`
16. `volume_change_1d`
17. `volume_trend_5_20`

**Source:** Saved AAPL champion manifest.

## 5. Market-Regime Rules

The market-regime calculations are defined in `src/quantsight/features.py`.

The market proxy is SPY, as specified by `MARKET_PROXY`.

| Regime input | What it measures | Calculation or threshold | Illustrative example | Reference |
|---|---|---|---|---|
| Trend moving average | Broader market direction | SPY 50-session simple moving average | Average of the latest 50 SPY closes is 500 | [P2] |
| Trend slope | Direction of the moving average | Percentage change of the 50-session SMA over five sessions | SMA increases from 490 to 500: positive slope | [P2] |
| Bullish | Market trend with positive direction | SPY is more than 1% above its 50-session SMA and SMA slope is positive | SPY close 510, SMA 500, positive slope: Bullish | [P2] |
| Bearish | Market trend with negative direction | SPY is more than 1% below its 50-session SMA and SMA slope is negative | SPY close 490, SMA 500, negative slope: Bearish | [P2] |
| Sideways | Neither bullish nor bearish condition applies | Default classification when slope is available and neither threshold is met | SPY close 502, SMA 500, positive slope: Sideways because price is only 0.4% above the average | [P2] |
| Market volatility | Recent variability in SPY returns | 20-session annualized volatility | Daily-return standard deviation of 1% gives approximately 15.87% annualized volatility | [P2], [R4] |
| High volatility | Unusually high market volatility compared with its history | Current volatility above the previous 252-session rolling 80th percentile | If the historical 80th-percentile threshold is 20% and current volatility is 24%, High volatility applies | [P2] |

The sideways example is important: a positive slope alone does not make the regime Bullish. The SPY close must also be more than 1% above its 50-session moving average. Similarly, the Bearish classification requires price to be more than 1% below the average and the slope to be negative.

The high-volatility calculation uses `volatility.shift(1)` before calculating the rolling percentile. This excludes the current session from its historical comparison window.

### 5.1 Regime feature columns

The four regime features are:

- `regime_bullish`
- `regime_bearish`
- `regime_sideways`
- `high_volatility`

They are included in the expanded regime and expanded interaction feature groups.

Their presence in the feature-generation code does not prove that all four are selected by the final champion model.

### 5.2 Contiguous-bar rule

The feature-generation code calculates indicators and market-regime inputs within contiguous valid-bar segments.

When a missing bar occurs, it starts a new segment. Rolling indicators and other trailing calculations are recalculated within that segment rather than carrying values across the gap.

This rule applies to the stock feature calculations and the SPY proxy calculations. It helps prevent indicator windows from treating separated data segments as if they were continuous.

### 5.3 Reported application conditions

Janelle reported these application observations:

- Trend: Bearish
- Volatility: High

These are observations from the application at the time reported, not permanent market conditions.

## 6. Model Selection and Prediction Rules

The following settings are based on the project-code review of `src/quantsight/optimization.py`, `src/quantsight/models.py`, and `src/quantsight/dashboard.py`.

### 6.1 Model candidates and configuration

| Item | Setting or behavior | Verification |
|---|---|---|
| Phase 3 comparison model | Random Forest using the technical feature set | Confirmed in optimization code |
| Optimization challengers | Decision-only, Logistic Regression, Random Forest, and Boosting | Confirmed in optimization code |
| Logistic scaling | StandardScaler before Logistic Regression | Confirmed in optimization code |
| Logistic C candidates | 0.1, 1.0, and 10.0 | Confirmed in model configuration |
| Logistic maximum iterations | 1,000 | Confirmed in optimization code |
| Random Forest estimators | 200 trees | Confirmed in optimization code |
| Random Forest random state | 42 | Confirmed in optimization code |
| Random Forest maximum-depth candidates | 3 and 6 | Confirmed in model configuration |
| Random Forest `min_samples_leaf` candidates | 10 and 30 | Confirmed in model configuration |
| Boosting configuration | `max_iter=100`, `max_leaf_nodes=7`, `min_samples_leaf=30`, `early_stopping=False`, `random_state=42` | Confirmed in optimization code |
| Class-weight candidates | `None` and `balanced` for Logistic Regression and Random Forest | Confirmed in optimization code |
| Decision thresholds tested | 0.45, 0.50, and 0.55 | Confirmed in optimization code |
| Calibration options | Raw probabilities or sigmoid calibration | Confirmed in optimization code |

The class-weight candidates apply to the Logistic Regression and Random Forest optimization candidates. They should not be interpreted as class-weight options for every model family.

The fixed Phase 3 model configuration in `models.py` is distinct from the optimization challengers. The Phase 3 estimator does not set a class weight.

### 6.2 Baseline Random Forest configuration

The Phase 3 baseline uses the technical feature set and a Random Forest configuration of:

- `max_depth = 6`
- `min_samples_leaf = 10`
- `n_estimators = 200`
- `random_state = 42`

The saved AAPL manifest records the baseline forest parameters as `(6, 10)`, with `class_weight = None`, sigmoid calibration, and a decision threshold of 0.50.

The tuple `(6, 10)` represents maximum depth and minimum samples per leaf, respectively.

The optimization forest grid also tests `(3, 30)`, `(3, 10)`, and `(6, 30)`.

### 6.3 Class-weight candidates and AAPL champion

The optimization code tests the following class-weight candidates for Logistic Regression and Random Forest:

- `None`
- `balanced`

The saved AAPL champion uses:

- Model family: Logistic Regression
- Feature set: `relative_volume`
- Selected feature columns: 17
- Logistic Regression C: 1.0
- Class weight: `balanced`
- Calibration: sigmoid
- Decision threshold: 0.55

The class weight `balanced` is the selected AAPL champion setting. It is not the baseline forest setting.

### 6.4 Threshold and calibration selection

The optimization code tests the following thresholds:

- 0.50
- 0.45
- 0.55

It also compares raw probabilities with sigmoid-calibrated probabilities.

The threshold/calibration selection tie-break order is:

1. Highest mean balanced accuracy.
2. Lowest Brier score.
3. Threshold closest to 0.50.
4. Prefer raw calibration over sigmoid calibration if the preceding criteria are still tied.

This tie-break rule applies to selecting the threshold and calibration option. It is separate from the tie-break rules used to compare model candidates.

**Prediction rule:**

`Predicted Up = Probability of Up > selected threshold`

For example, if the selected threshold is 0.55 and the model probability is 0.58, the prediction is Up.

The saved AAPL champion threshold is 0.55. The saved baseline Random Forest threshold is 0.50. These values belong to different model configurations and should not be confused.

### 6.5 Sigmoid calibration

The sigmoid calibration option uses Logistic Regression with:

- `C = 1e6`
- `max_iter = 1000`

The calibrator is fitted using raw predictions from validation blocks and their corresponding actual outcomes.

The optimization process uses earlier validation-block predictions and outcomes to fit the calibrator before applying it to later validation blocks. This preserves the chronological validation structure.

Sigmoid calibration adjusts predicted probabilities. It does not change the identity of the underlying model family.

The saved AAPL champion manifest records sigmoid calibration.

### 6.6 Model-candidate tie-break and final selection

The inner model-candidate ranking uses the following tie-break order:

1. Highest mean balanced accuracy.
2. Lowest Brier score.
3. Fewer selected feature columns.
4. Prefer `class_weight = None` if the preceding criteria are still tied.

This candidate-level tie-break is different from the threshold/calibration tie-break in Section 6.4.

For final challenger selection, a challenger must:

- Achieve mean balanced accuracy strictly greater than the Phase 3 Forest baseline.
- Have an absolute Up-call gap no greater than the absolute Up-call gap of the Phase 3 baseline.

Eligible challengers are then ranked by:

1. Highest mean balanced accuracy.
2. Lowest Brier score.

The final model-selection ranking does not use the threshold-nearest-0.50 tie-break. That rule belongs to threshold/calibration selection.

### 6.7 Ensemble option

The optimization code also evaluates an ensemble option.

The ensemble is considered only when both the Logistic Regression and Random Forest methods outperform the Phase 3 Forest baseline in mean balanced accuracy.

The two component models must also demonstrate complementary errors: each model must correctly identify at least 10% of the other model's errors in both directions.

When evaluated, the ensemble uses an equal-weight average of the component probabilities. Its threshold is also calculated by averaging the component thresholds.

The ensemble is retained only when its mean balanced accuracy is at least 0.01 higher than the best single-model result. This is an absolute gain of one percentage point in mean balanced accuracy, not a 1% relative improvement.

The ensemble must still satisfy the final Up-call-bias eligibility rule.

**AAPL result:** The saved AAPL manifest records that the ensemble was skipped because both component methods did not outperform the matched Phase 3 Forest baseline.

### 6.8 Low-confidence flag

The dashboard calculates low confidence when:

`abs(probability - selected_threshold) < 0.05`

For example, if the selected threshold is 0.55 and the probability is 0.579, the difference is 0.029, or 2.9 percentage points. The low-confidence condition is met.

The historical optimization prediction output also contains a low-confidence calculation using probabilities between 0.45 and 0.55. These are separate code contexts and should not be treated as identical rules.

### 6.9 Feature influence method

The dashboard identifies the top three feature influences.

It replaces one feature at a time with that feature's training median and recalculates the prediction probability.

For example, if replacing one feature changes the predicted probability from 58% to 54%, the change is four percentage points.

This measures model sensitivity to an input. It does not establish cause and effect.

The dashboard checks whether the cached research snapshot ID matches the manifest snapshot ID before using the training reference for feature explanations. If the IDs differ, the influence explanation is not produced.

### 6.10 Forecast target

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

**Source:** Project README, Methodology and Results.

These are reported project evaluation results and have not been independently reproduced in this document.

### 7.1 Validation design

The model configuration in `src/quantsight/models.py` confirms the following validation design:

- Three chronological validation folds.
- 63 scheduled sessions per fold.
- 189 scheduled validation sessions in total.
- A minimum training history of 756 usable rows.
- Training observations precede their corresponding validation periods.
- The code excludes overlapping future outcomes from training.

The saved AAPL manifest confirms these three outer validation blocks:

| Fold | Validation period | Training rows | Scored sessions |
|---|---|---:|---:|
| 1 | January 31, 2025 – May 1, 2025 | 2,009 | 63 |
| 2 | May 2, 2025 – August 1, 2025 | 2,072 | 63 |
| 3 | August 4, 2025 – October 30, 2025 | 2,135 | 63 |

The manifest records 2,199 training rows and a latest training target date of October 30, 2025.

This is a chronological held-out validation design. The reported AAPL results should be interpreted cautiously and should not be presented as proof of future performance.

### 7.2 Ticker cohort

The optimization code defines this five-ticker cohort:

- AAPL
- MSFT
- NVDA
- AMZN
- TSLA

The reported results above and the reviewed saved champion manifest are for AAPL. Results for the other cohort tickers have not been supplied in the reviewed evidence.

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

The saved AAPL champion threshold is 0.55. The dashboard low-confidence rule checks whether the absolute difference between the probability and threshold is less than 0.05. For the reported probability of 0.579, the difference is 0.029, so the low-confidence condition is met.

The application labels this prediction as a historical reconstruction because the pre-open prediction window had already passed.

This is one recorded prediction, not evidence of general model accuracy.

## 9. Verification Status and Remaining Limitations

The following items have been checked against the saved AAPL manifest and reviewed project source code.

1. **Champion feature columns — Confirmed.** The saved AAPL champion uses the `relative_volume` feature set with 17 selected feature columns. The exact columns are listed in Section 4.2.

2. **Selected threshold and calibration — Confirmed.** The saved AAPL champion uses a 0.55 decision threshold and sigmoid calibration. The 0.50 threshold belongs to the baseline Random Forest model.

3. **Final champion specification — Confirmed.** The saved AAPL champion is Logistic Regression with C = 1.0, `class_weight = balanced`, the `relative_volume` feature set, and 17 selected columns. The manifest records 2,199 training rows and a latest training target of October 30, 2025.

4. **Other ticker results — Not confirmed.** Validation results for MSFT, NVDA, AMZN, and TSLA were not included in the reviewed AAPL manifest.

5. **Reported AAPL accuracy — README-reported.** The README reports 109 correct predictions out of 189, or 57.67%. This document has not independently reproduced that result from the final saved evaluation output.

6. **Dashboard artifact consistency — Source checks confirmed; actual local artifact consistency not fully established.** The dashboard code reads `manifest.json` and `frozen-models.pkl`, checks that the requested ticker matches the manifest, and verifies the frozen model artifact's SHA-256 hash. For feature explanations, the dashboard also compares the cached research snapshot ID with the manifest snapshot ID. The reviewed source code confirms these checks, but does not by itself establish that every local dashboard prediction artifact currently in use is the same run as the reported research results.

## 10. References and Source Files

### 10.1 Project source-code references

These files are the primary references for QuantSight AI's actual implementation and custom settings.

- **[P1]** `src/quantsight/provider.py` — Data provider, endpoints, feed, timeframe, split handling, completed-session requests, credentials, and retry behavior.
- **[P2]** `src/quantsight/features.py` — Standard indicators, moving averages, RSI, MACD, returns, volatility, market-regime calculations, and contiguous-bar handling.
- **[P3]** `src/quantsight/optimization_features.py` — Additional optimization features, interaction features, and feature groups.
- **[P4]** `src/quantsight/models.py` — Model definitions, model configuration, candidate grids, and validation-fold design.
- **[P5]** `src/quantsight/optimization.py` — Optimization, candidate comparison, class weights, calibration, ensemble evaluation, model selection, and threshold configuration.
- **[P6]** `src/quantsight/optimization_run.py` — Optimization execution and saved model artifacts and manifest.
- **[P7]** `src/quantsight/dashboard.py` — Dashboard prediction, saved artifact loading and integrity checks, low-confidence flag, and feature influence calculations.
- **[P8]** Saved AAPL champion manifest — Selected model specification, feature columns, calibration, threshold, training information, outer-fold results, and baseline configuration.

### 10.2 External technical references

The following references support general indicator definitions and calculation concepts. QuantSight's actual periods, thresholds, and implementation details are determined by its project source code, not by generic textbook defaults.

- **[R1] RSI:** London Stock Exchange Group, *Technical Analysis Indicators: Customisable Relative Strength Indices*. Explains RSI calculation and Wilder smoothing.  
  https://developers.lseg.com/en/article-catalog/article/technical-analysis-indicators-customisable-relative-strength-indices

- **[R2] MACD:** Trading Compendium, *Technical Indicator Reference: Formulas and Parameters*. Provides the conventional MACD 12/26 calculation and 9-period signal-line formula, with references to Gerald Appel's work.  
  https://tradingcompendium.com/en/technical-indicators/referencia

- **[R3] Moving averages:** Universidade NOVA de Lisboa. The previously listed institutional attribution has been corrected. The exact author and title should be checked against the linked document before being stated more specifically.  
  https://run.unl.pt/server/api/core/bitstreams/c5eb5a40-e46a-43e7-916d-703a535d076a/content

- **[R4] Volatility:** Economatica, *Formulas for Indicators*. Explains volatility calculated from log returns and annualization using 252 trading sessions for daily data.  
  https://quickguide.economatica.com/ENG/Formulas%20for%20indicators.html

## 11. Review and Handoff

**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Original Pull Request:** #15  
**Follow-up:** Documentation corrections requested after technical review of PR #15.

**Scope:** Documentation changes only. No forecasting code or datasets are modified.

This document provides calculation examples and references while distinguishing standard indicator definitions from QuantSight-specific implementation settings.

Confirmed details are based on reviewed source code and the saved AAPL manifest. Unavailable ticker evaluation results and limitations concerning the actual local dashboard artifacts are explicitly identified rather than assumed.
