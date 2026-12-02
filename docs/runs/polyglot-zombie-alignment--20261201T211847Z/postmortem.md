# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** none  Gate: Approval required (Task 2 acceptance check)
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / 751374f
- **Trigger:** terminal state not Success
- **Mode:** lightweight

## What happened
The plan text changed when F-3, F-7 and F-15 were accepted, so the run checked every task again instead of reusing Implementation. Task 1 passed. Task 2's acceptance check `ls docs/decisions/ADR-0*.md | wc -l` expects 10 and now prints 11, because review fix cc59953 (F-21 of an earlier run) added ADR-011. The task agent changed nothing and raised the mismatch as an ambiguity. The run stopped in Implementation after 5 minutes; no review Stage ran and no Finding was raised.

## What broke down
- A review fix added a file that an earlier task's acceptance check counts. The fix was verified against its own Finding, and no later run executed Task 2's checks again until the plan text changed.
- Adding lines to the plan's Expected Findings section changed the plan hash, which sent all 15 tasks back through verification although no task body changed.
- Task 2's check counts files with an exact number, so any later decision record breaks it.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `execute-plan-skill` | add-gate | Before launch on a new run after a frozen one, run every task's acceptance commands at HEAD and report a failing one, so a stale check is found in preflight |
| 2 | `execute-plan-skill` | tighten-gate | After a review fix is committed, run the acceptance checks of every task whose write scope or checked paths the fix touches |
| 3 | `plan-template` | add-rubric-rule | An acceptance check must not assert an exact count of files in a folder that later work may add to; name the files or assert a minimum |
