---
name: where-are-we
description: Tell a FIN1209 team member their team's current checkpoint and next step, by reading their team file. Use this when a team member asks "where are we", "what's next", or a similar status question about their project.
user-invocable: true
metadata:
  short-description: Give a FIN1209 team their current status and next step.
---

# Where are we

Use this skill any time a team member asks for a status check: "where are we", "what's next", "what do I need to do", or similar.

## Steps

1. Read the team's `TEAM.md`. Once the team has adopted the pack, it lives at the root of their repository (not inside a `starter/` subfolder). Before adoption, it is `starter/TEAM.md` inside this pack.
2. Read the "Onboarding status" checklist and the "Current checkpoint" section.
3. Compare against `docs/checkpoints.md` (the checkpoint schedule, 3 December to 12 December 2026) to find which checkpoint the team should be at or near, by date.
4. Report, in plain language:
   - The last completed checkpoint.
   - Whether the team is on schedule, ahead, or behind, based on today's date versus the checkpoint dates.
   - The single next step to take.

## If the team file is incomplete or missing

If `TEAM.md` does not exist yet, or its onboarding checklist is not finished, say so plainly and suggest running the onboarding skill (or `START_HERE.md` if skills are not available) instead.

## Keep it short

This is a quick status check, not a full review. One short answer: last checkpoint, on-track or not, next step. Use the submission-check skill instead if the team wants a full review against the rubrics.
