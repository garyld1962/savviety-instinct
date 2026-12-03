# Size check

The size check asks whether the Zombie Index hotspot list only restates function size. For each pinned repository, `scripts/size_check.py` fetches the pinned commit, runs `instinct zombie <clone> --format json --top 10`, and counts how many of the 10 hotspots are also among the 10 largest Functions by statement count in the same files. Since 2026-12-02 the overlap is reported and not gated; see Decision below. Serves PZA-FR-14.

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

## Status at 2026-11-30: PZA-FR-14 was not met (superseded, see Decision)

PZA-FR-14 requires an overlap of 5 or less on all three repositories, and requests scores 8. The PRD's success signal names the same check, so that signal is not met either. This release does not close the gap, because the plan allows no code remedy for a failing size check.

The remedy the PRD names, revisiting weights and ceilings, cannot change the result. Weights and ceilings set the index value. Hotspot order comes from the ranking rule: signals tripped, then cognitive complexity per statement (see Follow-up below).

The owner accepted the miss for this release on 2026-11-30. PZA-FR-14 stays unmet. Reopening the hotspot ranking rule, then rerunning this check against the same pinned commits, is left for a follow-up.

## Follow-up: density tie-break (2026-12-02)

The ranking rule was reopened. Within one signal count, hotspots now rank by cognitive complexity per statement, not by raw cognitive complexity, so short tangled Functions rank above long ones. Weights, ceilings, thresholds and the check are unchanged. Measured on the same pinned commits with `scripts/size_check.py`:

```text
requests overlap=6 FAIL
click    overlap=1 PASS
httpx    overlap=2 PASS
```

requests improves from 8 to 6 and stays above the limit of 5. PZA-FR-14 stays unmet. Three of the four two-signal hotspots on requests (`get_netrc_auth`, `super_len`, `Session.send`) are among its 10 largest Functions. Signal count ranks first, so no tie-break can move them. A tie-break of cognitive complexity per square root of statements was also tried and gave requests 8, click 3, httpx 2. Further reduction needs a change to the signal-first order or to the black-hole rule, which the owner has not approved. PZA-FR-9 in the PRD still describes the raw cognitive complexity tie-break.

## Decision: the overlap is a statistic (2026-12-02)

The owner dropped the limit of 5. The overlap is reported for each pinned repository and is not a pass or fail gate. PZA-FR-14 now asks the script to report it.

Why: no ranking tried so far beat plain statement count on these repositories (premise tests, 2026-09-03), and the density tie-break above lowered requests from 8 to 6 and not to 5. A limit of 5 could be met only by tuning the ranking to the check, which would teach the check to pass and not make the ranking better at finding zombies. The count stays useful as a trend: a rise means the ranking is drifting toward size.

`scripts/size_check.py` now prints `<repo> <sha> overlap=<n>` and exits 0. A scan that fails still raises. The latest numbers are in the Follow-up section above: requests 6, click 1, httpx 2. The historical PASS and FAIL lines above are kept as the record of what was measured then.

## Follow-up: NPATH floor (2026-12-02)

The black-hole rule now needs cognitive complexity of at least 15 when it trips on NPATH alone (PZA-FR-8). Before the floor, NPATH alone tripped 10 of 16 black holes on requests, 40 of 52 on click, 16 of 17 on httpx and 9 of 15 on Instinct. The overlap, measured with `scripts/size_check.py` on the same pinned commits:

```text
requests overlap=4
click    overlap=2
httpx    overlap=2
```

requests fell from 6 to 4 because NPATH-only black holes, which were mostly long functions, no longer lead the list. The count is a statistic and is not gated. The Zombie Index moved by 1 to 5 points: requests 36 to 33, click 35 to 30, httpx 39 to 37, Instinct 19 to 15. All three repositories stay `DRIFTING`.

## Follow-up: rule fixes (2026-12-03)

Three rules changed after the flagged items were read on the pinned commits. The ravioli sub-score trips on delegation ratio only (PZA-FR-8). A Python handler counts as swallowed only when it is bare or names `Exception` or `BaseException` (PZA-FR-7). Test, docs and example files are skipped unless `--include-tests` is given (PZA-FR-10). Weights and ceilings are unchanged. The Zombie Index after each change:

| Repository | Before | Ravioli | Swallowed | Tests skipped |
|---|---|---|---|---|
| requests | 33 | 24 | 14 | 13 |
| click | 30 | 20 | 16 | 28 |
| httpx | 37 | 23 | 21 | 20 |

click rises when tests are skipped because its tests held 58% of the Functions and no black holes, so they had been diluting the black-hole and swallowed shares. The overlap, measured with `scripts/size_check.py` after all three changes:

```text
requests overlap=6
click    overlap=4
httpx    overlap=3
```

The overlap rose from 4, 2 and 2. The cause was not isolated; the likely one is that the script's list of largest Functions now leaves out tests, as the scan does, and that fewer Functions trip two signals, so more of the ranking falls to single-signal black holes, which are long.
