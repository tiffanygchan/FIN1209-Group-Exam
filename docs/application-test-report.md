\# QuantSight AI – Application Testing Report



\*\*Tester:\*\* Androu  

\*\*Role:\*\* Application Testing  

\*\*Assigned Issue:\*\* \[Issue #7 – Application Testing: Dashboard Functionality and Bug Reporting](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/7)  

\*\*Testing Date:\*\* December 7, 2026  

\*\*Operating System:\*\* Windows  

\*\*Application:\*\* QuantSight AI  

\*\*Local Address:\*\* http://127.0.0.1:8501



\## 1. Objective



The purpose of this testing activity was to verify the local application setup, run automated tests, inspect the dashboard's functionality, and document any issues or limitations encountered during testing.



\## 2. Local Environment Setup



The local development environment was successfully prepared.



| Task | Result |

|---|---|

| Python environment | Successful |

| uv installation | Successful |

| Project dependencies (`uv sync --locked --python 3.12`) | Successful |

| Automated test execution | Successful |

| Streamlit application launch | Successful |



The application was launched locally using:



`.\\.venv\\Scripts\\python.exe -m streamlit run app.py`



The application became accessible at `http://127.0.0.1:8501`.



\## 3. Automated Testing Results



The project's automated test suite was executed using:



`.\\.venv\\Scripts\\python.exe -m pytest -q`



\*\*Result: 64 passed in 89.02 seconds.\*\*



No automated test failures were reported.



\## 4. Stock Ticker Testing



The five required stock tickers were selected and inspected through the Overview page.



| Stock | Overview Result |

|---|---|

| AAPL | Blocked – Blank dashboard content |

| MSFT | Blocked – Blank dashboard content |

| NVDA | Blocked – Blank dashboard content |

| AMZN | Blocked – Blank dashboard content |

| TSLA | Blocked – Blank dashboard content |



The dashboard displayed the following warning:



`No local Alpaca cache was found. Use the project's setup\_alpaca.sh to populate it.`



The expected stock information and dashboard outputs were not displayed.



\## 5. Dashboard View Testing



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



\## 6. Additional Observations



\### 6.1 Missing Local Alpaca Cache



The application displayed a warning indicating that no local Alpaca cache was found.



The README explains that the approved `.quantsight/` snapshot should be preserved for the verified demonstration.



After inspecting the project directory, the `.quantsight/` folder was not present.



The issue was communicated to Toni. Toni confirmed that the original approved snapshot would remain on their device because of Alpaca SIP market data redistribution restrictions.



Toni instructed that testing should proceed by documenting the successful local setup, automated test results, and missing cache as a testing limitation. Dataset regeneration was not required.



No attempt was made to regenerate the dataset or run `setup\_alpaca.sh`.



\### 6.2 Browser Console Observation



While inspecting the TSLA Predictive Analytics page, the browser console displayed the following messages:



\- WebSocket connection failed because the page entered Back-Forward Cache.

\- Streamlit client reported `WebSocket onerror`.

\- Browser performance warning: error handler took 166ms.

\- Browser performance warning: forced reflow took 30ms.



These messages were recorded for further investigation. The WebSocket error may be related to browser page caching and has not been confirmed as the cause of the blank dashboard.



\### 6.3 Screenshot Evidence



One screenshot was captured:



\- `TSLA\_Overview\_Blank.png` – Shows the blank Overview page for TSLA.



\## 7. Tests Not Verified



The following requirements could not be fully tested because the dashboard's data-dependent content was unavailable:



| Test | Status | Reason |

|---|---|---|

| Prediction target and input cutoff dates | Not Verified | Prediction output unavailable |

| Custom historical backtest date range | Not Verified | Backtesting controls unavailable |

| Invalid date range handling | Not Verified | Date controls unavailable |

| CSV download and exported columns | Not Verified | Export option was not visible |

| Prediction results for all five stocks | Not Verified | Local market data cache unavailable |



These tests were not marked as failures because the required functionality could not be properly evaluated.



\## 8. Overall Assessment



The local development environment was successfully configured, and all 64 automated tests passed.



The application launched successfully, and the Methodology and Limitations page displayed its content.



However, the data-dependent dashboard views remained blank because the approved local Alpaca cache was unavailable.



Following Toni's instructions, no dataset regeneration or API credential setup was attempted.



Further functional verification of predictions, backtesting, date selection, and CSV export remains pending access to the approved demonstration environment.



\## 9. Conclusion



The initial application testing activity confirmed that the project can be installed and launched locally and that its automated test suite passes.



The missing local market data cache prevented complete verification of the dashboard's data-dependent functionality. This limitation was communicated to Toni and documented in this report.



\*\*Testing Status:\*\* Initial testing completed with documented limitations.





