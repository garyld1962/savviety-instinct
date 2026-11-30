# Postmortem

## Run reference
- **Plan:** docs/plans/2026-11-29-polyglot-zombie-alignment.md
- **Verdict:** none  Gate: Exhausted (per_finding fix-cycle limit 3, reached at F-3)
- **Branch / base / head:** execute-plan/polyglot-zombie-alignment-20261129T165011Z / ce52f1f / 9aaa6c3
- **Trigger:** terminal state not Success
- **Mode:** lightweight

## What happened
The same-line function defect did not return after the SourceRange column fix. The Adversarial review raised new Findings in each of three rounds; five were fixed and verified. Three stayed open with no fix committed: F-3 (NPATH scores every MATCH and CASE as 1, so branching inside a TypeScript switch arm is uncounted), F-7 (NPATH expects ELIF and ELSE before the condition's boolean sequence; both adapters emit the boolean first) and F-15 (a decorated nested Python function is skipped by the statement count).

## What broke down
- All three open Findings sit in metric code or in parse behaviour that fixes Python metric values. The plan's closed decision forbids metric code changes and version bumps, so no fix agent could act, and each round still spent a full adversarial review. F-7 and F-15 predate this work on master.
- F-3 follows directly from the decision to map `switch` onto MATCH and CASE without touching metric code. The Domain review had recorded the same fault as minor one run earlier; the Adversarial review rated it critical.
- Each adversarial round raised new Findings, so the Stage does not converge within three rounds on a diff this size.

## Recommendations

| # | Target | Type | Summary |
|---|---|---|---|
| 1 | `execute-plan-skill` | tighten-gate | A Finding whose only fix a closed decision forbids should end the run as Approval required on first report, not after three review rounds |
| 2 | `execute-prd-skill` | add-rubric-rule | When a plan reuses existing enum kinds for a new language, audit each consumer of those kinds for per-kind behaviour before closing the decision |
| 3 | `plan-template` | add-rubric-rule | Split a three-milestone PRD into one plan per milestone so each adversarial review covers a smaller diff |
