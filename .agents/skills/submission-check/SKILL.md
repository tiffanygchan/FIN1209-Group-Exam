---
name: submission-check
description: Review a FIN1209 team's repository and video plan against both grading rubrics and list what is missing. Use this when a team asks to check their submission, review their repo before submitting, or asks if they are ready to submit.
user-invocable: true
metadata:
  short-description: Check a FIN1209 team's repo and video against both rubrics.
---

# Submission check

Use this skill when a team wants to know if their repository and video are ready to submit, or wants a review before submission.

## Steps

1. Read `docs/rubric-repo.md` and `docs/rubric-video.md`.
2. Read `docs/submission-checklist.md` and work through every item against the team's actual repository (and their description of their video, if it is not finished yet).
3. Check specifically for these common gaps:
   - `strategy_example.py` left unchanged. Check the file for the marker comment `SAMPLE_STRATEGY_UNCHANGED_MARKER = True` and check whether `SHORT_WINDOW`, `LONG_WINDOW`, and the `predict()` logic in it still match the original 20/50 moving-average sample exactly. If so, say plainly that the sample strategy was submitted unchanged and this earns no strategy points.
   - `STRATEGY.md`, `TEAM.md`, `ROLES.md`, `RESULTS.md` still containing template placeholder text instead of real answers.
   - A results file with no sample size, no date range, or no baseline comparison.
   - A sample size below 30 with no explanation given.
   - Branch protection not set on `main` (check with `gh api repos/<owner>/<repo>/branches/main/protection`, if this fails with a 404 the branch has no protection).
   - Any merged commit that looks like a direct push to `main` rather than coming through a reviewed pull request.
   - The "educational project, not financial advice" line missing from the README or the app.
4. For the video, if it exists, check: at or under 5 minutes, ends with a live demo then results, results shown with sample size and baseline, every member visible.
5. Report back in plain language: what passes, and a clear list of what is missing or needs fixing, grouped by repository and video. Do not just say "looks good", list the actual checklist items you verified.

## Tone

Be direct and specific. A team about to submit needs a clear list of gaps, not a vague summary.
