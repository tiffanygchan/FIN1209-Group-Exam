# Provisional retrospective evaluation — NOT OFFICIAL RESULTS

## Evaluation scope

- Period: November 11–December 10, 2026 (21 XNYS sessions)
- Stocks: AAPL, MSFT, NVDA, AMZN, TSLA
- Data: frozen Alpaca SIP daily bars
- Starting capital: USD 10,000 per model
- Initial allocation: USD 2,000 per stock
- Transaction costs: 0.10% per side
- Additional slippage: 0%
- Prediction source: historical reconstruction only
- Run ID: dec10-provisional-retrospective-v1
- Evaluation source revision: 9acecd8b4cfd8bfeb7c6ed3bfe2c6f1cb059de8a

## Results

| Metric | Optimized Logistic Regression | Random Forest |
|---|---:|---:|
| Correct predictions | 50/105 | 45/105 |
| Directional accuracy | 47.62% | 42.86% |
| Coverage | 100.00% | 100.00% |
| Gross strategy return | -6.11% | -9.48% |
| Gross strategy P&L | USD -611.13 | USD -948.17 |
| Net strategy return | -7.45% | -12.17% |
| Net strategy P&L | USD -745.14 | USD -1,217.20 |
| Net ending value | USD 9,254.86 | USD 8,782.80 |
| Benchmark net return | -13.30% | -13.30% |
| Benchmark net P&L | USD -1,330.28 | USD -1,330.28 |
| Excess return | +5.85 pp | +1.13 pp |
| Completed trades | 38 | 77 |
| Positive net return | No | No |
| Outperformed benchmark | Yes | Yes |
| Both win conditions satisfied | No | No |

## Verification

- 181 automated tests passed.
- 210 historical prediction records reconciled.
- Zero actual outcome mismatches.
- Complete financial calculations for both models.
- All output SHA-256 checksums verified.
- Independent calculations agree with the runner results.

## Interpretation

Logistic Regression demonstrated higher directional accuracy and
smaller losses than Random Forest. Both models outperformed the
equal-weight five-stock buy-and-hold benchmark, but neither achieved
positive net profitability. Consequently, neither satisfies both
predefined win conditions.

## Limitations

Official evaluation remains unauthorized. These results are provisional
historical simulations, not independently regenerated predictions or
live forecast results.

- Uses existing historical reconstruction predictions, not live forecasts.
- Original point-in-time historical data vintages are unavailable.
- Historical AAPL NumPy and SciPy versions remain unverified.
- Original reconstruction used a documented AAPL legacy exception.
- Frozen model predictions were not independently regenerated for this evaluation.
- Original reconstruction configuration identity was not cryptographically bound.

For educational purposes only. Not financial advice.
