# Workflow: branches, commits, pull requests, branch protection

All work in your team's repository goes through a pull request with at least one review before merge. No direct pushes to `main`.

## Branch naming

`<role-or-initials>/<short-topic>`, for example:
- `data/loader-cache`
- `backtest/walk-forward-split`
- `frontend/results-page`

Keep it short and lowercase, with hyphens between words.

## Commit conventions

`<type>: <short summary>`, where type is one of:
- `feat` - a new capability
- `fix` - a bug fix
- `docs` - documentation only
- `test` - tests only
- `refactor` - restructuring without changing behavior
- `chore` - setup, config, dependencies

Example: `feat: add walk-forward split to backtest script`

Keep the summary under about 72 characters. Add detail in the commit body if needed.

## Pull requests

- Open a pull request for every change, however small.
- Fill in the pull request template (copied from this pack's `.github/`).
- At least one other team member reviews and approves before merge.
- The PR reviewer/QA role is responsible for making sure every PR gets a review, not just for reviewing their own assigned PRs.

## Review checklist

Before approving a pull request, check:
- [ ] The change does what the PR description says.
- [ ] No look-ahead leakage introduced in any data or backtest code.
- [ ] Tests still pass (`pytest` if the toolbox tests are in use).
- [ ] No secrets, API keys, or `.env` values committed.
- [ ] Documentation updated if behavior changed.

## Branch protection through `gh`

Set this up once your team repository exists, so nobody can push straight to `main` by accident:

```
gh api -X PUT repos/<owner>/<repo>/branches/main/protection \
  -H "Accept: application/vnd.github+json" \
  --input - <<'JSON'
{
  "required_status_checks": null,
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1
  },
  "restrictions": null
}
JSON
```

Replace `<owner>/<repo>` with your team's own repository. This requires at least one approving review on every pull request before it can merge into `main`, and blocks direct pushes to `main`, including for repository admins.

Check it took effect:

```
gh api repos/<owner>/<repo>/branches/main/protection
```

## Task board

Use GitHub Issues for individual tasks, and a GitHub Project (board view) to track them across columns such as To do, In progress, In review, Done. Link issues to the pull requests that close them (`Closes #<issue-number>` in the PR description).

- Before the first project command, check the sign-in: `gh auth status`. If the token scopes do not list `project`, a team member runs `gh auth refresh -s project` themselves (it opens a browser sign-in; the agent does not do this for them).
- Create the board: `gh project create --owner <owner> --title "<project name> tasks"` (use `@me` as the owner for a personal account). Note the project number it prints.
- Link it to the team repository: `gh project link <number> --owner <owner> --repo <owner>/<repo>`.
- One issue per task, assigned to the member who owns it: `gh issue create --repo <owner>/<repo> --title "<task>" --body "<what done looks like>" --assignee <username>`.
- Put each issue on the board: `gh project item-add <number> --owner <owner> --url <issue link>`.
- If the team cannot add the `project` permission, GitHub Issues alone are an acceptable task board: one issue per task, assigned, closed by the pull request that finishes it. Say so in `TEAM.md`.
