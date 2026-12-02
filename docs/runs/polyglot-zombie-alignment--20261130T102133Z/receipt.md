# Run Receipt: polyglot-zombie-alignment--20261130T102133Z

Terminal state: Exhausted

## Stages

| Stage | Result | Skip reason | Recorded |
|---|---|---|---|
| PRD validation | Passed |  | 2026-11-30T10:23:18Z |
| Planning | Passed |  | 2026-11-30T10:23:18Z |
| Implementation | Skipped | passed in an earlier run | 2026-11-30T10:26:17Z |
| Milestone review | Skipped | passed in an earlier run | 2026-11-30T10:26:17Z |
| Checkpoint | Passed |  | 2026-11-30T10:36:41Z |
| Domain review | Skipped | passed in an earlier run | 2026-11-30T10:36:41Z |
| Adversarial review | Failed |  | 2026-11-30T12:21:46Z |
| Documentation pass | Not reached |  | 2026-11-30T12:21:46Z |
| Professional review | Not reached |  | 2026-11-30T12:21:46Z |
| Plan alignment | Not reached |  | 2026-11-30T12:21:46Z |
| PRD acceptance | Not reached |  | 2026-11-30T12:21:46Z |

## Tasks

| Task | Result | Attempts | Model | Commit |
|---|---|---|---|---|
| 1 | done | 1 | opus | 629c81ecd867 |
| 2 | done | 1 | sonnet | 702b139 |
| 3 | done | 1 | sonnet | 0adb26471624 |
| 4 | done | 1 | opus | 12ae2d3d067d |
| 5 | done | 1 | opus | 0eb6346f0419 |
| 6 | done | 1 | opus | fe5f9bbb0646 |
| 7 | done | 1 | opus | ce7619c9d424 |
| 8 | done | 1 | opus | b09f2dda2996 |
| 9 | done | 1 | sonnet | 718558b86610 |
| 10 | done | 1 | opus | b6925caa8d3d |
| 11 | done | 1 | opus | 3db072e96956 |
| 12 | done | 1 | sonnet | fe0fa69 |
| 13 | done | 1 | opus | 3f197c5e852f |
| 14 | done | 1 | opus | bdbb01934427 |
| 15 | done | 1 | opus | 54e84e46071b |

## Findings

| ID | Severity | State | File | Rule | Summary |
|---|---|---|---|---|---|
| F-1 | critical | Verified | src/savviety_instinct/parse/typescript.py | untested-input-assumption | A comment between `else` and its block makes the adapter walk the comment instead of the block, so the whole else branch's control flow is lost and the function scores as clean. |
| F-2 | major | Verified | src/savviety_instinct/parse/typescript.py | untested-input-assumption | An arrow or function expression wrapped in parentheses (or `as` / `satisfies`) is not recognised as a named Function, so it is left out of the scan entirely. |
| F-3 | critical | Unresolved | src/savviety_instinct/analyze/metrics/npath.py | silent-wrong-answer | NPATH returns 1 for every MATCH and CASE node and discards the computed body value, so all branching inside a TypeScript switch arm is uncounted. |
| F-4 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | Methods are indexed by bare class name, so two classes with the same name in one file each receive the other's methods and become false undocumented-complexity hotspots. |
| F-5 | minor | Recorded | src/savviety_instinct/analyze/persistence.py | silent-wrong-answer | The helper rebuilds a function's qualified name as `scope.name`, which never matches the suffixed names the adapters now emit, so accessor and duplicate-name functions get a callee count of zero or of the wrong function in the stored context hash. |
| F-6 | minor | Recorded | src/savviety_instinct/parse/python.py | silent-wrong-answer | A leading bytes literal or f-string is accepted as a docstring although Python gives such a function or class no `__doc__`, so a citation inside it marks the element as reasoned. |
| F-7 | major | Unresolved | src/savviety_instinct/analyze/metrics/npath.py | ordering-assumption | NPATH expects an if's ELIF and ELSE siblings before its condition's BOOLEAN_SEQUENCE, but both adapters emit the boolean first, so the chain is cut at the boolean and the else branch is multiplied instead of added. |
| F-8 | minor | Recorded | src/savviety_instinct/parse/typescript.py | unchecked-caller-assumption | Methods of an object literal inside a class field are named and counted as methods of the surrounding class. |
| F-9 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A catch block that returns a parenthesised empty value (`return (null)`) is not counted as a silent handler. |
| F-10 | minor | Recorded | src/savviety_instinct/parse/python.py | silent-wrong-answer | An except block that returns a parenthesised empty value (`return (None)`) is not counted as a silent handler. |
| F-11 | minor | Recorded | src/savviety_instinct/parse/python.py | silent-wrong-answer | A handler whose body is an f-string that calls a function is counted as silent although it runs that call. |
| F-12 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A nested ternary is emitted as a sibling of the outer ternary, so it pays no nesting penalty although typescript.yaml says a ternary deepens nesting. |
| F-13 | major | Verified | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A private arrow field (`#name = () => {...}`) is rejected as a Function, so its body is never scanned although PZA-FR-5 says each named arrow becomes a Function. |
| F-14 | major | Verified | src/savviety_instinct/parse/typescript.py | untested-input-assumption | Hashing a function with one very deep expression kills the process with SIGSEGV, because the tree-sitter s-expression print recurses natively; the whole scan dies with no message. |
| F-15 | major | Unresolved | src/savviety_instinct/parse/python.py | early-return-skips-work | A decorated nested function is skipped by the statement count, so the enclosing function looks smaller than three statements and its swallowed exception is not eligible for scoring. |
| F-16 | nit | Recorded | src/savviety_instinct/analyze/metrics/_resolve.py | hidden-quadratic-work | Each function metric finds its FunctionDefNode by scanning every function in the file, so a file with many functions costs quadratic time per metric. |
| F-17 | nit | Recorded | tests/test_cli_zombie.py | survives-mutation | The regression test for the column fix accepts either accessor as the hotspot, so it would still pass if the getter and setter metrics were swapped. |
| F-18 | nit | Recorded | src/savviety_instinct/parse/typescript.py | untested-input-assumption | A function value behind an angle-bracket type assertion (`const d = <F>(() => 2)`) is still not recognised as a named Function. |
| F-19 | nit | Recorded | src/savviety_instinct/parse/python.py | stale-doc-comment | The docstring says the first of two same-named definitions keeps the bare name, but the walk visits definitions in reverse source order, so the last one keeps it. |
| F-20 | minor | Recorded | src/savviety_instinct/cli/app.py | end-to-end | `instinct run` prints two same-line, same-name functions as interleaved rows that cannot be told apart. The metric values are correct per function (the column fix holds), but the printed rows lose which function each value belongs to. This is a display gap in `run` only; `instinct zombie` labels them correctly (`Box.v[setter]`, `P.f@L6`). |

## Evidence

| Checked at | Commit | Result | Checks | Failed or not run |
|---|---|---|---|---|
| checkpoint:r1 | 4cb6b4a | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| checkpoint:adversarial-review:r2 | 956e19b | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| checkpoint:adversarial-review:r3 | 956e19b | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| checkpoint:adversarial-review:r4 | 9aaa6c3 | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
