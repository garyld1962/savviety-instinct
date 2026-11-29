# Run Receipt: polyglot-zombie-alignment--20261129T165011Z

Terminal state: Blocked

## Stages

| Stage | Result | Skip reason | Recorded |
|---|---|---|---|
| PRD validation | Passed |  | 2026-11-29T16:51:45Z |
| Planning | Passed |  | 2026-11-29T16:51:45Z |
| Implementation | Failed |  | 2026-11-29T18:05:57Z |
| Milestone review | Passed |  | 2026-11-29T18:05:57Z |
| Checkpoint | Not reached |  | 2026-11-29T18:05:57Z |
| Domain review | Not reached |  | 2026-11-29T18:05:57Z |
| Adversarial review | Not reached |  | 2026-11-29T18:05:57Z |
| Documentation pass | Not reached |  | 2026-11-29T18:05:57Z |
| Professional review | Not reached |  | 2026-11-29T18:05:57Z |
| Plan alignment | Not reached |  | 2026-11-29T18:05:57Z |
| PRD acceptance | Not reached |  | 2026-11-29T18:05:57Z |

## Tasks

| Task | Result | Attempts | Model | Commit |
|---|---|---|---|---|
| 1 | done | 1 | opus | 629c81e |
| 2 | done | 1 | sonnet | 702b1394a3c1 |
| 3 | done | 1 | opus | 0adb26471624 |
| 4 | done | 1 | opus | 12ae2d3d067d |
| 5 | done | 1 | opus | 0eb6346 |
| 6 | done | 1 | sonnet | fe5f9bbb0646 |
| 7 | done | 1 | sonnet | ce7619c9d424 |
| 8 | done | 1 | opus | b09f2dda2996 |
| 9 | done | 1 | sonnet | 718558b86610 |
| 10 | done | 1 | opus | b6925ca |
| 11 | done | 1 | opus | 3db072e96956 |

## Findings

| ID | Severity | State | File | Rule | Summary |
|---|---|---|---|---|---|
| F-1 | major | Verified | tests/test_analyze_pipeline.py | survives-mutation | The test is named for the property that build_artifacts takes language from the ParseResult, but it only feeds a Python result and asserts Language.PYTHON. Replacing `language=result.language` with the old `Language.PYTHON` constant in build_artifacts keeps it green, so the refactor's one behavioural change is unguarded. Raised as minor; the breakpoint profile bumps concept/tests minor to major. |
| F-2 | nit | Recorded | tests/test_parse_adapter.py | survives-mutation | _register's docstring promises it raises before mutating the registry, but the only clash test uses an adapter with a single extension. A version that registers extensions one at a time and raises on the first clash would pass while leaving a partial registration. |
| F-3 | major | Verified | src/savviety_instinct/core/cognitive_rules/typescript.yaml | silent-wrong-answer | Control flow inside a switch arm is scored with no nesting penalty, so TypeScript cognitive complexity is too low for any switch that contains branches. The YAML header says switch "deepens nesting", but the `match` rule's `increments_nesting: true` never takes effect: the adapter emits MATCH with no children and hangs each arm's body off a CASE sibling, and `case` does not nest. |
| F-4 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A nested ternary gets no nesting penalty. The TERNARY node is emitted with no children and its branches are walked as siblings, so `ternary: increments_nesting: true` in typescript.yaml has no effect, contrary to the YAML comment that a ternary "deepens nesting". |
| F-5 | minor | Recorded | src/savviety_instinct/parse/typescript.py | unchecked-caller-assumption | `_walk_cfns` recurses through every AST node, two Python frames per tree level, so a deep expression raises RecursionError. Neither pipeline catches it, so one such file aborts the whole run instead of being skipped. |
| F-6 | minor | Recorded | src/savviety_instinct/analyze/pipeline.py | correctness-other | `instinct run` now picks up every `.ts`, `.mts`, `.cts` and `.tsx` file under the path, but the default suppress list has no `node_modules` pattern. On a TypeScript repo with installed dependencies, third-party sources are parsed, scored and persisted alongside the project's own code. |
| F-7 | nit | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | Names bound by shorthand object destructuring are left out of `identifier_names`, while the property key of a renamed binding is counted. `identifier_quality` for destructuring-heavy code (typical React props) is computed on a skewed name list. |
| F-8 | major | Verified | tests/integration/test_typescript_metrics.py | survives-mutation | No test pins a metric value for any TypeScript function. The integration test only checks that each metric id appears, the adapter tests count control-flow kinds with a helper that flattens the tree, and the rules test asserts table entries. A wrong nesting structure or rule flag therefore passes; the switch and ternary undercounts above are live examples. (Raised as minor; moved to major by the breakpoint profile's tests severity bump.) |
| F-9 | major | Verified | tests/test_parse_typescript.py | survives-mutation | Call-site resolution for TypeScript is never asserted: the test checks `callee_name` and `enclosing_function` only, so `is_resolved` could be hard-coded to False (or True) and the suite would pass. The `[setter]` suffix and the `@L<line>` duplicate-name suffix in `_build_function` are likewise never exercised. (Raised as minor; moved to major by the breakpoint profile's tests severity bump.) |
| F-10 | major | Verified | tests/integration/test_typescript_metrics.py | tests-other | The Python baseline is compared by exact dict equality against everything under tests/fixtures/python, so adding any new Python fixture fails the test even though no existing value moved. The plan's Task 10 write scope includes tests/fixtures/python/zombie/**, so this will trip there; the natural fix of adding new digests would put non-master values in a table named and documented as the master baseline. (Raised as minor; moved to major by the breakpoint profile's tests severity bump.) |
| F-11 | minor | Recorded | src/savviety_instinct/analyze/metrics/npath.py | silent-wrong-answer | NPath counts a whole `switch` as 1 path. MATCH and CASE fall through to the fallback in `_leaf_npath` and their children are never walked, so every branch inside a switch arm is dropped. The same gap exists for Python `match` (pre-existing), but this diff maps every TypeScript `switch` onto it, where switch is a common construct, so TypeScript npath is far too low for switch-heavy functions. |

## Evidence

| Checked at | Commit | Result | Checks | Failed or not run |
|---|---|---|---|---|
| Tasks 1, 2 after merge | af278cc | passed | 16 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10` |
| Task 3 attempt 1 | 0adb264 | passed | 8 | not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1` |
| Task 4 attempt 1 | 12ae2d3 | passed | 7 |  |
| Tasks 5, 6 after merge | 63a7b3a | passed | 12 |  |
| Task 7 attempt 1 | ce7619c | passed | 8 | not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing |
| Task 8 attempt 1 | b09f2dd | passed | 6 | not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Tasks 9, 10 after merge | 4082abb | passed | 10 | not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Task 11 attempt 1 | 3db072e | passed | 6 | not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing |
| Task 12 attempt 1 | fe0fa69 | failed | 10 | failed: d=$(mktemp -d); uv run instinct zombie "$d"` exits 0, and `uv run instinct zombie "$d" --fail-above 100 |
