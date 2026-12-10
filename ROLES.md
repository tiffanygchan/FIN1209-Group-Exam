# Roles

FIN1209 Group 3 has 12 members. The team leader approved these assignments. Individual role acceptance remains pending until each member confirms it. The internal schedule below uses Manila time. Initial individual deliverables are due December 7. The [December 5 data and first-prediction checkpoint](docs/checkpoints.md) still applies.

## Members and roles

**Contribution checkpoint: December 10, 2026**

| Member | Role(s) | Individual acceptance | Verified contributions and remaining work |
| --- | --- | --- | --- |
| Tiffany Chan | Project Leader and Lead Developer | Leader approved assignments | Built the forecasting dashboard and Docker deployment (PR #1); integrated team contributions, resolved Docker cache access (PR #27), performed regression and functional testing, and submitted integration and QA updates (PRs #31 and #32). Official evaluation and release verification pending. |
| Jvnz Xzjien Baleda | Backtesting and Profitability Developer | Accepted | Developed the backtesting calculation plan, hand-calculated example, synthetic dry run, profitability implementation, and evaluation runner (PR #29). Official evaluation pending. |
| Janelle Dela Cruz | Data and Strategy Developer | Pending documented confirmation | Documented Alpaca data access, strategy verification, and dataset scope (PR #16). Updated frozen dataset and evaluation artifacts pending. |
| Toni Anne Iglesias | GitHub and Technical Compliance | Pending documented confirmation | Added GitHub templates and CI workflow (355503b), conducted local technical testing, and reviewed team PRs. Final compliance report and outstanding reviews pending. |
| Chelsea Mejica | Strategy Research | Pending documented confirmation | Submitted and revised strategy research and model rationale for Issue #5 (3d4eb9d, a9eb244). |
| Francess Villanueva | Technical Indicators Research | Pending documented confirmation | Documented indicator windows, regime rules, examples, and references (PR #15). Remaining technical confirmations pending. |
| Androu Joesep Agtarap | Application Testing | Accepted | Submitted application testing report (PR #18) and integration testing updates (PR #30). Final QA verification pending. |
| Rico Niño Braga | Results Documentation and Verification | Pending documented confirmation | Prepared the results scorecard (7841d45) and subsequent documentation revisions. Independent reconciliation of official results pending. |
| Seannah Jude Borbon | Team Documentation | Pending documented confirmation | Submitted team roster and onboarding documentation (PR #28), with additional revisions assisted by the project leader. Independent review pending. |
| Trisha Zafe | User Guide and Quality Assurance | Accepted | Authored the user guide (PR #25), with additional technical revisions assisted by the project leader. Guide merged; final walkthrough limitations remain documented. |
| Cleon Rosh Holley | Main Presenter and System Demonstration | Pending documented confirmation | Submitted presentation script (fbfe316). Final live demonstration and verified results recording pending. |
| Princess May Saluna | Video Editor | Pending documented confirmation | Submitted video clip list and editing outline (PR #24). Final editing, verified results integration, and export pending. |

Repository access has been verified for all 12 members by the repository owner. All 12 members have attributable non-merge commits across the fetched Git references. Commit authorship, pull request reviews, and individual role acceptance are distinct forms of evidence.

Pending confirmations do not indicate an absence of contribution. Official profitability results and final video completion must not be marked complete without supporting evidence.

## Deliverables and review

| Member | Deliverable and completion criteria | Dependencies and target date | Evidence and proposed reviewer |
| --- | --- | --- | --- |
| Tiffany Chan | Connect the official evaluation to the existing forecasting code. Check that the dashboard still runs, the app disclaimer is visible, and the test suite and smoke checks pass. | Integration plan Dec 7. Integrate with Jvnz Dec 8, fix issues Dec 9, and verify the demo build Dec 10. | Integration PR and test output. Toni. |
| Jvnz Xzjien | Implement the approved strategy simulation and same-period buy-and-hold benchmark. Check fill timing and show a hand-calculated return example. | Verified data timing and agreed costs and execution rules. Plan and worked example Dec 7, dry run Dec 8, and support the authorized official run targeted for Dec 11. | Backtest PR, tests, and dry-run output. Tiffany. |
| Janelle Dela Cruz | Verify Alpaca Basic bars and splits, check completeness and integrity, and record API limits. Complete the strategy card with exact settings and sources. | Data check and first-prediction support Dec 5. Research notes Dec 6, strategy draft Dec 7, and freeze review Dec 9. | Redacted provider check, strategy PR, and frozen configuration reference. Jvnz. |
| Toni Anne Iglesias | Assign issues, add templates and CI, check roster access, and verify review and protection settings. | Issue board and setup draft Dec 7 after approval. CI Dec 8, fixes Dec 9, and final verification Dec 12. | Setup PR, CI link, and dated settings evidence. Tiffany. |
| Chelsea Mejica | Write a one-page explanation of the prediction, model choices, and the difference between accuracy and profit. Include credible sources. | Janelle confirms the model names. Share findings Dec 6, complete the note Dec 7, and address feedback Dec 9. | Research note PR. Janelle. |
| Francess Villanueva | For each indicator or regime input, list its purpose, exact window or threshold, plain-language example, and source. Flag settings that need checking. | Janelle supplies the feature list. Working table Dec 6, complete table Dec 7, and corrections Dec 9. | Indicator table PR. Janelle. |
| Androu | Test all five tickers, forecast dates, a custom backtest range, and CSV download. Record pass or fail and report defects with reproducible steps. | Use the available build for the checklist and first pass Dec 7. Recheck Tiffany's integrated build Dec 9. | Test checklist PR and bug issues if needed. Toni. |
| Rico Niño Braga | Prepare the scorecard and reconcile the official dates, call counts, accuracy, strategy return, and benchmark return against the run output. | Draft and checklist Dec 7. Practice on Jvnz's dry run Dec 9. Verify the official output targeted for Dec 11 when available. | Results PR and reconciliation note. Toni. |
| Seannah Jude Borbon | Update `TEAM.md` with confirmed roles, issue links, and checkpoint evidence. | Collect member replies from Dec 3. Draft Dec 7, reconcile the roster and links Dec 9, and run the final check Dec 12. | Team file PR and linked issues. Tiffany. |
| Trisha Zafe | Write and follow a quick-start guide covering installation, free data setup, launching the app, stale or missing data, and the disclaimer. | Janelle's verified setup and Tiffany's launch instructions. Draft Dec 7, walkthrough and fixes Dec 9, and final check Dec 10. | README PR and walkthrough checklist. Androu. |
| Cleon Rosh Holley | Write the script, rehearse the live demo, and show the verified results after the demo. Include a specific contribution from every member. | Script and checklist Dec 7, rehearsal Dec 10, and recording targeted for Dec 11 after Rico verifies the results. | Script and checklist PR, plus approved recording link. Trisha. |
| Princess May | Edit member clips, the live demo, and the verified results. Check audio, legibility, link access, and a final runtime of 5:00 or less. | Clip list and edit outline Dec 7, rough cut Dec 10, and final export targeted for Dec 11 after Cleon's results segment. | Edit-log PR, timecoded contributions, and approved viewer link. Cleon. |

Each member uses their own account for work they complete. Link commits, PRs, issues, test reports, scripts, and edit logs as applicable. For future PRs, record an independent teammate's approval before merge. If the proposed reviewer helped author the change, assign another reviewer.
