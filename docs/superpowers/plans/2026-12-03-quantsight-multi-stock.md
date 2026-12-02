# QuantSight AI Phase 4.1 implementation plan

> Use Superpowers test-driven development and verification-before-completion. Preserve the approved navy and teal theme and the original AAPL artifacts.

- [x] Test the batched incremental refresh. Keep the Terminal credential prompts hidden and reuse complete cached ranges. The first five-stock refresh groups the missing ticker data into shared date-range requests.
- [x] Verify the original AAPL frozen model fingerprint. Use its settings for ticker-specific weights and calibration on pre-benchmark outcomes for the other four stocks. Score the fixed settings on matched historical target dates, with class metrics and coverage. Label the comparison exploratory.
- [x] Extend the existing Streamlit views with company names, genuine OHLC candles and share volume, forecast context, paired accuracy bars, and backtest outcome bars and metric definitions. Keep the original AAPL backtest and saved evaluations accessible.
- [x] Verify the local batch behavior, full automated suite, and all six browser views. Browser checks covered all five selector choices, candles with volume, comparison bars, the demo CSV, and a 390px viewport.
- [x] Verify genuine Alpaca history and exploratory scores for MSFT, NVDA, AMZN, and TSLA after the local authenticated refresh. All five stocks and SPY have 2,744 bars through December 1 with no missing sessions. Verified ticker switching, each stock’s predictions and demo labels, and all six cached stock splits.

**Local refresh** · `cd "$HOME/Desktop/FIN1209-Group-Exam" && ./setup_alpaca.sh`

## Verification

The installed suite passed 64 tests. The cache held 2,744 genuine AAPL and SPY bars per symbol through December 1, 2026 at verification time. The original AAPL benchmark, demonstration, optimization outputs, and frozen model all matched their previously recorded file fingerprints. The per-stock training and matching behavior was additionally verified on controlled, separate ticker fixtures.

On available AAPL data, the fixed optimized model scored 136 of 250 on the exploratory benchmark window, or 54.40% directional and 53.76% balanced accuracy. The fixed Phase 3 Forest scored 140 of 250, or 56.00% and 54.09%. On the 21 completed demo targets, the fixed optimized model scored 11 correct, or 52.38% directional and 51.39% balanced accuracy. The fixed Forest scored 9 correct, or 42.86% and 48.61%. December 2 had no cached outcome. These comparisons use historical windows and AAPL alone. The original saved Phase 3 replay remains available separately.

The final cached five-stock comparison used 250 shared benchmark dates and 21 shared completed demo dates per stock. Pooled benchmark results were 640 of 1,250 for Logistic Regression (51.20% directional, 51.20% balanced) and 637 of 1,250 for Random Forest (50.96%, 50.91%). Pooled demo results were 43 of 105 for Logistic Regression (40.95%, 40.43%) and 50 of 105 for Random Forest (47.62%, 49.11%). The complete suite passed 64 tests. The Chrome smoke and separate dashboard checks passed with all five stocks cached. The verification used zero Alpaca requests, and the saved AAPL artifacts retained their fingerprints. These are exploratory results on historical dates.
