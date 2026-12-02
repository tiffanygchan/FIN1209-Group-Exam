# QuantSight AI Optimization Implementation Plan

> **For agentic workers:** Use Superpowers systematic debugging, test-driven development, and verification-before-completion. Steps use checkboxes for tracking.

**Goal** · Measure whether a small, reproducible set of changes reduces upward prediction bias and improves chronological validation.

**Scope** · Read the existing Alpaca cache. Preserve the Phase 3 source and outputs. All optimization labels must precede October 31, 2025. Previously reported benchmark and demonstration outcomes are historical diagnostics. The dashboard is outside this phase.

## Experimental protocol

- [x] Record the historical error counts from the original artifacts. Compare the Phase 3 standard Forest recipe, both class directions, and raw versus calibrated probabilities on the optimization folds.
- [x] Add separate causal features for stock versus SPY returns, volume changes, extra rolling returns, volatility-adjusted momentum, and trend slope. Compare the full non-regime set against regime flags with and without interactions. Test that later prices, volumes, and chart gaps cannot alter past inputs.
- [x] Use three fixed 63-session outer validation blocks. In each outer fold, use earlier expanding inner folds for feature-group screening, then a bounded search over Logistic Regression regularization, Forest depth and leaf size, and class weighting. Compare one shallow histogram boosting candidate as a nonlinear alternative to the biased Forest. Compare raw versus sigmoid-calibrated probabilities and decision thresholds 0.45, 0.50, and 0.55. Select calibration using earlier inner out-of-fold probabilities, then calibrate the final fold fit from its complete inner out-of-fold predictions.
- [x] Score all methods on identical outer targets. Consider an equal-weight Logistic Regression/Forest ensemble only if both improve on the matched Phase 3 recipe and fix at least 10% of one another's validation errors. Require the ensemble to improve the best single candidate by at least one percentage point of mean balanced accuracy to retain it.
- [x] Rank by mean balanced accuracy. Require a gain over the matched Phase 3 recipe and an absolute Up-call-rate gap no larger than its gap to retain a replacement. Use probability error and simplicity to break ties. Report directional and balanced accuracy, F1, Brier, Up and Not Up recall, Up-call rate, and coverage against fixed scheduled target sessions. Keep all eligible predictions in the metrics.
- [x] Freeze the selected policy and model trained solely on pre-benchmark outcomes. Save model and snapshot fingerprints, fold and coverage evidence, and recorded validation predictions under an ignored optimization directory. Verify the Phase 3 files and Alpaca cache by fingerprint; run the full suite.

## AAPL validation results

The pre-benchmark cache prefix supplied 2,199 labeled rows for the final fit. The outer targets were January 31–May 1, May 2–August 1, and August 4–October 30, 2025. Earlier expanding fits used 2,009, 2,072, and 2,135 rows respectively. Every method scored 189 of 189 sessions, including 103 Up and 86 Not Up. No held-out Phase 3 or demonstration outcome entered this run. The original code and artifacts remain the reproducible Phase 3 baseline.

| Method | Directional accuracy | Mean fold balanced accuracy | Up F1 | Brier | Up recall | Not Up recall | Up calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Matched Phase 3 Forest | 54.50% | 50.00% | 0.7055 | 0.2500 | 100.00% | 0.00% | 100.00% |
| Matched Forest, raw at 0.50 | 54.50% | 51.20% | 0.6884 | 0.2485 | 92.23% | 9.30% | 91.53% |
| Matched Forest, tuned decision only | 51.85% | 50.65% | 0.6431 | 0.2481 | 79.61% | 18.60% | 80.42% |
| **Tuned Logistic Regression** | **57.67%** | **58.65%** | **0.5789** | **0.2451** | **53.40%** | **62.79%** | **46.03%** |
| Tuned Random Forest | 51.85% | 49.60% | 0.6566 | 0.2507 | 84.47% | 12.79% | 85.71% |
| Shallow histogram boosting | 53.97% | 51.11% | 0.6790 | 0.2530 | 89.32% | 11.63% | 88.89% |
| Always Up | 54.50% | 50.00% | 0.7055 | — | 100.00% | 0.00% | 100.00% |
| Direction persistence | 53.97% | 53.54% | 0.5756 | — | 57.28% | 50.00% | 53.97% |

The Phase 3 up-call bias was present before sigmoid calibration. On these folds, adding its sigmoid rule to the same Forest probabilities increased Up calls from 173 to 189. Tuning the decision alone reduced that number to 152, with lower directional accuracy. In the original demo, 11 of the 12 errors were false Up calls. That historical result was read only for diagnosis.

The Logistic Regression procedure was below the matched Forest in the first outer fold (48.63% versus 50.00%) and above it in the next two (58.77% and 68.56%). Pooled balanced accuracy was 58.09%, compared with the 58.65% mean of the three fold scores used for selection. The Forest failed the ensemble eligibility gate. The frozen Logistic Regression has `C=1`, balanced class weights, sigmoid calibration, and an Up cutoff of `P(Up) > 0.55`. Its features are the 13 Phase 3 technical inputs plus 5- and 20-session SPY-relative returns, one-day volume change, and a five-to-20-session volume ratio. In the final inner search, the weighted version tied the otherwise identical unweighted version on balanced accuracy and had a slightly lower Brier score (0.2366 versus 0.2372).

The run is in the Git-ignored `.quantsight/optimization-aapl-v1/` directory. It contains the frozen champion and matched baseline, their manifest, every outer prediction, fold and aggregate scores, and the inner candidate scores. To reproduce into a fresh directory from the project root, run:

```sh
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 PYTHONPATH="$PWD/src" .venv/bin/python -B \
  -m quantsight.optimization_run --ticker AAPL --output .quantsight/optimization-aapl-repeat
```

## Fresh independent evaluation

Before examining outcomes, fix the prospective start to the first exchange session after the freeze for which the forecast can be recorded before the opening bell. Use the next 60 scheduled sessions in order, counting any unavailable forecast in the coverage denominator. Score only completed sessions with known outcomes. Keep the champion and original Phase 3 Random Forest model, calibrators, and thresholds fixed. `score_frozen` computes the paired probabilities and directions from a caller-provided feature frame using only prediction inputs. The caller records each forecast before the open with its issuance time and data vintage. Verify the frozen model file against the manifest and load only the locally created artifact. Report matched coverage, all outcomes, confusion matrices, class rates, directional and balanced accuracy, F1, and Brier. Treat the 60 sessions as one predeclared evaluation and keep dashboard scheduling independent of its completion.

For multi-stock work, keep AAPL, MSFT, NVDA, AMZN, and TSLA as the fixed cohort, with SPY as proxy. Use identical validation targets across available histories, disclose missing coverage for each symbol, and use a common target intersection for pooled comparisons. The initial cached experiment covers AAPL only.
