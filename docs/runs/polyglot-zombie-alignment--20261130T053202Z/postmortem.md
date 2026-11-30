# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** none  Gate: Exhausted (per_finding fix-cycle limit 3, reached at F-24)
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / fd9c823 plus later fix commits
- **Trigger:** terminal state not Success
- **Mode:** lightweight

## What happened
With the size-check miss accepted, the Domain review passed for the first time. The Adversarial review then raised a critical Finding, F-24: TypeScript functions sharing one line resolve to the first function's metrics. One fix commit (fd9c823) added name and enclosing class to the lookup. Three re-check rounds reported the Finding again and no further fix was committed, so the Stage failed. Four later Stages never ran.

## What broke down
- The fix closed the reported reproduction but documented a residual case (same name, same class or scope, same line) as known. Reproduced after the run: a one-line `get`/`set` pair, and two same-named object-literal methods on one line, still take the first function's metrics. The full fix needs a discriminator the Artifact type does not carry, which the fix agent judged outside its remit.
- The fix loop counted the same commit as three fix claims. A round with no new commit for an Open critical Finding spent an attempt and a full adversarial round each time.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `execute-plan-skill` | tighten-gate | End the fix loop for a Finding when a fix round returns the same commit as the round before, instead of running another review round |
| 2 | `execute-plan-skill` | improve-prompt | A fix agent that leaves a residual case of a critical Finding should return it as an ambiguity for the owner, not claim the fix |
