# Size check

The size check asks whether the Zombie Index hotspot list only restates function size. For each pinned repository, `scripts/size_check.py` fetches the pinned commit, runs `instinct zombie <clone> --format json --top 10`, and counts how many of the 10 hotspots are also among the 10 largest Functions by statement count in the same files. A repository passes when the overlap is 5 or less. Serves PZA-FR-14.

The Zombie Index is a heuristic: a ranking aid for where to look first, not a verdict on code quality.

## Result

- Date: 2026-11-29
- Tool version: instinct 0.1.0
- Command: `uv run python scripts/size_check.py`
- Exit code: 1 (one repository failed)

```text
requests 3c7baaa05ab4aa49cc819ce3a819d260de19c157 overlap=8 FAIL
click 08b803cf32ceb2ae6a772c62d5da42757a897d44 overlap=4 PASS
httpx e347fb5e93b91f7cf63a575f595f33db8d90fe20 overlap=2 PASS
```

The check fails on requests: 8 of its 10 hotspots are among its 10 largest Functions, so on that codebase the ranking mostly follows size. click and httpx pass. Per the Size check decision in `docs/plans/2026-11-29-polyglot-zombie-alignment.md`, this result goes to the owner. Weights, ceilings, ranking and the check itself were left unchanged.

## Status: PZA-FR-14 is not met

PZA-FR-14 requires an overlap of 5 or less on all three repositories, and requests scores 8. The PRD's success signal names the same check, so that signal is not met either. This release does not close the gap, because the plan allows no code remedy for a failing size check.

The remedy the PRD names, revisiting weights and ceilings, cannot change the result. Weights and ceilings set the index value. Hotspot order comes from the ranking rule: signals tripped, then cognitive complexity.

The owner's decision is open. No one has accepted the miss yet. The two options are:

1. Accept the miss for this release and record that acceptance here.
2. Reopen the hotspot ranking rule in a follow-up, then rerun this check against the same pinned commits.
