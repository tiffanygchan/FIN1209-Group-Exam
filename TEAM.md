# Team file

Team onboarding and roster documentation for review. The team leader approved the project idea, the responsibility split, and the definition of a backtest win. Nine members have confirmed their roles and GitHub handles; three member confirmations remain pending.

## Team

- **Team name** — FIN1209 Group 3
- **Repository link** — [tiffanygchan/FIN1209-Group-Exam](https://github.com/tiffanygchan/FIN1209-Group-Exam)
- **Project name** — QuantSight AI
- **Team size** — 12 members

## Members and roles

| Member | GitHub Username | Primary role | Secondary responsibility | Individual acceptance |
| --- | --- | --- | --- | --- |
| Tiffany Chan | [@tiffanygchan](https://github.com/tiffanygchan) | Project Leader and Lead Developer | Integration and release checks | Accepted |
| Jvnz Xzjien | Pending | Backtesting and Profitability Developer | Trading simulation and benchmark tests | Pending |
| Janelle Dela Cruz | [@delacruzjanelle05](https://github.com/delacruzjanelle05) | Data and Strategy Developer | Free-data verification, integrity checks, and API limits | Accepted |
| Toni Anne Iglesias | [@towniian](https://github.com/towniian) | GitHub and Technical Compliance | CI, access, and independent review coordination | Accepted |
| Chelsea E. Mejica | [@chelseamejica](https://github.com/chelseamejica) | Strategy Research | Sources and plain-language model rationale | Accepted |
| Francess Villanueva | [@francessvillanueva](https://github.com/francessvillanueva) | Technical Indicators Research | Indicator parameters, examples, and sources | Accepted |
| Androu | Pending | Application Testing | Reproducible reports and manual regression checks | Pending |
| Rico Niño Braga | [@Rico-74](https://github.com/Rico-74) | Results Documentation and Verification | Scorecard and independent arithmetic check | Accepted |
| Seannah Jude Borbon | [@borbonseannah-cyber](https://github.com/borbonseannah-cyber) | Team Documentation | Onboarding and checkpoint records | Accepted |
| Trisha Zafe | Pending | User Guide and Quality Assurance | Setup walkthrough and documentation checks | Pending |
| Cleon Rosh Holley | [@cleonholley31-dev](https://github.com/cleonholley31-dev) | Main Presenter and System Demonstration | Script and live demo | Accepted |
| Princess May C. Saluna | [@CessLunaa](https://github.com/CessLunaa) | Video Editor | Member clips, timing, and final export | Accepted |

See [ROLES.md](ROLES.md) for assignments and contribution evidence. Unverified GitHub handles and individual acceptances for Jvnz Xzjien, Androu, and Trisha Zafe remain pending member confirmation.

## Idea

- **One-sentence summary** — QuantSight AI forecasts whether five U.S. stocks will close higher in the next trading session and uses honest historical backtesting to evaluate whether a trading strategy based on those forecasts can outperform buy-and-hold over the same period.
- **What the program calls** — Up or Not Up for the next trading session. The existing project combines historical market data, technical indicators, market regime detection, Logistic Regression, and Random Forest.
- **What counts as a win** — The strategy must earn a positive net return after agreed trading costs and exceed the net buy-and-hold return over the same 21 completed U.S. trading sessions. Compare the same evaluation period and capital allocation using consistent applicable trading-cost assumptions. Freeze the rules before the official run and report the actual outcome.

Educational project, not financial advice. Profitability and predictive accuracy are not guaranteed.

## Data

- **Stocks tracked** — AAPL, MSFT, NVDA, AMZN, and TSLA. SPY is the market proxy.
- **Data source** — Alpaca Basic is the approved proposal, subject to confirming that the free tier supplies the historical SIP daily bars and stock split records required by the project.
- **Verification owner** — Janelle Dela Cruz will check free-tier access, session coverage, missing or duplicate bars, price and volume integrity, split handling, and API limits. Keep credentials private and preserve the existing data and model artifacts. If Basic cannot provide the required data, document the limitation and propose a free alternative for approval before switching.

## Current checkpoint

- **Last completed checkpoint** — The six onboarding topics have recorded answers. The [December 3 onboarding checkpoint](docs/checkpoints.md) is in progress while the remaining three members confirm their roles.
- **Next step** — Review the documentation PR proposal, collect the remaining three individual acceptances, and close [Issue #9](https://github.com/tiffanygchan/FIN1209-Group-Exam/issues/9) once all confirmations are recorded. Toni owns task assignment, the GitHub templates, and CI setup.

## Onboarding status

- [x] Repository link opens publicly without signing in.
- [x] Write access verified for the full roster. All 12 group members (owner + 11 collaborators) have accepted repository invitations.
- [x] Team and project named.
- [ ] Members and roles confirmed. The team leader approved the assignments. Nine individual acceptances recorded; three remain pending.
- [x] Idea chosen.
- [x] Backtest win definition decided.
- [ ] Complete stock and data-source choice. The stock list and SPY are confirmed. The Alpaca Basic proposal is approved subject to free-tier verification.
- [x] `TEAM.md`, `STRATEGY.md`, `ROLES.md`, and `RESULTS.md` drafted at the team repository root for review.
- [x] Official course docs copied to the local compliance branch for review.
- [x] Official agent skills copied to the local compliance branch for review.
- [ ] Official PR and issue templates and CI added to the team repository.
- [ ] README has the required disclaimer. The original initial commit predates this setup.
- [x] Branch protection verified on `main`. GitHub requires one approving review with enforcement for administrators. Force pushes and branch deletion are disabled.
- [ ] Task board set up.
- [x] First team pull request opened. [Historical PR #1](https://github.com/tiffanygchan/FIN1209-Group-Exam/pull/1) merged with zero recorded reviews. The first reviewed compliance PR is pending.

Each team member contributes under their own account where applicable. Every future PR requires recorded approval from a teammate who did not author the change.
