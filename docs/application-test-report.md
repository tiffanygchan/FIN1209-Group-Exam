# QuantSight AI – Application Testing Report

**Tester:** Androu  
**Role:** Application Testing  
**Assigned Issue:** [Issue #7 – Application Testing: Dashboard Functionality and Bug Reporting](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/7)  
**Testing Date:** December 7, 2026  
**Operating System:** Windows  
**Application:** QuantSight AI  
**Local Address:** http://127.0.0.1:8501

## 1. Objective

The purpose of this testing activity was to verify the local application setup, run automated tests, inspect the dashboard's functionality, and document any issues or limitations encountered during testing.

## 2. Local Environment Setup

The local development environment was successfully prepared.

| Task | Result |
|---|---|
| Python environment | Successful |
| uv installation | Successful |
| Project dependencies (`uv sync --locked --python 3.12`) | Successful |
| Automated test execution | Successful |
| Streamlit application launch | Successful |

The application was launched locally using:

`.\.venv\Scripts\python.exe -m streamlit run app.py`

The application became accessible at `http://127.0.0.1:8501`.

## 3. Automated Testing Results

The project's automated test suite was executed using:

`.\.venv\Scripts\python.exe -m pytest -q`

**Result: 64 passed in 89.02 seconds.**

No automated test failures were reported.

## 4. Stock Ticker Testing

The five required stock tickers were selected and inspected through the Overview page.

| Stock | Overview Result |
|---|---|
| AAPL | Blocked – Blank dashboard content |
| MSFT | Blocked – Blank dashboard content |
| NVDA | Blocked – Blank dashboard content |
| AMZN | Blocked – Blank dashboard content |
| TSLA | Blocked – Blank dashboard content |

The dashboard displayed the following warning:

`No local Alpaca cache was found. Use the project's setup_alpaca.sh to populate it.`

The expected stock information and dashboard outputs were not displayed.

## 5. Dashboard View Testing

The six available dashboard views were inspected.

| Dashboard View | Result | Observation |
|---|---|---|
| Overview | Blocked | Dashboard content remained blank |
| Predictive Analytics | Blocked | Prediction outputs were not displayed |
| Historical Backtesting | Blocked | Backtesting outputs were not displayed |
| Model Comparison | Blocked | Model comparison results were not displayed |
| Market Regime Analysis | Blocked | Market regime results were not displayed |
| Methodology and Limitations | Passed | Text content loaded successfully |

The five data-dependent views could not be fully verified because the required local market data cache was unavailable.

## 6. Additional Observations

### 6.1 Missing Local Alpaca Cache

The application displayed a warning indicating that no local Alpaca cache was found.

The README explains that the approved `.quantsight/` snapshot should be preserved for the verified demonstration. After inspecting the project directory, the `.quantsight/` folder was not present.

Following coordination with Toni, it was confirmed that the original approved market data snapshot is preserved on Tiffany Chan's laptop. Due to Alpaca SIP market data redistribution restrictions, the snapshot will remain on Tiffany's device for the final demonstration and will not be copied into this repository.

Toni instructed that testing should proceed by documenting the successful local setup, automated test results, and missing cache as a testing limitation. Dataset regeneration was not required.

No attempt was made to regenerate the dataset or run `setup_alpaca.sh`.

### 6.2 Browser Console Observation

While inspecting the TSLA Predictive Analytics page, the browser console displayed the following messages:

- WebSocket connection failed because the page entered Back-Forward Cache.
- Streamlit client reported `WebSocket onerror`.
- Browser performance warning: error handler took 166ms.
- Browser performance warning: forced reflow took 30ms.

These messages were recorded for further investigation. The WebSocket error may be related to browser page caching and has not been confirmed as the cause of the blank dashboard.

### 6.3 Screenshot Evidence

The following screenshot documents the blank Overview page observed while testing TSLA.

![TSLA Overview showing blank dashboard](evidence/TSLA_Overview_Blank.png)

## 7. Tests Not Verified

The following requirements could not be fully tested because the dashboard's data-dependent content was unavailable:

| Test | Status | Reason |
|---|---|---|
| Prediction target and input cutoff dates | Not Verified | Prediction output unavailable |
| Custom historical backtest date range | Not Verified | Backtesting controls unavailable |
| Invalid date range handling | Not Verified | Date controls unavailable |
| CSV download and exported columns | Not Verified | Export option was not visible |
| Prediction results for all five stocks | Not Verified | Local market data cache unavailable |

These tests were not marked as failures because the required functionality could not be properly evaluated.

## 8. Overall Assessment

The local development environment was successfully configured, and all 64 automated tests passed.

The application launched successfully, and the Methodology and Limitations page displayed its content.

However, the data-dependent dashboard views remained blank because the approved local Alpaca cache was unavailable.

Following Toni's instructions, no dataset regeneration or API credential setup was attempted.

Further functional verification of predictions, backtesting, date selection, and CSV export remains pending access to the approved demonstration environment.

## 9. Conclusion

The initial application testing activity confirmed that the project can be installed and launched locally and that its automated test suite passes.

The missing local market data cache prevented complete verification of the dashboard's data-dependent functionality. This limitation was communicated to Toni and documented in this report.

**Testing Status:** Initial testing completed with documented limitations.

## 10. Project-Owner Integration Testing – December 8, 2026

The following results were reported by Tiffany as part of the project's integration testing. These results are separate from my original Windows testing.

**Environment:** macOS

**Results:**
- Automated test suite: 93 tests passed in 20.62 seconds.
- All six dashboard sections loaded successfully.
- Predictive Analytics displayed the optimized Logistic Regression model.
- The original December 1 dataset was verified unchanged using its SHA-256 checksum.
- Git working tree was clean.
- A local Python import issue was resolved using `PYTHONPATH=src`, without modifying source code or retraining the model.

These results are documented under [Issue #7 – Application Testing](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/7), with broader integration details tracked in [Issue #13 – Project Integration](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/13).

## 11. Latest Integration Testing – December 9, 2026

Tiffany reported a subsequent integration test using commit `cdc88f6`.

**Environment:** macOS, Python 3.12

**Results:**
- Automated test suite: 126 tests passed in 16.77 seconds.
- Git working tree was clean.
- Local `main` branch was synchronized with `origin/main`.
- The cached market database SHA-256 checksum remained unchanged.
- An initial import issue was traced to an outdated locally installed Python package. Testing against the current repository source resolved the issue without changing the source code or cached database.

**Latest follow-up – commit `4225f9a` (after PR #21 integration):**

- Automated test suite: **126 tests passed in 14.55 seconds**.
- This result supersedes the earlier test execution time while retaining the same total of 126 passing tests.


These are project-owner integration results and were not tests personally executed by me.

QA tracking: [Issue #7 – Application Testing](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/7). Related integration tracking: [Issue #13 – Project Integration](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/13).

## 12. Docker Regression Testing – December 9, 2026

Tiffany also reported successful Docker regression testing associated with [PR #27 – Fix read-only SQLite cache access in Docker](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/27).

**Environment:** macOS, Docker

**Results:**
- Docker image built successfully.
- Container started successfully and remained healthy.
- All six dashboard sections passed manual navigation checks.
- Cached market data loaded successfully through December 7, 2026.
- SHA-256 database checksums before and after testing matched.
- No SQLite WAL or SHM files were observed.
- No market data refresh was performed.

**Result:** Docker regression testing passed according to the project-owner report.

At the time of this report update, PR #27 remained open and was awaiting review. Passing regression tests do not mean that the pull request has been merged.

## 13. Remaining Functional Verification and Limitations

Although the project-owner integration and Docker regression results are positive, several verification activities remain pending.

The following Issue #7 dashboard verification items have not yet been independently verified by me on the updated integrated build:

- Prediction target and input cutoff dates.
- Custom historical backtest date selection.
- Invalid date range handling.
- CSV download functionality and exported columns.
- Prediction records for all five supported stocks: AAPL, MSFT, NVDA, AMZN, and TSLA.

The related Issue #13 also tracks the remaining project integration and official evaluation requirements:

- Updated frozen dataset and five-stock prediction records.
- Model artifact and configuration verification.
- Actual-data validation.
- Authorized official profitability evaluation.

My original Windows testing limitations remain applicable: I did not have access to the approved local Alpaca cache, and I did not regenerate or copy the dataset.

Further verification will be added when the required approved testing environment and instructions are available from the project team.

## 14. Updated Overall Assessment

My original Windows testing confirmed that the development environment could be configured, the application could be launched, and all 64 automated tests passed. However, the missing approved market data cache prevented complete functional verification.

Subsequent project-owner testing reported 93 and then 126 passing automated tests, successful dashboard integration checks, and successful Docker regression testing. These results provide additional evidence of project progress but are distinct from my personally performed tests.

**Overall Status:** Initial application testing completed with documented limitations. Project-owner integration and Docker regression testing reported as passed. Remaining functional verification and official profitability evaluation are pending.
