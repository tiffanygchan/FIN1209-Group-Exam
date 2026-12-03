# Strategy documentation

Your predictions must follow explicit, documented rules. You are not limited to strategies from the course material. You may use any strategy, technical, fundamental, statistical, or a mix, as long as every rule is written down with its source.

Fill in `STRATEGY.md` (copied to the root of your team's repository during setup) with one entry per rule, using this shape:

## Per-rule template

```
### Rule: <short name>

Rationale: why you believe this rule says anything about future price movement.

Source: where this rule comes from. A textbook chapter, a paper, a known indicator name,
or "our own idea, reasoning below" if you made it up. If you made it up, explain the
reasoning, do not just assert it.

Parameters: the exact numbers your rule uses (window lengths, thresholds, etc.) and why
you picked them.

Example trigger: what input makes this rule fire, and what call it produces.
```

## What counts as "grounded"

- The rule is written down before you run your final test, not reverse-engineered from the result.
- The source is honest. "Our own idea" is fine. Pretending a made-up rule is a known indicator is not.
- The parameters are specific numbers, not "a short window" or "a big move".

## A caution on fundamentals data

If your strategy uses fundamentals (earnings, revenue, ratios), be careful: fundamentals data fetched today often reflects the latest known figures, not what was known on a past date. Using today's fundamentals to predict a past date is a look-ahead trap, even if the price data is handled correctly. If you use fundamentals in your backtest, document how you avoided this.

## A simple example, provided only as a placeholder

The toolbox includes one working example rule (a 20-day versus 50-day moving average crossover) so your test can run on day one. It is marked "replace this" in `toolbox/strategy_example.py`. Submitting it unchanged earns no strategy points, and the submission check detects it.
