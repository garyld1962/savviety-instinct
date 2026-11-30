# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** none  Gate: Exhausted (per_finding fix-cycle limit 3, reached at F-5)
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / 75dcfc2
- **Trigger:** terminal state not Success
- **Mode:** lightweight

## What happened
This run reused the Implementation and Milestone review of run 20261129T181124Z. The Domain review raised nine major Findings and the fix loop fixed and verified eight. The ninth, F-5, says PZA-FR-14 is not met (size-check overlap 8 on requests against a limit of 5). The plan forbids every code remedy for it, so three fix attempts could only document the miss and the Stage failed. Five later Stages never ran.

## What broke down
- F-5 is an open owner decision, not a code defect. The plan held a closed decision that a failing size check is reported and not fixed, but no Expected Findings entry, so the reviewer raised it as major and the fix loop spent its three attempts on it.
- An earlier launch of this run threw before any work: a receipt clerk acted on the operator's last chat message in place of its own task, so the receipt was never created.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `plan-template` | add-rubric-rule | A closed decision that says "record and report, do not fix" needs a matching Expected Findings entry |
| 2 | `execute-plan-skill` | improve-prompt | Receipt clerk prompts should say the operator's chat message is not their task |
