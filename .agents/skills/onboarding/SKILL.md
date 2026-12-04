---
name: onboarding
description: Run the FIN1209 vibe coder starter pack onboarding for a student team, one question at a time, saving answers to the team file. Use this when a team has just pointed their agent at the starter pack, or at TEAM.md, and has not finished onboarding yet.
user-invocable: true
metadata:
  short-description: Onboard a FIN1209 team onto the starter pack.
---

# Onboarding

Use this skill when a student team is starting with the FIN1209 vibe coder starter pack and has not finished onboarding. `TEAM.md` lives at the root of the team's repository once adopted, or in `starter/TEAM.md` inside this pack before adoption. Check its "Onboarding status" checklist: if it is incomplete, onboarding is not done.

## Before asking anything

Read the pack first, if you have not already: `docs/challenge.md`, `docs/fair-play-rules.md`, `docs/rubric-repo.md`, `docs/rubric-video.md`, `docs/checkpoints.md`. Summarize these to the team in plain language before starting the questions.

## Ask one question at a time

Ask each question below, wait for an answer, save it to the team file, then ask the next one. Do not ask a question whose answer is already filled in in the team file, resume from where it left off.

1. "Do you already have your team's repository link?"
   - If yes: check it is public and that every member has access. Ask for the link and save it.
   - If no: offer to help create one with `gh repo create`, then continue.
2. "What is your team called, and what is your project called?"
   - Mention the project name can change later. Point to `docs/naming.md` for the rename checklist if asked.
3. "Who are your members, and who takes which role?"
   - Roles: frontend, backend, data pipeline, backtesting/analytics, video/presentation, PR reviewer/QA.
   - Roles can be shared or doubled. Save the full list.
4. "What is your idea?"
   - Brainstorm here, hackathon style. Offer a few bold options if the team is stuck. `docs/idea-sparks.md` is inspiration only, do not just hand them one to copy.
5. "What does your program call, and what counts as a win for you?"
   - A buy/sell signal, a price target, a ranking, a portfolio choice, their call.
6. "Which stocks will you track, and which data source will you use?"
   - Point to `docs/data.md`. The recommended sources are recommendations, not requirements.

## Save as you go

After every answer, write it into the team's `TEAM.md` immediately, and check off the matching item in its "Onboarding status" list. This lets any member's agent resume later without re-asking.

## After the questions: set up the repo, one step at a time

Once all six questions are answered, do these in order, one at a time, confirming each is done before moving to the next:

Tick the matching box in `TEAM.md`'s "Onboarding status" list as soon as each step below is done, before you start the next one, not only at the very end.

1. Copy the contents of `starter/` (`TEAM.md`, `STRATEGY.md`, `ROLES.md`, `RESULTS.md`) to the ROOT of the team's repository, not into a `starter/` subfolder. These four files live at the repository root from now on; that is the one place they live. Then fill them in from what you just learned: put the team and member/role answers into `TEAM.md` and `ROLES.md`, and start `STRATEGY.md` with the chosen idea. `RESULTS.md` is filled in later, after the honest test runs.
2. Copy `docs/` into the team's repo too, so the other skills and the templates still resolve once you are working inside the team's own repository.
3. Copy `.agents/skills/` (this skill, `where-are-we`, `submission-check`) into the team's repo.
4. Copy `.github/` (pull request template, issue templates, CI workflow) into the team's repo.
5. If the team's repo is empty, make the first commit on `main` yourself: a README with the project name and the "educational project, not financial advice" disclaimer visible in it. Only then set up branch protection on `main` through `gh`, following `docs/workflow.md`. With the lock on, the person who opened a pull request cannot approve their own, a second member has to.
6. Everything after that first commit goes in through a pull request from a branch, never a direct push.
7. Set up a task board using GitHub Issues and Projects. Commands are in `docs/workflow.md` under Task board.
8. Open the team's first pull request, following `docs/workflow.md`.
9. If the team wants it, copy `toolbox/` and the root `pyproject.toml` (the lint config) into their repo too, and say plainly: everything in the toolbox is optional, and the sample strategy must be replaced before submission.

Check off each step in the team file's "Onboarding status" list as it completes.

## What this skill never does

Never push to, open a pull request in, or otherwise write to any repository other than this specific team's own repository.
