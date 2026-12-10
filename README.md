# QuantSight AI

**See beyond the numbers.**

**Educational project, not financial advice.**

QuantSight AI is the FIN1209 Technical Analysis project for forecasting whether the next U.S. trading session will close higher. The Streamlit dashboard shows estimated probabilities, technical indicators, historical predictions, and market regimes for Apple (AAPL), Microsoft (MSFT), NVIDIA (NVDA), Amazon (AMZN), and Tesla (TSLA). It uses SPY as the shared market benchmark.

## Install and prepare the data

See the [complete user guide](docs/user-guide.md) for detailed instructions and screenshots.

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) if it is missing, then run these commands from the project root. `uv` can obtain Python 3.12 if needed. The test suite runs with controlled local fixtures and needs no API keys.

```sh
uv sync --locked --python 3.12
.venv/bin/python -m pytest -q
```

For the verified demo, keep the approved `.quantsight/` snapshot in place. It contains the Alpaca SQLite cache, original AAPL evaluation records, and frozen optimization artifacts. Skip the refresh if the cache already covers the session you need. To populate or refresh the cache on a Mac, create your own free Alpaca Paper Trading account, generate a paper API Key ID and Secret Key in the Alpaca dashboard, and run this command in a normal macOS Terminal from the project root.

```sh
./setup_alpaca.sh
```

The script asks for both credentials with hidden input, requests historical bars from Alpaca's official market data API, and updates the Git-ignored `.quantsight/alpaca-sip.sqlite`. The credentials are used only during that execution. The script places no trades. A refresh may add completed sessions and change the live dashboard snapshot, so keep the approved snapshot for reproducing the reported demo. Access and publication delays depend on Alpaca's feed permissions.

If `.quantsight/optimization-aapl-v1` is absent, generate the reference artifacts locally after obtaining all available data for the original training period. Keep an existing approved artifact in place. Use only model artifacts you produced locally or verified with the project team.

```sh
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 .venv/bin/python -B \
  -m quantsight.optimization_run --ticker AAPL --output .quantsight/optimization-aapl-v1
```

The optional `.quantsight/phase3-aapl` directory supplies the original saved AAPL evaluation records in the dashboard. The recorded results are also documented in [Phase 3 verification](docs/phase-3-verification.md).

On an iCloud-managed Desktop, keep `.quantsight/` downloaded locally before starting Docker. Docker can see the name of a cloud-only file and still fail to read its contents.

## Run and stop the dashboard

**Normal Terminal.** From the project root, run the command below and open `http://127.0.0.1:8501`. Press **Control-C** in that Terminal to stop Streamlit.

```sh
.venv/bin/python -m streamlit run app.py
```

**Docker Desktop.** Start Docker Desktop and confirm the engine is ready with `docker info`. From the project root, run the commands below and open `http://127.0.0.1:8502`. Docker Compose builds from `uv.lock`, runs Streamlit as a non-root user, and mounts `.quantsight/` read-only. The first build downloads base images and packages. Once the image and cache are available locally, the dashboard does not need Alpaca credentials or make Alpaca requests. Port 8502 can run alongside the normal Terminal app on port 8501.

```sh
docker compose up --build --wait
docker compose ps
curl --fail http://127.0.0.1:8502/_stcore/health
```

The health endpoint returns `ok` after Streamlit starts. Run this command from the project root to remove the local container and its network while keeping the image and local cache.

```sh
docker compose down
```

If Docker cannot reach PyPI, a complete wheel directory for the target Python and Linux architecture can be used as a separate build input. The image checks package hashes against `uv.lock`. On the verified Apple Silicon workstation the local wheels are in `.local/docker-wheels/`.

```sh
docker buildx build --network=none --load --build-context locked_wheels=.local/docker-wheels \
  --tag quantsight-ai:local .
docker compose up --no-build --wait
```

## Methodology and results

The target is **Up** when the next completed exchange session's split-adjusted close is higher and **Not Up** otherwise. The models use trailing indicators such as RSI, MACD, moving averages, returns, volume, and volatility. Some models use SPY-relative returns or market regime inputs. Bullish, bearish, and sideways describe trend. High volatility is tracked separately. Chronological validation tunes models on earlier dates, and the walk-forward replay trains only on outcomes available at each forecast origin. The five-stock historical comparison applies frozen settings on matched dates with ticker-specific fits. Directional accuracy counts correct calls. Balanced accuracy averages recall for Up and Not Up.

The verified Alpaca SIP snapshot covered January 4, 2016 through December 1, 2026. It contained 2,744 trading sessions per stock and SPY with no missing sessions. The November 2 through December 2, 2026 demo preset scores the 21 completed sessions available per stock. December 2 was unscored in this snapshot.

| Evaluation | Model | Correct / scored | Directional accuracy | Balanced accuracy |
| --- | --- | ---: | ---: | ---: |
| AAPL matched validation, Jan 31–Oct 30, 2025 | Phase 3 Random Forest recipe | 103 / 189 | 54.50% | 50.00% |
| AAPL matched validation, Jan 31–Oct 30, 2025 | Optimized Logistic Regression | 109 / 189 | 57.67% | 58.65% |
| AAPL historical benchmark, Nov 3, 2025–Oct 30, 2026 | Original Random Forest | 140 / 250 | 56.00% | 54.09% |
| AAPL original walk-forward demo, Nov 2–Dec 2, 2026 | Original Random Forest | 9 / 21 | 42.86% | 48.61% |
| Five-stock exploratory benchmark, same historical dates | Optimized Logistic Regression | 640 / 1,250 | 51.20% | 51.20% |
| Five-stock exploratory benchmark, same historical dates | Fixed Random Forest | 637 / 1,250 | 50.96% | 50.91% |
| Five-stock exploratory demo, same demo dates | Optimized Logistic Regression | 43 / 105 | 40.95% | 40.43% |
| Five-stock exploratory demo, same demo dates | Fixed Random Forest | 50 / 105 | 47.62% | 49.11% |

Validation balanced accuracy is the mean across three chronological folds. The optimized model improved matched AAPL validation, while the pooled exploratory demo scored below 50% directional accuracy. Fresh independent performance is still unmeasured. Stocks share market conditions, and the short demo and rare regimes have limited samples. Probabilities represent estimated direction without forecasting a price level or investment return. QuantSight AI is for academic use.

Further details are in the [optimization record](docs/superpowers/plans/2026-12-03-quantsight-optimization.md) and [multi-stock verification](docs/superpowers/plans/2026-12-03-quantsight-multi-stock.md).

## Working as a group

After the approved changes are shared in the team repository, check out the agreed feature branch, run the locked installation and tests, and use your own local market data setup. For comparable demo results, record the cache dates and model configuration and use the approved snapshot. Keep API keys, local environments, cache files, and generated artifacts out of Git. Review `git status --short` before staging. Submit changes for group review by pull request before merging.
