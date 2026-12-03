# Data sources

These are recommendations, never a requirement. Use any free source that needs no paid key, and document it if it is not one of these three.

## yfinance (recommended default)

- What it is: a Python package that pulls historical and recent price data for US tickers.
- Key needed: no.
- Cost: free.
- Adjusted prices: yes, pass `auto_adjust=True` to get prices adjusted for splits and dividends.
- Tested live on 3 December 2026, no key, no signup: worked. A one-month daily pull for a US ticker returned about 22 rows of real OHLCV data with no errors.
- Pros: no signup, split and dividend adjusted prices built in, good US equity coverage, simple pandas output, actively maintained.
- Cons: it is an unofficial wrapper around a public endpoint, not a documented API, so it can break if the underlying site changes; no official rate-limit guarantee, heavy use can get throttled; check its license before any commercial use (this project is educational only, so that is not a concern here). A pull made while the US market is still open includes that day's unfinished bar as the last row (seen live: a same-day row with roughly a quarter of normal volume). Run your final test after the US market closes, or drop the last row if you pull during market hours.
- This is the default in `toolbox/data_loader.py`.

## Stooq

- What it is: a free CSV endpoint for historical daily price data, no signup normally required.
- Key needed: no, by design.
- Cost: free.
- Adjusted prices: unclear and inconsistent, check any data you pull from it before trusting it as adjusted.
- Tested live on 3 December 2026, no key: did not return data. The plain CSV request was rejected, and even with a browser-style request header, the response was a JavaScript bot-verification challenge page instead of CSV data. Stooq may still work from a real browser or with a headless browser that can run JavaScript, but a simple scripted pull did not work on 3 December 2026.
- Pros when it works: no key, simple CSV format, decent coverage.
- Cons: blocked on 3 December 2026 by a bot-verification challenge for a plain scripted request, no official rate-limit documentation, adjusted-price handling is unclear.
- Listed as a backup option. Test it yourself before relying on it, it may be working again by the time you read this, or it may not.

## Alpha Vantage (free tier)

- What it is: an official API with price data, fundamentals, and indicators, with a documented free tier.
- Key needed: yes, a free signup gets you a personal API key. This pack does not sign up for a key on your behalf, and you should only sign up yourself if you want to use this source.
- Cost: free tier available, no payment required for the free key.
- Adjusted prices: checked against Alpha Vantage's own documentation page on 3 December 2026. The daily adjusted series (`TIME_SERIES_DAILY_ADJUSTED`) is marked "Premium" there. Do not assume "Adjusted prices: yes" for a free Alpha Vantage key.
- Rate limit: 25 requests per day, per their own support page, checked 3 December 2026. No per-minute figure is published for the free key (the per-minute figures shown there are for paid plans, 75 a minute and up). (An unlimited-request allowance exists for verified open-source or educational projects through a separate application, not the plain free signup.)
- Tested live on 3 December 2026 with the public shared "demo" key: it only works for the single preset demo symbol (IBM). Any other ticker is refused with a message asking you to claim your own free key.
- Pros: official, documented free tier, fundamentals and indicators beyond price if your strategy needs them.
- Cons: requires your own free signup and key, the free tier's 25-requests-a-day limit is tight, and the adjusted daily series is premium only, not on a free key, so cache aggressively and do not rely on this source for adjusted prices on a free key.
- If your team wants fundamentals or indicators beyond plain price history, and does not need adjusted prices from this source specifically, this is the most reliable documented option, but it needs each team to get its own free key.

For comparison: neither yfinance nor Stooq publish an official rate limit. Their limits, if any, are undocumented and enforced informally (for example by blocking unusual traffic patterns), unlike Alpha Vantage's stated 25 requests per day.

## The look-ahead trap with fundamentals

Fundamentals data (earnings, revenue, ratios) fetched today usually reflects the latest known or restated figures, not what was publicly known on a past date. If your strategy uses fundamentals in a backtest, using today's figures to predict a past date is look-ahead leakage even if your price data is handled correctly. Document how your strategy avoids this if it uses fundamentals at all.

## Summary

| Source | Key needed | Worked free on 3 Dec 2026, live | Adjusted prices |
|---|---|---|---|
| yfinance | No | Yes | Yes |
| Stooq | No | No (blocked by a bot check on 3 Dec 2026) | Unclear |
| Alpha Vantage | Yes (free signup) | Only for the demo symbol, no | Premium only, not on the free key (checked 3 Dec 2026) |

Pick any source, free and without a paid key. yfinance is the default in the optional toolbox because it worked on 3 December 2026 with no setup. If you pick something else, write down which source you used and why in your strategy card.
