# QuantSight AI | Backtesting and profitability

FIN1209 Group 3 · December 7 calculation plan · Prepared for Jvnz Xzjien · Reviewer: Tiffany Chan

**Draft for discussion.** Based on main at 0006e87, STRATEGY.md, RESULTS.md and the individual guides. Confirm against Janelle’s latest report and reviewed strategy before implementation. All prices below are invented for arithmetic checks.

## 1. What we measure

- Directional accuracy asks whether the target close exceeded the prior trading session’s close in comparable split-adjusted units. Equal counts as Not Up. Divide correct calls by scored calls, including Not Up. Report unavailable if none qualify.
- Trading profit measures what could be earned after the signal. Up buys at the target open and sells at its close. Not Up stays in cash. Never enter at yesterday’s close.
- Buy-and-hold buys once at the first evaluation open and sells once at the final close. Use identical starting funds, securities, dates and applicable costs. Include overnight moves.
- Report each net return as ending wealth divided by starting wealth minus one. Report the difference in percentage points. A win requires both positive strategy return and strictly higher return than buy-and-hold.

## 2. Proposed rules for Tiffany and Janelle to review

1. Use one frozen primary model per ticker and target session. Consume its stored predicted_up flag. Keep model comparisons separate. Do not filter low-confidence calls unless prospectively agreed.
2. Use the exchange calendar. For issued forecasts require an actual issuance timestamp strictly before the target open. For historical replay separately verify the simulated information cutoff, training, selection and inputs precede entry. Label replay and keep separate from live evidence. Never backdate issuance.
3. Allocate $10,000 equally across AAPL, MSFT, NVDA, AMZN and TSLA. SPY supplies context only. Compound within each stock’s allocation, with no transfers, leverage, short sales or cash interest. Allow fractional shares. Buy-and-hold starts with the same weights and never rebalances.
4. For illustration propose a single combined cost of 0.10% per side including slippage, pending team approval. Apply once to each transaction. With cash C, rate f and open O, buy q = C / [O × (1 + f)]. Sale proceeds = q × close × (1 − f). Retain precision until display. Cash earns zero and incurs no cost.
5. Use consistent split units. For raw benchmark prices adjust shares on splits exactly once. Propose price returns excluding dividends for both portfolios and disclose the omission.
6. Missing or late calls stay cash and are logged as unscored. Missing outcome means unscored. Track scoring and trading eligibility separately. Flag missing required fills or valuations as incomplete and resolve before reporting affected returns. Never invent prices, erase losses, shift dates or silently drop a holding. Reject duplicate primary calls and overlapping positions within a stock.
7. Sum cash and holdings across stocks at each close. Daily return = ending portfolio value / prior ending value − 1. Start with initial capital on day one. Apply benchmark sale costs only on final liquidation. Check compounded daily returns against terminal wealth.

## 3. Hand calculation for a two-session test

Use one fictional stock and $1,001 so the entry fee is fully funded. Both calls are assumed available before their respective opens. No splits or dividends.

| Session | Prior close | Open | Close | Prediction | Actual | Correct | Action |
|---|---:|---:|---:|---|---|---|---|
| A | 98 | 100 | 99 | Up | Up | Yes | Buy and sell |
| B | 99 | 98 | 105 | Not Up | Up | No | Stay in cash |

**Session A.** Both portfolios buy 10 shares for $1,000 plus $1 entry cost. The forecast is correct because $99 exceeds $98. The strategy sells for $990 less $0.99, ending with $989.01. The benchmark still holds 10 shares worth $990.

**Session B.** Strategy cash stays at $989.01. The incorrect Not Up call still counts. The benchmark sells for $1,050 less $1.05 and ends with $1,048.95.

| Expected check | Strategy | Buy-and-hold |
|---|---:|---:|
| Total costs | $1.99 | $2.05 |
| Net profit | −$11.99 | +$47.95 |
| Session A return | −1.1978% | −1.0989% |
| Session B return | 0% | +5.9545% |
| Full net return | −1.1978% | +4.7902% |

Accuracy = 1 / 2 = 50%. Two calls, one strategy round trip. Spread = 100 × (989.01 − 1048.95) / 1001 = −5.9880 percentage points. Both win conditions fail. This is an expected test result only.

**Separate guide check.** One share bought at $100 and sold at $105 with fixed $0.10 fees each side earns $4.80. That is 4.8% of the $100 price. Funding the fee inside the account requires $100.10 and earns approximately 4.7952% on that capital. Keep fixed fees separate from the percentage example.

## 4. Implementation and evidence

- Inspect src/quantsight/backtest.py, models.py, sessions.py, features.py and tests. Replay RESULT_COLUMNS lacks the target open. Join validated bars by ticker and target_date, checking uniqueness. Never use actual_return as trading profit or target_available_at as signal issuance. The existing run_benchmark has a fixed historical model evaluation window. Implement the same-period financial comparison separately.
- Keep a ledger with ticker, origin and target dates, model, probability, call, source type, timing evidence, actual direction, correctness, eligibility, exclusion reason, prices, units, costs, action, cash and portfolio value. Save run reference, snapshot, configuration and commit.
- Test both example rows, flat close, profitable Up, no calls, all cash, zero and nonzero fees, equality at the opening timestamp, later signals, missing outcomes, split neutrality, concurrent stocks, duplicate entries and identical benchmark dates and funding. Changing future prices must not change earlier signals.
- December 8 dry run uses fixtures or older data. Run the existing suite and new tests per README. Record exact command, dates, inputs, expected versus observed values, counts, exclusions, failures and output location. No tests or dry run are claimed here.
- December 11 only if authorized and data are available, freeze rules before inspecting outcomes. Use the last 21 completed U.S. sessions at the agreed cutoff. Up to 105 primary stock-session calls are possible. Aim for 30 or more and explain any shortfall. Report both conditions regardless of outcome. Send Tiffany the PR and test evidence, and Rico the official scorecard and records.

**Review pending.** Confirm Janelle’s data report and strategy revision, primary model, replay eligibility, cutoff, funding, costs, corporate actions and missing-data policy. Record approval and version before coding or scoring under the group guide.
