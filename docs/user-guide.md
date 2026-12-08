# QuantSight AI User Guide

## 1. Introduction

QuantSight AI is a Streamlit-based dashboard developed for the FIN1209 Technical Analysis project. It forecasts whether the next U.S. trading session will close higher (Up) or not (Not Up).

The dashboard covers five stocks:
- Apple (AAPL)
- Microsoft (MSFT)
- NVIDIA (NVDA)
- Amazon (AMZN)
- Tesla (TSLA)

SPY is used as the shared market benchmark.

## 2. Installation and Setup

### Requirements

Before installing QuantSight AI, make sure you have:

- Python 3.12
- Git
- uv package manager
- Docker Desktop (optional, for Docker installation)

### Installation Steps

1. Download or clone the FIN1209-Group-Exam repository.
2. Open a terminal in the project root folder.
3. Install the project dependencies using:

```bash
uv sync --locked --python 3.12
```

4. Verify the installation by running:

```bash
.venv/bin/python -m pytest -q
# Windows (PowerShell)
.\.venv\Scripts\python.exe -m pytest -q
```

5. Keep the approved `.quantsight/` data snapshot in place when using the verified demo.

**Note:** Platform-specific installation instructions and Windows command equivalents are pending verification.

## 3. Running the Dashboard

### Option A: Run Using Streamlit

1. Open your terminal in the project root folder.
2. Run the following command:

```bash
.venv/bin/python -m streamlit run app.py
```

3. Open your browser.
4. **4. Open the local URL displayed in the terminal**, such as [**http://127.0.0.1:8501**](http://127.0.0.1:8501) or [**http://127.0.0.1:8502**](http://127.0.0.1:8502). The port may vary depending on the environment, so always follow the exact URL displayed in the terminal.

5. The QuantSight AI dashboard should appear.

To stop the dashboard, press `Control + C` in the terminal.

### Option B: Run Using Docker

1. Open Docker Desktop.
2. Make sure the Docker engine is running.
3. Open a terminal in the project root folder.
4. Run:

```bash
docker compose up --build --wait
```

5. Open your browser and visit:

`http://127.0.0.1:8502`

To stop the Docker application, run:

```bash
docker compose down
```

**Note:** Docker installation and troubleshooting screenshots are pending verification.

## 4. Dashboard Walkthrough

The QuantSight AI dashboard provides information about stock market trends and predicted market direction.

Users can explore the following information:

### Stock Selection

The system covers five supported stocks: AAPL, MSFT, NVDA, AMZN, and TSLA.

The dashboard allows users to examine the available stock forecasting information.

**Status:** Exact selection controls and interface labels pending screenshot verification.

### Prediction Results

The dashboard presents estimated probabilities for the next trading session.

- Up – The next completed trading session is expected to close higher.
- Not Up – The next completed trading session is not expected to close higher.

These predictions indicate estimated market direction, not a guaranteed outcome.

### Technical Indicators

The system uses technical indicators to analyze historical market information, including:

- Relative Strength Index (RSI)
- Moving Average Convergence Divergence (MACD)
- Simple Moving Average (SMA)
- Exponential Moving Average (EMA)
- Returns
- Trading volume
- Volatility

### Market Regimes

The dashboard also provides market regime information:

- Bullish – Indicates an upward market trend.
- Bearish – Indicates a downward market trend.
- Sideways – Indicates a market without a clear upward or downward trend.
- High Volatility – Tracks periods of increased market fluctuations separately.

### Historical Predictions

Users can examine historical forecasting results and model evaluation information to understand how the system performed on previously available market data.

**Status:** Exact dashboard layout, charts, and navigation controls pending verification.

## 5. Main Features

QuantSight AI includes:

1. **Stock Direction Forecasting** – Estimates whether the next trading session will close higher.
2. **Technical Analysis** – Uses indicators such as RSI, MACD, SMA, and EMA.
3. **Market Regime Analysis** – Identifies bullish, bearish, and sideways trends.
4. **Volatility Monitoring** – Tracks changes in market volatility.
5. **Historical Evaluation** – Provides historical model performance and prediction results.
6. **Multiple Stock Support** – Covers AAPL, MSFT, NVDA, AMZN, and TSLA.
7. **Market Benchmarking** – Uses SPY as a shared market benchmark.

## 6. Troubleshooting

| Problem | Possible Solution |
|---|---|
| Dashboard does not open | Check whether the Streamlit application is running and verify the correct local URL. |
| Missing Python dependencies | Run `uv sync --locked --python 3.12` again. |
| Docker is not starting | Open Docker Desktop and check whether the Docker engine is running. |
| Port is already in use | Check whether another application is using the required port. |
| Missing market data | Verify that the approved `.quantsight/` data snapshot is available locally. |
| Dashboard displays unexpected results | Check the available data snapshot and model configuration. |

**Note:** Troubleshooting solutions are initial guidance and require testing against actual application errors.

## 7. Data and Security Reminders

- Keep API keys and secret credentials private.
- Do not upload credentials to GitHub.
- Keep local environments, cache files, and generated artifacts out of Git.
- Use the approved data snapshot when reproducing the documented demonstration results.
- Data snapshot access restriction: The approved .quantsight/ data snapshot is not included in this repository and is subject to access restrictions. Do not copy, share, or regenerate this snapshot without proper authorization. If access is required, coordinate with the project team.

- Verify the data source and model configuration before comparing results.

## 8. Important Disclaimer

QuantSight AI is intended for academic purposes only. Its predictions represent estimated market direction and do not guarantee future stock performance, price levels, or investment returns.

The application should not be used as the sole basis for financial or investment decisions.

## 9. Pending Verification

The following items require further confirmation before the user guide is finalized:

- [ ] Windows-specific installation instructions.
- [ ] Actual dashboard screenshots.
- [ ] Exact dashboard navigation and control labels.
- [ ] Verified troubleshooting procedures.
- [ ] Docker setup screenshots.
- [ ] Final review and approval from the development team.

