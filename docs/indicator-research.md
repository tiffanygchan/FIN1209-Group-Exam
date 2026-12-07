# Technical Indicators Reference Table and Market Regime Rules

**Project:** QuantSight AI  
**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Status:** In Progress

## 1. Objective

This document explains the technical indicators, model inputs, and market-regime rules used by QuantSight AI.

It identifies the calculation windows, thresholds, meanings, and verification status of each feature. Items that still require confirmation against the source code are clearly marked as pending.

## 2. Data Provider and Market Data Configuration

The following settings were reported as verified in `provider.py`.

| Item | Configuration | Verification |
|---|---|---|
| Data provider feed | SIP | Verified in code |
| Timeframe | 1Day | Verified in code |
| Price adjustment | Raw; splits applied separately by the app | Verified in code |
| Bars endpoint | `/v2/stocks/bars` | Verified in code |
| Splits endpoint | `/v1/corporate-actions` | Verified in code |
| Split types | Forward split and reverse split | Verified in code |
| Data lookback | From 2016-01-01 or earlier | Verified in code |
| Trading sessions | Only completed sessions requested | Verified in code |
| Bar fields | Symbol, session, open, high, low, close, volume | Verified in code |
| Split fields | ID, symbol, session, processed_on, ratio | Verified in code |
| Retry handling | Up to 3 attempts for HTTP 429, 500, 502, 503, and 504 | Verified in code |
| API credentials | Environment variables `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` | Verified in code |

**Data note:** The available market data stops at December 3, 2026 because only completed trading sessions are requested.

## 3. Technical Indicators and Model Inputs

The following observations were reported from the application. Their exact implementation must still be matched against the source code where indicated.

| Indicator / Feature | Meaning | Observed Setting or Value | Verification Status |
|---|---|---|---|
| 20-session SMA | Simple Moving Average; measures the average closing price over a specified period. | 20 sessions | Chart display; model use pending |
| 50-session EMA | Exponential Moving Average; gives more weight to recent prices. | 50 sessions | Chart display; smoothing and startup handling pending |
| Distance from 20-session EMA | Measures how far the current price is from its 20-session EMA. | 20-session EMA | Model input; exact formula pending |
| Distance from 50-session EMA | Measures how far the current price is from its 50-session EMA. | 50-session EMA | Model input; exact formula pending |
| 5-session strength vs. SPY | Measures relative performance against the SPY market benchmark. | 5 sessions | Model input; calculation pending |
| RSI | Relative Strength Index; measures recent price momentum. | 47.8 on December 3 data | Calculation window and smoothing pending |
| Volume vs. 20-session average | Compares current trading volume with its recent average. | 0.75x on December 3 data | Model use versus display only pending |

### 3.1 Important verification notes

- The 20-session SMA and 50-session EMA appear in the chart legend.
- Their presence in the chart does not confirm that they are model inputs.
- The distances from the 20-session and 50-session EMAs are identified as model inputs.
- The 5-session strength versus SPY is also identified as a model input.
- RSI and relative volume require further code verification.
- The complete feature list is still pending. The application currently displays only the top three influences.

## 4. Market-Regime Rules

QuantSight AI displays two main market-regime conditions: Trend and Volatility.

| Market Regime | Meaning | Observed Rule | Pending Verification |
|---|---|---|---|
| Trend | Describes the broader market direction using SPY. | Uses SPY's distance from its 50-session moving average and the slope of that average. | SMA or EMA, slope window, cutoffs, and label names |
| Volatility | Measures the degree of market price fluctuations. | Current 20-session volatility is compared with the 80th percentile of the prior year. | Exact volatility calculation, whether AAPL or SPY is used, and whether prior year means 252 sessions |

### 4.1 Current observed conditions

- Trend: Bearish
- Volatility: High

**Important:** It is not yet confirmed whether these market-regime conditions directly change the model forecast or are displayed only as additional market information.

## 5. Model and Prediction Thresholds

| Item | Observed Information | Verification Status |
|---|---|---|
| Model | Optimized Logistic Regression | Model settings pending |
| Up prediction threshold | P(Up) must be above 55.0% | Observed in application; code confirmation pending |
| Low-confidence flag | Within 5 percentage points of the cutoff | Approximate 50%–60% range; arithmetic interpretation, not confirmed |
| Influence method | Replaces one input with its training median to measure model sensitivity | Observed; implementation pending |
| Forecast target | Binary Up versus not-up | Inferred from terminal column names; exact definition pending |

The influence method measures model sensitivity. It should not be interpreted as proof that a feature causes a particular prediction.

The forecast target also needs clarification: whether Up means close-to-close or open-to-close movement.

This must remain separate from the open-to-close trading return.

## 6. Research and Model Evaluation Notes

The following results were reported from the AAPL `optimization_run`:

| Evaluation Item | Result |
|---|---|
| Methods compared | 8 |
| Eligible sessions | 189 |
| Selected model | Logistic Regression |
| Logistic Regression accuracy | 57.7% |
| Always-Up baseline accuracy | 54.5% |
| Persistence baseline accuracy | 54.0% |

Additional observations:

- The matched Phase 3 Forest predicted Up on every session and therefore achieved the same accuracy as the Always-Up baseline.
- Logistic Regression's advantage over Always-Up was approximately 3 percentage points on 189 sessions.
- These results should not be presented as proof that the model is reliable or consistently profitable.

**Pending verification:**
- Whether the evaluation was out-of-sample.
- Results for the other five tickers.
- Training window and model scaling settings.

## 7. December 5 Prediction Evidence

The following application result was reported:

| Item | Result |
|---|---|
| Stock | AAPL |
| Prediction | Up |
| Probability of Up | 57.9% |
| Confidence | Low-confidence flag |
| Data cutoff | December 3, 2026 |
| Prediction context | Historical reconstruction |

The application labels this prediction as a historical reconstruction because the pre-open prediction window had already passed.

## 8. Outstanding Verification Tasks

The following items require additional checking against the project source code:

1. Confirm the complete final model feature list.
2. Confirm the exact formulas for both EMA-distance features.
3. Verify the calculation of 5-session strength versus SPY.
4. Confirm RSI period and smoothing.
5. Verify whether relative volume is a model input.
6. Confirm the market trend moving-average type and slope calculation.
7. Confirm the volatility formula and historical percentile window.
8. Establish whether market regimes affect the forecast.
9. Confirm the model's training window, scaling, and prediction target.
10. Verify whether the reported evaluation is out-of-sample.

## 9. References and Source Files

Project source files to consult:

- `src/quantsight/provider.py`
- `src/quantsight/features.py`
- `src/quantsight/optimization_features.py`
- `src/quantsight/dashboard.py`

Additional educational references for SMA, EMA, RSI, volatility, volume, and market regimes will be added after research and verification.

## 10. Review and Handoff

**Contributor:** Francess Villanueva  
**Reviewer:** Janelle Dela Cruz  
**GitHub Issue:** #6  
**Current Status:** In Progress

The completed reference table will be submitted for review through a GitHub pull request. Any unverified calculations or model settings will remain clearly marked as pending until confirmed against the source code.
