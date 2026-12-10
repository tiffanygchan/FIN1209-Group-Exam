# QuantSight AI User Guide

## 1. Introduction

QuantSight AI is a Streamlit-based dashboard developed for the FIN1209 Technical Analysis project. It estimates whether the next U.S. trading session will close higher than the current session on a split-adjusted basis (Up), or will close flat or lower (Not Up).

The dashboard covers five stocks:

- Apple (AAPL)
- Microsoft (MSFT)
- NVIDIA (NVDA)
- Amazon (AMZN)
- Tesla (TSLA)

SPY is used as the shared market benchmark. The application is intended for academic use, not live trading or investment advice.

## 2. Installation and Setup

### Requirements

- Git and a local checkout of the approved FIN1209-Group-Exam repository.
- The uv package manager and Python 3.12 (uv can obtain Python 3.12 if needed).
- An authorized, locally available project data snapshot for the verified demonstration.
- Docker Desktop with a running engine and Docker Compose v2, if using the optional container method.

See the [project README](../README.md) for the repository's setup and reproducibility instructions.

### Install dependencies and run the tests

Open a terminal in the project root (the directory containing `app.py`, `compose.yaml` and `uv.lock`). Install the locked dependencies:

```sh
uv sync --locked --python 3.12
```

**macOS / Linux:**

```sh
PYTHONPATH="$PWD/src" .venv/bin/python -m pytest -q
```

**Windows (PowerShell):**

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m pytest -q
```

The tests use controlled local fixtures and do not require API credentials. A passing test suite checks software behavior; it does not establish forecasting accuracy or profitability. The PowerShell commands are platform equivalents and have not been execution-tested in the supplied evidence.

### Prepare the approved data

Keep the authorized `.quantsight/` snapshot in the project root. The application reads the following local files or directories by default:

| Path | Purpose |
| --- | --- |
| `.quantsight/alpaca-sip.sqlite` | Local market data for the five stocks and SPY |
| `.quantsight/optimization-aapl-v1/` | Approved reference model manifest, frozen artifact and optimization records |
| `.quantsight/phase3-aapl/` | Optional original saved AAPL historical evaluation records |

The approved snapshot is not distributed with the repository. Obtain access through the project team; do not copy, share, regenerate, or refresh it without authorization. Preserve the original December 1, 2026 snapshot unchanged for reproducibility. Do not use an untrusted serialized model artifact.

If the project is on an iCloud-managed Desktop, ensure the approved files are downloaded locally before using Docker. See Section 7 for data restrictions.

## 3. Running the Dashboard

### Option A: Run using Streamlit

1. Open a terminal in the project root with the locked dependencies installed.
2. Run the appropriate command for your operating system.

**macOS / Linux:**

```sh
PYTHONPATH="$PWD/src" .venv/bin/python -m streamlit run app.py
```

**Windows (PowerShell):**

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -m streamlit run app.py
```

3. Open the local URL displayed in the terminal, normally <http://127.0.0.1:8501>. Follow the actual displayed port if it differs.
4. The QuantSight AI dashboard should appear. To stop Streamlit, press **Ctrl+C** in the terminal running it.

![Streamlit application launch and automated test summary](../08-terminal-launch.png)

*Figure 1. macOS terminal evidence captured on December 9, 2026: 126 tests passed and Streamlit started at port 8501. This is recorded evidence from that build, not a new test run of the current revision.*

### Option B: Run using Docker

1. Start Docker Desktop.
2. From the project root, confirm that the approved `.quantsight/` directory exists and is available locally.
3. Check the engine and build/start the container:

```sh
docker info
docker compose up --build --wait
docker compose ps
curl --fail http://127.0.0.1:8502/_stcore/health
```

On Windows PowerShell, use `curl.exe --fail http://127.0.0.1:8502/_stcore/health` for the health check.

4. Open <http://127.0.0.1:8502>. The health endpoint should return `ok` when Streamlit is running. The supplied Compose configuration maps host port 8502 to container port 8501 and mounts the local snapshot read-only at `/data`.
5. When finished, stop the container from the project root:

```sh
docker compose down
```

This leaves the local image and approved snapshot intact. Docker does not need Alpaca credentials for the cached demonstration. Docker smoke testing passed on December 10, 2026, using main commit \`40413ff\` and a temporary read-only mount of the local demonstration cache. The container was healthy, the health endpoint returned \`ok\`, and the AAPL Overview loaded successfully at port 8502.

![Docker container health verification](../09-docker-health.png)

*Docker evidence A. Healthy container and successful HTTP health check.*

![QuantSight AI dashboard running in Docker](../10-docker-overview.png)

*Docker evidence B. AAPL Overview using the December 7 cache. This is application testing evidence, not official evaluation results.*

## 4. Dashboard Walkthrough

The following screenshots are actual interface captures supplied for the user guide. They show AAPL and the local cache through December 7, 2026. They illustrate navigation and controls only, not the official evaluation. In particular, the later cache allows the November 2–December 2 replay to display 22 scored sessions, whereas the original December 1 snapshot documented in the README has 21 scored sessions per stock and no December 2 outcome. Do not combine these results or use the displayed replay figures as official profitability results.

### 4.1 Select a stock and navigate

In the left sidebar, use **Stock ticker** to select AAPL, MSFT, NVDA, AMZN, or TSLA. Under **View**, choose one of the six available pages. The page refreshes for the selected stock; the availability of results depends on the local data and model artifacts.

![Stock ticker dropdown with the five supported stocks](../07-stock-ticker-selection.png)

*Figure 2. Stock selection and sidebar navigation.*

### 4.2 Overview

Choose **Overview** to inspect:

- **Latest close** and the change from the prior session.
- **Data through**, showing the latest cached stock session.
- **Market trend** and **Volatility condition**, based on SPY.
- The selected stock's historical closing-price chart and moving averages.
- **Reading the market**, which explains the trend, volatility, recent RSI and relative trading volume when available.

The status line identifies the data provider/feed, cache freshness and New York session date. A stale-cache notice means that more recently published data may exist; it is not an instruction to refresh the approved evaluation snapshot.

![Overview with closing price, data date and market conditions](../01-overview.png)

*Figure 3. Overview and market context.*

### 4.3 Predictive Analytics

Choose **Predictive Analytics**. Read the target session and inputs-through date before interpreting:

- **Estimated direction**: Up or Not Up.
- **Estimated P(Up)**: the model's estimated probability of a higher next-session close.
- **Prediction model**: the model used for the estimate.
- The displayed decision cutoff: an Up call requires P(Up) above that cutoff.
- A **Low confidence** warning, when the probability is within five percentage points of the cutoff.

If the target's pre-open window has passed, the dashboard labels the estimate a historical reconstruction; it is not evidence of a forecast actually recorded before the market opened.

![Predictive Analytics showing forecast target, direction, probability and model](../02a-predictive-analytics.png)

*Figure 4. Example reconstructed estimate and low-confidence notice.*

Scroll to **Influential inputs** to inspect model sensitivity where available. Under **Price and technical indicators**, use:

| Control | Available options |
| --- | --- |
| Chart | Price and averages; Candlestick; RSI; MACD; Volume and volatility |
| History | 1 month; 3 months; 6 months; 1 year |

The indicator charts describe historical market information:

- **SMA / EMA:** simple and exponential moving averages show smoothed price trends; EMA gives more emphasis to recent values.
- **RSI:** a 0–100 measure of the strength of recent price movements.
- **MACD:** differences between shorter and longer exponential moving averages, scaled to closing price in the dashboard.
- **Returns, trading volume and volatility:** changes in price, trading activity and variability; the chart shows relative volume and annualized volatility.

![Influential inputs and the chart and history dropdowns](../02b-predictive-analytics-indicators.png)

*Figure 5. Model sensitivity and historical technical indicators. Sensitivity is not proof of causation.*

### 4.4 Historical Backtesting

1. Choose **Historical Backtesting**.
2. Enter **Start date** and **End date**, with the start on or before the end.
3. Select **Replay model** from the available models and baselines.
4. Click **Run backtest**. Alternatively, use **Nov 2–Dec 2, 2026 demo** to apply the demonstration date preset.

Fixed-settings models support replay targets from November 3, 2025 onward; select a walk-forward model for earlier targets. The walk-forward method refits at monthly checkpoints using outcomes known before each fit. Fixed-settings replay is exploratory and is not a prospective live forecast record.

![Historical Backtesting date selection, model and run controls](../03a-historical-backtesting.png)

*Figure 6. Historical Backtesting controls and an illustrative later-cache replay.*

Read the number of scored sessions and the following metrics:

| Metric | Meaning |
| --- | --- |
| Directional accuracy | Fraction of scored predictions that matched actual direction |
| Balanced accuracy | Average recall for actual Up and actual Not Up sessions |
| Precision | Fraction of Up predictions that actually rose |
| Recall | Fraction of actual Up sessions correctly forecast Up |
| F1-score | Harmonic mean of Up precision and recall |

Scroll down to **Prediction outcomes**, **Confusion matrix**, **What the metrics mean**, and **Actual versus predicted**. The table includes target session, prediction, actual direction, result and P(Up). Pending outcomes are not counted as correct or incorrect. Use **Download backtest CSV** when available to save the replay records for authorized analysis.

![Historical backtest outcome counts, confusion matrix and actual versus predicted table](../03b-historical-backtesting-results.png)

*Figure 7. Illustrative replay output from the later cache, not official profitability evidence.*

### 4.5 Model Comparison

Choose **Model Comparison**. The **Evaluation record** dropdown offers:

- Historical benchmark
- Demonstration replay
- Optimization validation
- Exploratory multi-stock
- Fresh independent evaluation

Read the evaluation dates, number of sessions, coverage where shown, and the model metrics. **Optimization validation** is the saved AAPL validation record, not independent testing. For **Exploratory multi-stock**, use **Shared target window** to select Historical benchmark dates or Demonstration dates and inspect matched target dates and stock coverage. Fresh independent evaluation remains pending in the reviewed application; the described prospective protocol is separate from historical reconstruction.

![Model Comparison evaluation record selection and score chart](../04a-model-comparison.png)

*Figure 8. Model Comparison selection and historical benchmark chart.*

![Model Comparison chart and metrics table](../04b-model-comparison-results.png)

*Figure 9. Example historical model comparison.*

### 4.6 Market Regime Analysis

Choose **Market Regime Analysis**. Read **Latest SPY trend** and **Latest SPY volatility**, then select **Regime breakdown** (Historical benchmark or Demonstration replay) and **Breakdown model** when available.

The trend categories are bullish, bearish and sideways. Volatility is a separate classification: a bullish, bearish or sideways session may also be classified as high volatility. Counts in the volatility rows therefore overlap the trend groups and must not be added together as separate sessions.

![Market Regime Analysis trend, volatility and selection controls](../05a-market-regime-analysis.png)

*Figure 10. Market regime controls and current SPY conditions.*

Scroll down to **Did regime features help?** to inspect paired model comparisons on identical dates when available. A difference in balanced accuracy is measured in percentage points; results may vary by model and period.

![Regime scores and paired comparisons](../05b-market-regime-results.png)

*Figure 11. Example regime breakdown and paired comparison.*

### 4.7 Methodology and Limitations

Choose **Methodology and Limitations** to review the forecast target, model learning process, chronological validation, walk-forward evaluation and limitations. This page includes the application’s academic-use notice.

![Methodology and Limitations view including academic disclaimer](../06-methodology-and-limitations.png)

*Figure 12. Methodology, limitations and academic-use notice.*

## 5. Main Features and Application Testing Limitations

QuantSight AI supports stock direction estimation, historical technical analysis, SPY-based market regime and volatility monitoring, historical replays, and model comparisons across the supported stock universe.

The dashboard is not an order-execution platform and does not forecast future price levels or guarantee investment returns. Directional accuracy alone is not profitability: a separate, verified evaluation must account for the agreed universe, dates, sample coverage, capital allocation, transaction costs and net profit/loss. Historical reconstruction must not be represented as a genuine pre-open live forecast.

Testing and evaluation limitations:

- The supplied screenshots illustrate AAPL navigation and a later cache; they do not demonstrate full interaction coverage for every ticker and option.
- Model inputs and results depend on available published data, authorized artifacts, model settings and the selected dates.
- Fresh independent performance is not established by chronological validation or the historical replay.
- Short evaluation periods and rare market regimes can have small samples. Stocks share market conditions, so pooled outcomes are not necessarily independent.
- Missing outcomes, missing SPY inputs and unavailable model artifacts can reduce coverage or prevent particular calculations.
- The recorded macOS test result does not certify every platform, all error paths, all Docker navigation paths, or the official profitability figures.

See the README and the team's reviewed application testing report for separate verification evidence.

## 6. Troubleshooting

The following actions are based on the supplied application code, configuration and documented behavior. They are safe diagnostic steps; not every error path was reproduced in this documentation review.

| Symptom | Diagnostic and recommended action |
| --- | --- |
| Dashboard does not open | Confirm the Streamlit process is still running, and open the exact local URL printed in the terminal. For Docker, use port 8502 and check its health endpoint. |
| Module import fails or dependencies are missing | Confirm you are in the project root; run the locked uv installation again and use the correct virtual environment/PYTHONPATH command from Sections 2–3. |
| Port is already in use | Check the actual Streamlit URL. If necessary, stop only your own existing Streamlit process or append `--server.port 8503` to the local launch command and open the displayed URL. Keep Docker's configured port separate. |
| Docker engine or container is unavailable | Start Docker Desktop; check `docker info`, `docker compose ps` and `docker compose logs --tail=100 dashboard`. Confirm the approved local snapshot exists and that the mapped port is free. |
| Cache cannot be found or read | Confirm `.quantsight/alpaca-sip.sqlite` exists, is locally downloaded and readable. Check the approved path and permissions. Report the issue to the data lead instead of refreshing or editing the frozen cache. |
| Stock or SPY history is unavailable, stale or still warming up | Read the date/feed notice; confirm both histories are available in the approved snapshot. Do not regenerate the snapshot without authorization. |
| Saved optimized model unavailable or unreadable | Verify the approved reference directory, artifact and manifest are present and match. Do not replace them with untrusted artifacts or retrain on evaluation outcomes. |
| Backtest start date is after end date | Correct the date range, then click Run backtest again. |
| Fixed model is unavailable for an earlier date range | Use a supported range beginning November 3, 2025 or choose an appropriate walk-forward model. |
| No completed outcomes or pending rows | Choose an authorized range supported by the cache. Do not assign fabricated outcomes or include pending rows in scored metrics. |
| Optimization validation unavailable for another stock | The reviewed app has a saved AAPL validation run; choose Exploratory multi-stock for matched fixed-settings comparisons. |
| Results differ from documented values | Compare ticker, cache date, model, evaluation record, target dates and scoring coverage with the approved run. Save relevant non-sensitive evidence and contact the data/results lead. |

Do not post credentials, restricted data, private logs or local environment files when reporting issues.

## 7. Data and Security Reminders

- Keep API keys and secret credentials private. Do not upload credentials to GitHub.
- Keep local environments, cache files and generated artifacts out of Git.
- Use only authorized datasets and trusted model artifacts.
- The approved `.quantsight/` snapshot is not included in this repository and is subject to access restrictions. Coordinate with the project team for access. Do not copy, share, or regenerate it without proper authorization.
- The sidebar **Refresh local data** expander contains a local macOS setup command. Do not run it during an approved frozen demonstration or official evaluation: a refresh can change the snapshot and displayed results.
- Record the snapshot identifier/date, model configuration, target window and coverage when reproducing reported results.
- Keep reconstructed predictions separate from genuine live forecast records.

## 8. Important Disclaimer

QuantSight AI is intended for academic purposes only. Its predictions represent estimated market direction and do not guarantee future stock performance, price levels, or investment returns. The application should not be used as the sole basis for financial or investment decisions.

## 9. Verification and Review Status

| Requirement | Status and evidence |
| --- | --- |
| Installation and launch instructions | Aligned with supplied README and macOS terminal evidence; Windows PowerShell equivalents documented, not runtime-tested |
| Actual dashboard screenshots | 14 screenshots reviewed and referenced using repository-relative paths |
| Exact dashboard navigation and labels | Cross-checked against the supplied `app.py` and screenshot evidence |
| Troubleshooting | Documented from supplied source/configuration, including actual warning conditions; fresh error-path execution pending |
| macOS automated tests and Streamlit | Screenshot dated December 9, 2026 records 126 passed and successful Streamlit launch; 126 tests also passed on December 10 using main commit 40413ff and the existing Python environment |
| Docker | README and Compose configuration reviewed; Docker build, health check and AAPL Overview verified on December 10 |
| Application limitations | Documented, including cache differences, limited test coverage, historical replay and independent evaluation |
| Final technical review | Pending pull request review and approval; Issue #10 remains open until acceptance criteria are met |

Before closing Issue #10, verify that all referenced screenshots render in the pull request, review the recorded smoke tests and Docker evidence, and record any remaining platform or test limitations honestly. No official results or restricted data have been modified by this documentation update.
