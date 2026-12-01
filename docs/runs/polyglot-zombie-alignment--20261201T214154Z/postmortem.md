# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** WARN  Gate: Success
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / ead0617
- **Trigger:** verdict WARN
- **Mode:** lightweight

## What happened
With F-3, F-7 and F-15 listed as Expected Findings and the Task 2 check corrected, the run passed every Stage it ran. Domain review was reused from run 20261130T102133Z. The Documentation pass committed 288b1db. The run recorded 32 Findings and sent none to a fix agent, because all sit below the Fix Line of critical. Two are major and give the WARN: F-4 (a callback passed to a module-level call, such as `memo(() => ...)`, is dropped from the TypeScript scan) and F-32 (PZA-FR-14: requests overlap 8 against a limit of 5, already accepted by the owner).

## What broke down
- F-32 restates a miss the plan already lists as an Expected Finding for four files. PRD acceptance still raised it as major, because the criterion text has no exception, so an accepted miss still produces a WARN.
- F-4 is a new major fault in the TypeScript adapter. At a Fix Line of critical it was recorded without a fix attempt, although the reviewer gave a reproduction and a contained fix.
- The run took 97 minutes and 165 agents for one documentation commit and no code fix.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `execute-plan-skill` | tune-trigger | PRD acceptance should match an unmet criterion against the plan's Expected Findings by requirement id, so an owner-accepted miss does not set WARN again |
| 2 | `claude-md/commands` | tune-threshold | Set `fix_line: high` for this repo so a major Finding with a reproduction, such as F-4, gets its 2 fix attempts |
