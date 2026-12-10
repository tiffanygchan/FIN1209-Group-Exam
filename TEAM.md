# Team file

Onboarding and team documentation for QuantSight AI. The project leader approved the project idea, responsibility split, and definition of a backtest win. This record preserves the full team roster and distinguishes verified contributions, recorded role acceptances, and outstanding confirmations.

## Team

- **Team name** — FIN1209 Group 3
- **Repository link** — [tiffanygchan/FIN1209-Group-Exam](https://github.com/tiffanygchan/FIN1209-Group-Exam)
- **Project name** — QuantSight AI
- **Team size** — 12 members

## Members and roles

| Member | GitHub | Primary role | Secondary responsibility | Individual acceptance |
| --- | --- | --- | --- | --- |
| Tiffany Chan | [@tiffanygchan](https://github.com/tiffanygchan) | Project Leader and Lead Developer | Integration and release checks | Leader approved the assignments; individual acceptance not separately recorded |
| Jvnz Xzjien Baleda | [@jvnzbaleda124-vinzi](https://github.com/jvnzbaleda124-vinzi) | Backtesting and Profitability Developer | Trading simulation and benchmark tests | Accepted |
| Janelle Dela Cruz | [@delacruzjanelle05](https://github.com/delacruzjanelle05) | Data and Strategy Developer | Free-data verification, integrity checks, and API limits | Pending documented confirmation |
| Toni Anne Iglesias | [@towniian](https://github.com/towniian) | GitHub and Technical Compliance | CI, access, and independent review coordination | Accepted (December 10, 2026) |
| Chelsea Mejica | [@chelseamejica](https://github.com/chelseamejica) | Strategy Research | Sources and plain-language model rationale | Pending documented confirmation |
| Francess Villanueva | [@francessvillanueva](https://github.com/francessvillanueva) | Technical Indicators Research | Indicator parameters, examples, and sources | Pending documented confirmation |
| Androu Joesep Agtarap | [@androuagtarap09](https://github.com/androuagtarap09) | Application Testing | Reproducible reports and manual regression checks | Accepted |
| Rico Niño Braga | [@Rico-74](https://github.com/Rico-74) | Results Documentation and Verification | Scorecard and independent arithmetic check | Pending documented confirmation |
| Seannah Jude Borbon | [@borbonseannah-cyber](https://github.com/borbonseannah-cyber) | Team Documentation | Onboarding and checkpoint records | Pending documented confirmation |
| Trisha Zafe | [@trishaann16](https://github.com/trishaann16) | User Guide and Quality Assurance | Setup walkthrough and documentation checks | Accepted |
| Cleon Rosh Holley | [@cleonholley31-dev](https://github.com/cleonholley31-dev) | Main Presenter and System Demonstration | Script and live demo | Pending documented confirmation |
| Princess May | [@CessLunaa](https://github.com/CessLunaa) | Video Editor | Member clips, timing, and final export | Pending documented confirmation |

The accepted statuses of JVNZ and Androu are from Seannah's recorded updates in [PR #28](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/28). Trisha's GitHub username is confirmed by her authorship of [PR #25](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/25); her role acceptance was confirmed on December 10, 2026. A recorded contribution does not automatically establish individual role acceptance or full repository access. Toni formally accepted her assigned role via Microsoft Teams on December 10, 2026, at 10:40 PM Manila time. Her final technical compliance sign-off remains pending. Other pending entries indicate missing confirmation in this record, not refusal or absence of contribution.

See [ROLES.md](ROLES.md) for assignments and contribution evidence.

## Idea

- **One-sentence summary** — QuantSight AI forecasts whether five U.S. stocks will close higher in the next trading session and uses honest historical backtesting to evaluate whether a trading strategy based on those forecasts can outperform buy-and-hold over the same period.
- **What the program calls** — Up or Not Up for the next trading session. The existing project combines historical market data, technical indicators, market regime detection, Logistic Regression, and Random Forest.
- **What counts as a win** — The strategy must earn a positive net return after agreed trading costs and exceed the net buy-and-hold return over the same 21 completed U.S. trading sessions. Compare the same evaluation period and capital allocation using consistent applicable trading-cost assumptions. Freeze the rules before the official run and report the actual outcome.

Educational project, not financial advice. Profitability and predictive accuracy are not guaranteed.

## Data

- **Stocks tracked** — AAPL, MSFT, NVDA, AMZN, and TSLA. SPY is the market proxy.
- **Data-source choice** — Alpaca is the approved data provider. The existing reference dataset uses cached Alpaca SIP daily bars. Alpaca Basic was the approved free-data proposal, subject to feed permissions and the verified access limitations.
- **Data-source verification documentation** — [PR #16](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/16) has been merged. This is a completed documentation milestone for data-source verification; it does not independently certify unrestricted SIP access on a free account, a newly refreshed snapshot, or the official evaluation inputs.
- **Reference snapshot** — The project README documents the original SIP snapshot through December 1, 2026, with 2,744 sessions per stock and SPY and no missing sessions. Preserve that reference unchanged. The December 7 working cache used in the dashboard smoke test is separate and must not be substituted for the original evaluation record without documented authorization and validation.
- **Verification owner** — Janelle Dela Cruz owns free-tier access, session coverage, missing or duplicate bars, price and volume integrity, split handling, API limits, and authorized snapshot provenance. Keep credentials private and preserve the existing data and model artifacts. Confirm feed availability before any new data acquisition; document limitations and obtain approval before switching providers.
- **Official evaluation validation** — Pending. The final frozen dataset, ticker-specific model artifacts, pre-evaluation cutoffs, prediction records, and profitability run require separate validation and approval. Historical reconstruction must not be represented as genuine pre-open live forecasts. No official profitability result is asserted in this record.

## Current checkpoint

**Updated: December 10, 2026**

- The six onboarding topics have recorded answers; see the [December 3 onboarding checkpoint](docs/checkpoints.md).
- The project owner verified all 12 GitHub accounts and repository access on December 10, 2026. Individual role acceptances remain recorded separately where evidence is available. The full roster and responsibility split are preserved.
- [PR #16](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/16) has merged, addressing the data-source verification documentation milestone.
- [PR #30](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/30), Application Testing, has merged. The project leader ran the automated test suite on main commit `40413ff` on December 10: 126 tests passed using the existing Python environment. Docker build, container health endpoint, and the AAPL Overview with the December 7 working cache were also verified.
- [PR #25](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/25), User Guide, includes the revised guide and 14 screenshot references, and has been merged into main. Any outstanding independent walkthrough verification remains pending. Trisha's original contributions are retained; the project leader assisted with the remaining technical revisions.
- [PR #28](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/28), Team Documentation, is being finalized. Check outstanding member confirmations before marking onboarding complete.
- **Next step** — Repository access and GitHub usernames have been verified for all 12 members. Confirm remaining individual role acceptances and complete outstanding documentation reviews. Toni owns task assignment, GitHub templates, CI, and technical compliance. Official evaluation and independent results verification remain separate tasks under the relevant issues.

## Onboarding status

- [x] Repository link opens publicly without signing in (recorded in the original onboarding checkpoint).
- [x] Repository access verified by the owner on December 10, 2026: one owner and 11 active collaborators. All 12 GitHub accounts reconciled with the team roster.
- [x] Team and project named.
- [ ] Members and roles confirmed individually. The leader approved the responsibility split; JVNZ, Androu, Trisha, and Toni have recorded acceptances, and remaining explicit confirmations are pending in this record.
- [x] Idea chosen.
- [x] Backtest win definition decided.
- [x] Stock universe and data provider chosen. Data-source verification documentation merged in PR #16; new-session availability, free-tier feed limitations, frozen inputs and official evaluation validation remain separate checks.
- [x] `TEAM.md`, `STRATEGY.md`, `ROLES.md`, and `RESULTS.md` drafted at the team repository root for review.
- [x] Official course docs copied to the local compliance branch for review (recorded in the original onboarding checkpoint).
- [x] Official agent skills copied to the local compliance branch for review (recorded in the original onboarding checkpoint).
- [x] PR and issue templates and CI workflow are present in the repository. GitHub Actions passed on the reviewed PR #28 revision.
- [ ] Final template, CI, and repository compliance sign-off by Toni remains pending.
- [x] Required academic-use disclaimer and user guide link added through PR #33. The project owner verified 126 passing tests and the Docker runtime disclaimer. Independent approval and CI checks passed, and PR #33 was merged into main on December 10, 2026 (merge commit 2dc2b9d).
- [x] Branch protection verified on `main`. GitHub requires one approving review with enforcement for administrators. Force pushes and branch deletion are disabled (recorded in the original onboarding checkpoint; current PR #25 also shows approval is required).
- [x] GitHub task board and assigned issues have been established and inspected by the project owner.
- [ ] Final reconciliation of all member assignments, issue links, and task completion statuses remains pending.
- [x] First team pull request opened. [Historical PR #1](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/1) merged with zero recorded reviews; subsequent PRs including #16 and #30 have merged. Independent review remains required where applicable.

Each team member contributes under their own account where applicable. Every future PR requires recorded approval from a teammate who did not author the change. [Issue #9](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/9) should remain open until its acceptance criteria have been verified.
