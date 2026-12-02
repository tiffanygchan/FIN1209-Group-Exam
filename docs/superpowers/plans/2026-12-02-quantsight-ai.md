# QuantSight AI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans when authorized to use that execution method. Use test-driven-development, systematic-debugging, and verification-before-completion throughout. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a financial web application that forecasts the next U.S. trading session's closing direction and measures its out-of-sample performance against actual closes and simple baselines.

**Architecture:** A Streamlit dashboard calls one Python package for market data, indicators, training and evaluation. Cached data and replay results are reusable across date filters. A frozen final benchmark measures model performance independently of monthly walk-forward replay.

**Tech Stack:** Python 3.12, uv, pandas, scikit-learn, exchange-calendars, requests, SQLite, Streamlit, Plotly, pytest.

**Spec:** [QuantSight AI design](../specs/2026-12-02-quantsight-ai-design.md). The user approved this design and the U.S. universe on December 2, 2026. The authorization for this pass covers planning and Phase 1 only. Phase 2 begins with the genuine data check. Preserve the existing design draft, README, and local project files in Phase 1.

## Global constraints

- Work inside the FIN1209-Group-Exam workspace. Keep the interpreter, virtual environment, temporary package files, and caches inside it for this setup.
- Remain on `feature/quantsight-ai`. Do not commit, push, merge, or switch branches without approval. Report Phase 1 results before starting Phase 2.
- Support `AAPL`, `MSFT`, `AMZN`, `JPM`, and `XOM` initially, with `SPY` as a market proxy. Use authenticated Alpaca SIP daily bars and verified splits. Validate the proposed availability cutoff during Phase 2.
- Forecast a one-session close increase in equivalent share units. Lower and unchanged closes are `NOT UP`. A probability greater than `0.50` predicts `UP`. Flag a predicted direction probability below `0.55` as low confidence.
- Keep all feature inputs causal, exclude incomplete sessions, and use only labels observed before a training cutoff. Use identical evaluation dates for the baseline and model comparisons.
- Final benchmark target dates are November 3, 2025 through October 30, 2026. The demo preset is November 2 through December 2, 2026, subject to completed bars. Never fabricate market data, forecasts, probabilities, or scores. Use synthetic inputs only in tests.
- Teammate-reviewed PRs target `main` after authorization. Keep `.Rhistory`, credentials, environment files, and market-data caches out of Git.

## File map

| Phase | Files | Responsibility |
| --- | --- | --- |
| 1 | `.gitignore`, `.python-version`, `pyproject.toml`, `uv.lock`, `src/quantsight/__init__.py`, `tests/test_foundation.py` | Reproducible local Python environment and importable package |
| 2 | `src/quantsight/sessions.py`, `src/quantsight/provider.py`, `src/quantsight/data.py`, `tests/test_sessions.py`, `tests/test_provider.py`, `tests/test_data.py` | Session timing, Alpaca transport, validation, cache, and genuine-data smoke test |
| 2 | `src/quantsight/features.py`, `tests/test_features.py` | Causal price and volume indicators, market regimes, and next-session labels |
| 3 | `src/quantsight/models.py`, `src/quantsight/backtest.py`, `src/quantsight/metrics.py`, `tests/conftest.py`, `tests/test_models.py`, `tests/test_backtest.py`, `tests/test_metrics.py`, `docs/phase-3-verification.md` | Chronological model selection, monthly replay, immutable forecast storage, and fixed benchmark evaluation |
| 4 | `app.py`, `src/quantsight/dashboard.py`, `.streamlit/config.toml`, `tests/test_app.py` | Local Streamlit views, cached market data, frozen forecasts, walk-forward replay, and evaluation records |
| 5 | `README.md`, `docs/benchmark.md`, `.github/workflows/tests.yml`, optional `Dockerfile` and `.dockerignore` | Verified launch instructions, reproducible results, PR checks, and a container if the target environment calls for one |

## Review focus

- A provider returns a bar for a shortened session before the publication cutoff. The session remains ineligible until the cutoff. See Task 2.
- A request fails after one page succeeds. The last complete snapshot stays usable and its data date remains visible. See Task 2.
- A stock split or proxy observation after the forecast date changes. Earlier indicator and regime rows stay identical. See Task 3.
- A requested window starts in the middle of a month. A shared date retains the model fit and prediction it has in a wider range. See Task 5.
- A custom range contains only one actual class or ends on a pending session. Undefined metrics stay unavailable and pending outcomes never affect denominators. See Tasks 5 and 6.

---

## Phase 1 · Project foundation

### Task 1 · Make the project installable and verify the local environment

**Files:** Create `.gitignore`, `.python-version`, `pyproject.toml`, generated `uv.lock`, `src/quantsight/__init__.py`, and `tests/test_foundation.py`. `.venv/` and `.local/` are generated workspace directories. Preserve `README.md`, the existing design, and `.Rhistory`.

**Interfaces:** `quantsight` is importable after an editable project install. `uv sync --locked` restores the environment from the lock. `.venv/bin/python -m pytest` runs the suite without network or market credentials.

- [x] Verify that the workspace is the Git root, the branch is `feature/quantsight-ai`, and the current commit and user files are accounted for. Review the approved design.
- [x] Add `test_installed_project_is_importable` to `tests/test_foundation.py`.

  ```python
  from importlib.util import find_spec

  def test_installed_project_is_importable():
      assert find_spec("quantsight") is not None
  ```

- [x] Run `python3 -B -c 'import runpy; runpy.run_path("tests/test_foundation.py")["test_installed_project_is_importable"]()'`. Expect an `AssertionError` before the package exists and is installed. This assertion only uses the standard library, so it can run before installing the Python 3.12 environment.
- [x] Add the `src` package and build metadata. Pin the interpreter to Python 3.12 and lock `exchange-calendars`, `pandas`, `plotly`, `requests`, `scikit-learn`, and `streamlit` plus the `pytest` development dependency. Ignore local virtual environments, tooling, Python artifacts, credentials, data caches, and `.Rhistory`.
- [x] Set up Python 3.12 and `.venv` inside the project. Use workspace-local storage for downloaded tooling, temporary files and package caches. Run `uv sync`, then `uv sync --locked` to prove the existing lock is sufficient.

  Run these commands from the project root. Use `uv` from `PATH` or replace `uv` with `.local/bin/uv`.

  ```sh
  mkdir -p .local/tmp
  export TMPDIR="$PWD/.local/tmp"
  export UV_CACHE_DIR="$PWD/.local/cache"
  export UV_PYTHON_INSTALL_DIR="$PWD/.local/python"
  export UV_PYTHON_BIN_DIR="$PWD/.local/bin"
  export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
  export UV_NO_ENV_FILE=1
  uv --no-config python install 3.12 --no-bin
  uv --no-config sync --managed-python --locked
  .venv/bin/python -m pytest
  ```

- [x] Run `.venv/bin/python -m pytest` and `uv pip check --python .venv/bin/python`. Expect the smoke test to pass and the environment to have no broken requirements. Check that `git check-ignore` identifies `.Rhistory` and `.venv` as ignored and that the branch, HEAD, README, and design draft match their starting state. Report findings and stop for Phase 2 approval.

**Phase 1 evidence, December 2, 2026.** The import assertion failed before installation. The full suite passed with one test on Python 3.12.16. The offline locked sync and dependency check passed. The installed package and all six direct runtime dependencies imported in isolated mode, and an in-memory SQLite query succeeded. The branch is `feature/quantsight-ai` at `ec9507b`. The `.Rhistory` file remains in place and is ignored. Phase 2 has not started.

## Phase 2 · Market data and technical indicators

### Task 2 · Retrieve and cache complete market sessions

**Files:** Create `sessions.py`, `provider.py`, and `data.py` under `src/quantsight/`, with `tests/test_sessions.py`, `tests/test_provider.py`, and `tests/test_data.py`.

**Interfaces:** `sessions(start: date, end: date) -> pd.DataFrame` returns exchange session dates indexed by `session`, with UTC `opens_at`, `closes_at`, and `available_at`. `AlpacaProvider.fetch(symbols: tuple[str, ...], start: date, end: date, *, now: datetime) -> MarketRows` returns raw daily bars and split events with source metadata. `MarketDataStore.load(ticker: str, start: date, end: date, *, now: datetime, refresh: bool = True) -> MarketSnapshot` returns validated ticker and proxy `MarketRows`, a content ID, acquisition time, latest available dates, and refresh error when serving a usable cache.

- [x] Write failing tests with a clock and replayed HTTP responses. Assert that November 26, 2026 has no session. Assert that November 27 closes at 18:00 UTC and its bar is excluded before the proposed 01:15 UTC next-day publication time. Assert that an unsupported ticker makes zero requests, two successful pages combine, and a failure on the second page preserves the previous snapshot and date. Assert that loading an already covered interval makes zero additional requests.
- [x] Run the session, provider, and cache tests and observe the missing implementation and targeted failing regression tests.
- [x] Implement the exchange session map and delayed availability check. Connect to Alpaca's `/v2/stocks/bars` and `/v1/corporate-actions` endpoints with parameterized batches, page tokens, finite timeouts, and bounded transient retries. Validate OHLCV, session membership, split factors, and duplicates before atomically storing new coverage and source metadata in SQLite. Reuse available ranges and fill only missing or newly eligible dates. The close is the raw `c` value from the Alpaca SIP daily bar.
- [x] Run the same tests and the full suite. Record the live unauthenticated response and run an independent reference-data check.
- [x] Verify the user-authenticated Alpaca cache for `AAPL` and `SPY`. Compare normal and shortened sessions against published closing quotes, verify the genuine AAPL split and latest published session, and check coverage for pre-benchmark training, validation, and evaluation.

### Task 3 · Build indicators, market regimes, and labels

**Files:** Create `src/quantsight/features.py` and `tests/test_features.py`.

**Interfaces:** `build_features(snapshot: MarketSnapshot, schedule: pd.DataFrame) -> pd.DataFrame` returns sorted, session-indexed features and nullable `target_date`/`actual_up`, ticker closes, `trend`, and `high_volatility`. Expose `STANDARD_FEATURES` and `REGIME_FEATURES` as column name tuples. Feature-ready rows can be used before their outcomes exist.

- [x] Write failing hand-checked tests. A flat price window with sufficient observations yields RSI 50 and volatility 0. A 2-for-1 split from raw close 100 to 51 produces a split-neutral return of approximately 0.02 and label `UP`. Equal split-neutral closes give `NOT UP`. An absent adjacent session leaves the label unavailable. Changing future splits, ticker bars, and SPY bars must preserve every already-available earlier feature row. Check the bullish, bearish, sideways, and independent high-volatility cases.
- [x] Run the feature tests and observe the missing feature implementation.
- [x] Implement causal split normalization and trailing feature windows from the design. Reset rolling windows across gaps. Align SPY by origin date. Derive targets from the exchange-provided next session and assign a label only when that session's close is available. Keep label and target metadata out of the model feature columns.
- [x] Run the feature tests and full suite. Compare expected indicator values against the hand-calculated fixtures and calculations made independently on genuine reference bars.

### Phase 2 verification and Alpaca setup

- December 2, 2026. The user authenticated and cached 2,744 Alpaca SIP bars each for AAPL and SPY, through December 1, 2026, with no missing sessions. The six sampled closes and the real AAPL four-for-one split were confirmed without credential access or an API refresh. Close references and the publication-timing limitation are documented in the [Phase 3 verification report](../../phase-3-verification.md).
- Independent reference check. Market History supplied 498 regular-session bars per ticker from December 5, 2024 through December 1, 2026. All 996 bars matched the exchange calendar without gaps. Independently calculated values matched 15 sampled numeric indicators, the latest regime and volatility flag, and all 497 available adjacent-session labels. There were 226 aligned feature-ready rows and 225 with known outcomes. The raw CSVs are ignored under `.quantsight/reference/` and were kept separate from the Alpaca cache. This sample verifies the feature pipeline and is too short for the planned initial training and validation. [Market History U.S. equity data](https://getmarkethistory.com/docs/guides/historical-stock-market-data/)
- Automated checks. The full suite passed with 31 tests on Python 3.12.16. The installed package was rebuilt locally from the lock. To keep pytest's temporary files inside the project, run `mkdir -p .local/tmp` and then `TMPDIR="$PWD/.local/tmp" .venv/bin/python -m pytest`.
- Fallback proposal. If the free Alpaca account cannot access the required SIP history, evaluate Market History's free account. The service documents full hourly-or-coarser history on that plan, raw daily OHLCV, and split records. Validate keyed access and the later publication cutoff before approving any switch. [Market History free plan](https://getmarkethistory.com/#pricing) · [Market History corporate actions](https://getmarkethistory.com/docs/corporate-actions)

Create a free Paper Trading account and generate the API key and secret from the Alpaca dashboard. Run this smoke test from the project root in a local `zsh` terminal. The prompts hide both values, and the environment variables expire when the subshell exits. [Alpaca setup guide](https://docs.alpaca.markets/us/v1.1/docs/getting-started-with-alpaca-market-data) · [Delayed SIP access](https://docs.alpaca.markets/us/v1.4.2/docs/market-data-faq)

```zsh
(
  set +x
  read -rs 'APCA_API_KEY_ID?Alpaca key ID: '
  printf '\n'
  read -rs 'APCA_API_SECRET_KEY?Alpaca secret key: '
  printf '\n'
  export APCA_API_KEY_ID APCA_API_SECRET_KEY
  PYTHONPATH="$PWD/src" .venv/bin/python - <<'PY'
from collections import Counter
from datetime import datetime, timedelta, timezone

from quantsight.data import MarketDataStore
from quantsight.features import build_features
from quantsight.provider import HISTORY_START, MarketDataError
from quantsight.sessions import NEW_YORK, sessions

now = datetime.now(timezone.utc)
end = now.astimezone(NEW_YORK).date()
store = MarketDataStore(".quantsight/alpaca-sip.sqlite")
try:
    snapshot = store.load("AAPL", HISTORY_START, end, now=now, force=True)
except MarketDataError as error:
    raise SystemExit(str(error)) from None
if snapshot.refresh_error:
    raise SystemExit(snapshot.refresh_error)

frame = build_features(snapshot, sessions(HISTORY_START, end + timedelta(days=7)))
print(snapshot.rows.source, snapshot.rows.feed, snapshot.snapshot_id)
print("Bars by ticker", dict(Counter(bar.symbol for bar in snapshot.rows.bars)))
print("Latest data dates", snapshot.latest_available_dates)
print("Missing session counts", {ticker: len(days) for ticker, days in snapshot.missing_sessions.items()})
print("Feature-ready rows with known outcomes", int((frame.features_ready & frame.actual_up.notna()).sum()))
PY
)
```

## Phase 3 · Machine learning and backtesting

### Task 4 · Fit and select the model candidates chronologically

**Files:** Create `src/quantsight/models.py` and `tests/test_models.py`.

**Interfaces:** `select_models(frame: pd.DataFrame, *, cutoff: date) -> ModelSelection` returns the paired settings, selected ML and baseline names, three validation scores per candidate, and selection cutoff. `fit_models(frame: pd.DataFrame, selection: ModelSelection, *, cutoff: date) -> FittedModels` returns callable standard and regime-aware classifiers, calibrators, baselines, and fit cutoff. `FittedModels.predict(row: pd.Series) -> dict[str, ModelPrediction]` returns the candidate names, binary predictions, and optional calibrated `probability_up`.

- [x] Write tests for embargoed folds, minimum chronological history, identical settings and dates for paired candidates, baseline outputs, probability thresholds, and model explanations.
- [x] Run the model tests before implementation and observe the missing model module.
- [x] Implement expanding chronological training and selection on the three most recent complete eligible folds. Fit `StandardScaler` inside the Logistic Regression pipeline. Fit Random Forest with 200 trees and seed 42. Rank settings by validation balanced accuracy and raw out-of-fold Brier score, then calibrate on earlier out-of-fold probabilities. Use the same inputs and comparison dates for all variants except the additional regime columns. Keep all four baselines auditable.
- [x] Run the model tests and full suite. Verify real estimator fits and valid probabilities. Use the genuine Phase 3 benchmark to measure performance.

### Task 5 · Build monthly replay, frozen benchmark, and live issuance

**Files:** Create `src/quantsight/backtest.py` and `tests/test_backtest.py`. Extend `src/quantsight/data.py` only if SQLite persistence needs the shared connection.

**Interfaces:** `run_replay(frame: pd.DataFrame, *, ticker: str, start: date, end: date, snapshot_id: str) -> pd.DataFrame` returns forecast and actual rows within inclusive target dates. `run_benchmark(frame: pd.DataFrame, *, ticker: str, snapshot_id: str) -> pd.DataFrame` uses the fixed benchmark boundaries. `issue_forecast(frame: pd.DataFrame, *, ticker: str, now: datetime, snapshot_id: str, database: Path) -> ForecastRecord` returns the current pre-open forecast or the already-issued record for that target. Results include origin, target, issuance when applicable, fits and selection cutoffs, model, regime, predicted probability/direction, actual direction, and correctness.

- [x] Write tests for date-range invariance, pending grades, frozen benchmark outcomes, immutable pre-open forecasts, late issuance, and invalid ranges.
- [x] Run the replay tests before implementation and observe the missing replay module.
- [x] Implement deterministic monthly anchors independent of the display range, freeze benchmark configuration and fitted values, reuse fits within each ticker snapshot, and persist the first issued forecast separately. Preserve requested dates and the split between pending forecasts and scored outcomes.
- [x] Run the replay tests and full suite. Verify the benchmark and demo date bounds against the genuine exchange schedule.

### Task 6 · Calculate metrics and compare like-for-like results

**Files:** Create `src/quantsight/metrics.py` and `tests/test_metrics.py`.

**Interfaces:** `summarize(rows: pd.DataFrame, *, eligible_sessions: int) -> Scorecard` returns counts, coverage, directional accuracy, balanced accuracy, positive-class precision/recall/F1, confusion matrix and optional Brier score. `compare_candidates(rows: pd.DataFrame, *, eligible_sessions: int) -> pd.DataFrame` returns matched benchmark results with standard-to-regime deltas. Each candidate uses the same target dates in a comparison.

- [x] Write hand-counted metric tests and tests for missing denominators, pending rows, low-confidence outcomes, paired dates and labels, and regime sample counts.
- [x] Run the metrics tests before implementation and observe the missing metrics module.
- [x] Implement scores from observed rows with label order `[NOT UP, UP]`, missing undefined values, paired regime deltas, condition breakdowns, and Brier score.
- [x] Run all tests and independently check the genuine metrics against scikit-learn. The fixed benchmark scored 250 sessions and the demo scored 21 through December 1. December 2 remains pending. See the [Phase 3 verification report](../../phase-3-verification.md).

## Phase 4 · Dashboard

### Task 7 · Present the forecast, replay, and model comparison

**Files:** Create `app.py`, `src/quantsight/dashboard.py`, `.streamlit/config.toml`, and `tests/test_app.py`.

**Interfaces:** `.venv/bin/python -m streamlit run app.py` starts the dashboard when the project package is installed. The dashboard reads the existing SQLite cache and checksum-verified frozen models. The separate setup script handles authenticated data refresh. Phase 3 replay and benchmark results retain their original policy. The optimized model appears under predictive analytics and matched validation. The fresh evaluation view shows pending status until recorded independent results exist.

- [x] Write failing Streamlit AppTest cases with an isolated SQLite fixture and known evaluation records. Verify the ticker and source, dated forecast, all evaluation types, pending outcomes, original replay metrics, CSV download, and graceful empty-cache, unavailable-ticker, and reversed-range states.
- [x] Run the integration tests before implementation and observe the missing app and data adapter. Add a regression test for the actual-price chart scale after inspecting its browser rendering.
- [x] Implement the six requested views with the local navy and teal theme. Use the checksum-verified optimized model for directional estimates and the original Phase 3 engine for custom replay. Reuse the matching saved demo and keep optimization validation separate from the original benchmark and the pending prospective assessment. Keep all data and model artifacts read-only in the dashboard.
- [x] Run the full installed suite and browser smoke test with genuine cached data. Confirm all six views, 1440px and 390px layouts, 21 graded demo sessions and its CSV download, plus a separate October 19–23 custom replay.

**Phase 4 verification** · 58 tests passed. The latest cache ends December 1, 2026. The optimized December 2 estimate is low confidence and shown as a historical reconstruction. The demo grades 21 completed sessions and leaves December 2 pending. Fresh independent results are pending. Cache and model checksums matched their saved values.

Launch locally from the project root using `.venv/bin/python -m streamlit run app.py`. The local configuration binds to `127.0.0.1`. The setup script handles any later cache refresh separately.

## Phase 5 · Verification and deployment

### Task 8 · Reproduce genuine benchmark results and document the launch

**Files:** Update `README.md`; create `docs/benchmark.md` and `.github/workflows/tests.yml`. Add `Dockerfile` and `.dockerignore` if a container is required for the chosen demo or host.

**Interfaces:** `uv sync --locked`, `uv run --locked pytest`, and `uv run --locked streamlit run app.py` are the documented setup, test, and launch commands. PR checks need no provider credentials. Genuine results record the data snapshot, model policy, evaluation dates, counts, and coverage.

- [ ] Write or extend an integration check that grades prediction rows independently of the dashboard, exercises forecast and custom replay through the configured data boundary, and verifies report counts. Run the check and establish the expected failure before correcting any mismatch.
- [ ] Add PR test automation. Run the full fixture suite separately from the authorized live-data check. Exercise each approved ticker and SPY, cross-check sample closes and labels, rerun fixed benchmark scores from saved prediction records, and record the actual results and coverage. If access is unavailable, report what is pending instead of filling in results.
- [x] Document installation, credential setup, running tests, starting Streamlit, the demo date preset, and the evaluation methodology. Use Python 3.12 and install from the lock. Mount the local cache read-only. Verify the image starts and Streamlit's health endpoint responds.
- [x] Run a clean locked install and full automated suite. Verify the real-data run, README instructions, report calculations, and final branch diff. Record exactly what passed. Use the team's review and Git authorization before any remote operation.

**Phase 5 local verification, December 3, 2026** · Docker Engine 29.10.1 built `quantsight-ai:local` for Linux ARM64 with Python 3.12.16 and 44 packages checked against the lock. Docker's direct PyPI connection failed at TLS; the local wheel build succeeded. Streamlit returned `ok` on port 8502. The non-root container used its read-only Alpaca cache for ticker-specific predictions and the 21 completed demo sessions per stock. Chrome verified all six views, five stock choices, candle and volume charts, model comparison bars, the backtest download, and the 390 px layout. The host suite passed 64 tests. macOS had offloaded a saved manifest; making the existing files available locally resolved the container read error. The approved AAPL artifacts and market database were reused. Git remained on `feature/quantsight-ai` at `ec9507b`. The next step is group review before any commit or remote operation.
