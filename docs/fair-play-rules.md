# Fair-play rules

These rules apply to every team, no matter what you build.

## Market and data

- US stocks only.
- Free data only, no paid API keys required. See `data.md` for recommended sources.
- If you use a data source not listed in `data.md`, document it: name, why you chose it, and any limits you ran into.

## It forecasts, it does not just describe

Your program must make a prediction about the future. A dashboard that only shows past prices or past news is not enough on its own.

## The honest test

Before you submit, test your program on the past month of data:

- Use only data that would have been available before each prediction date. Pulling a figure from today and testing it against last month is look-ahead leakage, and it invalidates your result.
- US trading days only. Weekends and market holidays are not trading days.
- Use a train/test split or a walk-forward split, not the same data for building and testing your rules.
- Compare against a naive baseline: simply buying and holding over the same period.
- Report your metrics: win rate and/or accuracy, your sample size (number of calls made), and the date range tested.
- "Past month" means the last 21 US trading days before your team's final run. Print the exact dates in your results.
- Sample size matters. One stock for one month is around 21 calls, which is too few to mean much on its own. Aim for at least 30 calls across your test. If your team ends up with fewer, say so and explain why.

See `backtesting.md` for the mechanics. Report your results in `RESULTS.md` at the root of your repository, using the same scorecard fields every team uses.

## Write your rules down first

Before you run your final test, write down:
- Your prediction rule, its rationale, and its source (see `strategy.md`).
- What counts as a "win" for your program.

Deciding what a "win" means after you already see the result is not an honest test.

## Roles and pull requests

- Every member has a role. See `roles.md`.
- All work goes through a pull request with at least one review before merge. No direct pushes to `main`. See `workflow.md`.

## Disclaimer

Keep "educational project, not financial advice" visible in your team's README and in your app, if you build one.

## Dates

Repo and video due 12 December 2026. See `checkpoints.md`.
