# Backtesting

A backtest is how you measure accuracy or win rate before you trust your program. These rules keep the test honest.

## The rules

1. No look-ahead leakage. At the moment of each simulated prediction, use only data that would have actually been available before that date. Do not let information from after the prediction date (including today's restated fundamentals) leak into the inputs.
2. Trading days only. Skip weekends and US market holidays. Do not count or interpolate non-trading days.
3. A train/test split or a walk-forward split. Do not build your rule's parameters on the same data you test it on. A walk-forward split (test on a window, then slide forward and repeat) is the stronger choice and is what `toolbox/backtest.py` uses.
4. A naive baseline. Always compare your result against simply buying and holding over the same period. A strategy that cannot beat buy-and-hold is still worth reporting, honestly.
5. Report metrics plainly: win rate and/or accuracy, sample size (number of calls made), the exact date range tested, and the baseline result for comparison.

## "Past month" and sample size

- "Past month" means the last 21 US trading days before your team's final run. Print the exact start and end dates in your results.
- One stock for one month is around 21 calls, too few to mean much alone. Aim for at least 30 calls across your test (more stocks, more calls per stock, or a longer window). If you end up with fewer than 30, say so in your results and explain why.

## Where this is scored

Backtest rigor is worth 20 of the 100 repository rubric points (see `rubric-repo.md`). The grading rewards careful, honest measurement, not a flashy number. One month of profit is mostly luck. A careful test with a modest result scores better than a flashy result with a leaky test.

## Reporting

Fill in `RESULTS.md` (copied to the root of your team's repository during setup) with your scorecard. `toolbox/backtest.py`, if you use it, prints this scorecard directly from a run.

## Using the toolbox backtest script

`toolbox/backtest.py` is optional. It:
- Takes a prediction function you write (or the placeholder in `toolbox/strategy_example.py`).
- Runs a walk-forward split over your chosen date range.
- Computes the buy-and-hold baseline over the same range.
- Prints the shared scorecard fields: win rate/accuracy, sample size, date range, and baseline comparison.

You can write your own backtest instead. If you do, report the same scorecard fields so your results are comparable to other teams'.
