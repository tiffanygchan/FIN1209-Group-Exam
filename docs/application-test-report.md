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

The README explains that the approved `.quantsight/` snapshot is required for the verified demonstration. After inspecting the project directory, the `.quantsight/` folder was not present in my local Windows environment.

Following coordination with Toni, it was confirmed that the original approved December 1 market dataset is preserved on Tiffany Chan's laptop. Its integrity was verified during the December 8 project-owner integration testing using its SHA-256 checksum. Due to Alpaca SIP market data redistribution restrictions, this original dataset will remain on Tiffany's device and will not be copied into this repository.

This preserved December 1 dataset should be distinguished from the working cached market database used during the December 9 Docker regression testing. The project-owner report confirmed that this working database contained cached market data through December 7, 2026. Its SHA-256 checksum remained unchanged before and after Docker testing, and no market data refresh was performed.

Toni instructed that my local testing should proceed by documenting the successful setup, automated test results, and missing cache as a testing limitation. Dataset regeneration was not required.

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

**Reference commit:** `0954d28`

**Environment:** macOS

**Results:**
- Automated test suite: 93 tests passed in 20.62 seconds.
- All six dashboard sections loaded successfully.
- Predictive Analytics displayed the optimized Logistic Regression model.
- The original December 1 dataset was verified unchanged using its SHA-256 checksum.
- Git working tree was clean.
- A local Python import issue was encountered during this testing session and resolved using `PYTHONPATH=src`, without modifying source code or retraining the model.

These results are documented under [Issue #7 – Application Testing](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/7), with broader integration details tracked in [Issue #13 – Project Integration](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/13).

## 11. Latest Integration Testing – December 9, 2026

Tiffany reported subsequent integration testing following the December 8 results.

**Environment:** macOS, Python 3.12

**December 9 reference commit:** `cdc88f6`

**Results:**
- Automated test suite: 126 tests passed in 16.77 seconds.
- Git working tree was clean.
- Local `main` branch was synchronized with `origin/main`.
- The cached market database SHA-256 checksum remained unchanged.
- An initial Python import issue was traced to an outdated locally installed Python package. Testing against the current repository source resolved the issue without modifying the source code or cached database.

**Latest follow-up – commit `4225f9a` (after PR #21 integration):**

- Automated test suite: **126 tests passed in 14.55 seconds**.
- This is the latest reported integration test result and supersedes the earlier December 9 execution time of 16.77 seconds.

These are project-owner integration results reported by Tiffany and were not tests personally executed by me.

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

My original Windows testing confirmed that the development environment could be configured, the application could be launched, and all 64 automated tests passed. However, the absence of the approved local Alpaca cache prevented complete functional verification of the data-dependent dashboard views.

Subsequent project-owner integration testing reported 93 automated tests passed on December 8, followed by 126 automated tests passed in 16.77 seconds on December 9. The latest follow-up after PR #21 integration, referenced by commit `4225f9a`, reported **126 automated tests passed in 14.55 seconds**.

The project owner also reported successful dashboard integration checks and Docker regression testing under PR #27. The December 9 Docker testing confirmed that the working cached market database contained data through December 7 and that its checksum remained unchanged during testing.

These integration and Docker results provide additional evidence of project progress but are separate from my personally performed Windows testing.

**Overall Status:** Original Windows application testing completed with documented limitations. Latest project-owner integration testing and Docker regression testing reported as passed. Remaining independent functional verification and official profitability evaluation requirements are still pending.

## 15. Independent Windows Verification – December 10–11, 2026

I performed a reproduced verification of the integrated application on Windows using the QA documentation branch.

**Original Windows verification:**
- Repository branch: `main`
- Verified commit: `5457f13`
- Automated test suite: **126 tests passed in 89.66 seconds**.

The reproduced verification below used the same code commit, but was performed on the `androu/windows-qa-verification` branch.

**Environment:**
- Operating system: Windows
- Shell: Windows PowerShell
- Python: 3.12.16
- Repository branch at reproduced verification: `androu/windows-qa-verification`
- Verified commit: `5457f13`

**Installation and automated testing:**
- `uv sync --locked --python 3.12` completed successfully.
- The project source path was configured using `PYTHONPATH=src`.
- Automated test suite: **126 tests passed in 76.01 seconds**.
- No test failures were reported.

**Application launch and dashboard navigation:**

The Streamlit application launched successfully using:

`.\.venv\Scripts\python.exe -m streamlit run app.py`

I personally opened and checked the following dashboard sections:

- Overview
- Predictive Analytics
- Historical Backtesting
- Model Comparison
- Market Regime Analysis
- Methodology and Limitations

The Methodology and Limitations page loaded successfully and displayed the project's methodology, model descriptions, limitations, and academic-purpose disclaimer.

The five data-dependent sections displayed the warning that no local Alpaca cache was found. Consequently, their data-dependent functionality could not be fully verified in my Windows environment.

**Data and verification limitations:**

- The authorized local Alpaca cache was not available in my environment.
- I did not regenerate, copy, or modify the approved dataset.
- I did not independently verify data-dependent predictions, historical backtesting results, model comparisons, or market regime outputs.
- Docker-specific procedures and the additional macOS functional tests were not personally performed by me.

**Supporting evidence:**

The following screenshots were captured during a reproduced Windows verification on December 10–11, 2026:

- `docs/evidence/windows-pytest-verification.png` – PowerShell output showing 126 passing automated tests.
- `docs/evidence/windows-streamlit-launch.png` – Successfully launched dashboard with the missing Alpaca cache warning.

These screenshots document the reproduced verification, not the original December 10 test execution. No screenshots were retained from the original execution.

## 16. Additional Project-Owner Functional Testing – PR #32

Tiffany provided additional functional testing results from her separate macOS environment through PR #32. These results are documented as project-owner testing and were not independently reproduced on my Windows machine.

The reported verification activities included:

- Docker dashboard restart.
- Historical backtest date controls and invalid date range validation.
- CSV export.
- Five-stock comparison.
- Optimization validation warning behavior.
- AAPL optimized Logistic Regression prediction.
- Low-confidence warning behavior.
- Chart history selection.

**AAPL and NVDA model availability clarification:**

Tiffany clarified that during her macOS testing:

- AAPL successfully displayed an optimized Logistic Regression prediction using the available local data cache and model artifacts.
- NVDA displayed the expected missing optimization validation warning.

Toni's separate observation was a general optimized-model availability warning from her macOS testing environment. She did not specifically verify whether that warning concerned AAPL or NVDA.

These observations are environment-specific and are recorded separately. They do not establish optimized-model availability across all environments or tickers.

## 17. Updated Overall QA Assessment

My original Windows verification on `main` at commit `5457f13` completed with 126 passing automated tests in 89.66 seconds. I reproduced the test run on the `androu/windows-qa-verification` branch, using the same code commit, and again obtained 126 passing tests in 76.01 seconds. The Streamlit application also launched successfully using Python 3.12.16.

The Methodology and Limitations page loaded successfully. However, the five data-dependent dashboard sections displayed the missing local Alpaca cache warning, preventing complete independent functional verification of their data-dependent features.

The reproduced Windows verification is supported by the newly captured test and application screenshots in `docs/evidence/`.

Tiffany's additional macOS functional testing results in PR #32 are documented separately. Her successful AAPL optimized prediction and NVDA optimization validation warning are retained as distinct environment-specific observations, together with Toni's separate general model availability warning.

**Overall Status:** Windows installation, automated testing, application launch, and available dashboard navigation checks completed. Data-dependent Windows functionality remains unverified because the authorized cache was unavailable. Project-owner macOS functional testing is documented separately and should not be interpreted as personally verified Windows testing. Further verification and official profitability evaluation remain subject to the project's authorized data and evaluation requirements.

## 18. User Guide and README Walkthrough Checklist

The following checklist distinguishes procedures I personally tested from instructions I reviewed but did not execute.

**Installation and launch**
- [x] Reviewed the README quick-start instructions.
- [x] Reviewed the User Guide installation and launch procedures.
- [x] Personally installed project dependencies using `uv sync --locked --python 3.12`.
- [x] Personally launched the Streamlit application on Windows.
- [x] Confirmed that the application opened successfully in the browser.

**Dashboard navigation and documentation**
- [x] Personally opened Overview.
- [x] Personally opened Predictive Analytics.
- [x] Personally opened Historical Backtesting.
- [x] Personally opened Model Comparison.
- [x] Personally opened Market Regime Analysis.
- [x] Personally opened Methodology and Limitations.
- [x] Confirmed that the academic-purpose disclaimer was displayed.
- [x] Reviewed the User Guide troubleshooting instructions.

**Procedures not fully tested**
- [ ] Docker-specific installation and runtime procedures were not personally executed.
- [ ] All troubleshooting scenarios were not individually reproduced.
- [ ] Full data-dependent dashboard functionality could not be verified because the authorized Alpaca cache was unavailable.

The checks above reflect my own Windows verification and documentation review. Procedures marked as not tested should not be interpreted as verified functionality.

## 19. Project-Owner Functional Verification – December 10, 2026

Tester: Tiffany Chan
Environment: macOS, Docker
Working market cache: December 7, 2026

| Test | Actual result | Status |
|---|---|---|
| Docker dashboard restart | Dashboard loaded successfully | Pass |
| Custom backtest dates | Results generated for November 30–December 2 | Pass |
| Invalid date range | Invalid dates rejected with a validation message | Pass |
| CSV export | Readable CSV with 21 columns and 16 records | Pass |
| Exploratory multi-stock comparison | 5 stocks and 250 matched targets displayed | Pass |
| Missing optimization validation | Expected warning displayed for NVDA | Pass |
| AAPL prediction | Optimized Logistic Regression output displayed | Pass |
| Low-confidence warning | Warning displayed near decision threshold | Pass |
| Chart history selection | Chart updated from six months to one month | Pass |
| Manual forecast-date selection | Not implemented; target session is automatic | Limitation |

The exported CSV contained 15 completed outcomes and one
unavailable outcome. Five-stock individual verification was
performed by the project owner; detailed per-stock outcomes
and automatic forecast-date verification remain to be confirmed.

These functional checks are separate from official profitability
evaluation and Androu's original Windows testing.

Final independent QA review remains pending.
