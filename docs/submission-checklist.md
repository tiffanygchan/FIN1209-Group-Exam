# Submission checklist

Run through this before you submit. Your agent's submission-check skill (`.agents/skills/submission-check/SKILL.md`) runs through the same list automatically.

## Repository

- [ ] Repository is public.
- [ ] `TEAM.md`, `STRATEGY.md`, `ROLES.md`, `RESULTS.md` are all filled in, not left as templates.
- [ ] The sample strategy (`toolbox/strategy_example.py`, if used) has been replaced. Submitting it unchanged earns no strategy points.
- [ ] Every strategy rule is documented with rationale, source, and parameters.
- [ ] The backtest has no look-ahead leakage, uses trading days only, has a train/test or walk-forward split, and compares against a buy-and-hold baseline.
- [ ] Results are reported with win rate/accuracy, sample size, exact dates, and the baseline.
- [ ] Sample size is at least 30, or a smaller sample size is explained.
- [ ] Branch protection is on for `main` (required pull request review, no direct pushes).
- [ ] Every merged change went through a reviewed pull request.
- [ ] Commit messages follow the convention in `docs/workflow.md`.
- [ ] `ROLES.md` matches who actually did what in the commit and pull request history.
- [ ] "Educational project, not financial advice" is visible in the README and in the app, if there is one.
- [ ] No secrets or `.env` values committed.

## Video

- [ ] At or under 5 minutes.
- [ ] Ends with a live demo, then the results.
- [ ] Results slide shows win rate/accuracy, sample size, dates, and the baseline, clearly.
- [ ] Every member is visibly contributing somewhere in the video.
- [ ] The strategy and its rationale are explained in plain language.

## Final check

- [ ] Both rubrics (`docs/rubric-repo.md`, `docs/rubric-video.md`) have been read against the actual repo and video, not assumed.
