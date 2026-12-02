# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** none  Gate: Exhausted (per_run fix-cycle limit 20, reached at F-30)
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / 54e84e4
- **Trigger:** terminal state not Success
- **Mode:** lightweight

## What happened
Three runs were needed. The first built tasks 1 to 12 and stopped on a malformed acceptance bullet in Task 12. The second stopped in four minutes because restarted lanes got worktrees cut from `master`. The third finished all 15 tasks and passed the Checkpoint, then ran out of its 20 fix attempts before the Domain review could fix any of its seven major Findings; five later Stages never ran.

## What broke down
- Two acceptance bullets in the plan were wrong for the checker: one held two commands, and one asserted a state that a later task reverses, so it could not re-verify on a restart.
- Parallel-lane worktrees start from `master`. A fresh run relies on each worker moving itself to the run branch; on a restart one worker stopped and one redid finished work.
- The per-run fix budget was spent in the Milestone reviews of a 15-task, three-milestone plan (14 Findings fixed and verified), leaving none for the Domain review.
- Two of the seven open Findings are requirement conflicts, not code defects: the size check fails on requests (F-28) and the plan forbids the only remedies; the npath > 200 rule saturates on TypeScript (F-24) while the PRD keeps the thresholds as written.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `plan-template` | add-rubric-rule | One command per acceptance bullet, and no bullet may assert a state a later task reverses |
| 2 | `execute-plan-skill` | improve-prompt | The implementer prompt should tell a lane to move its worktree to the run branch before the trailer search |
| 3 | `claude-md/commands` | tune-threshold | Raise `fix_cycle_limit.per_run` above 20 for plans with three milestones, or run one milestone per plan |
| 4 | `aers-readiness` | add-rubric-rule | A success check must name a remedy that can change its outcome; ranking here ignores weights and ceilings |
