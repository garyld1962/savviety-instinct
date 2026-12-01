# Run Receipt: polyglot-zombie-alignment--20261201T214154Z

Terminal state: Success
Verdict: WARN

## Stages

| Stage | Result | Skip reason | Recorded |
|---|---|---|---|
| PRD validation | Passed |  | 2026-12-01T21:45:49Z |
| Planning | Passed |  | 2026-12-01T21:45:49Z |
| Implementation | Passed |  | 2026-12-01T22:27:49Z |
| Milestone review | Passed |  | 2026-12-01T22:27:49Z |
| Checkpoint | Passed |  | 2026-12-01T22:42:02Z |
| Domain review | Skipped | passed in an earlier run | 2026-12-01T22:42:02Z |
| Adversarial review | Passed |  | 2026-12-01T22:48:50Z |
| Documentation pass | Passed |  | 2026-12-01T23:11:56Z |
| Professional review | Passed |  | 2026-12-01T23:14:19Z |
| Plan alignment | Passed |  | 2026-12-01T23:16:49Z |
| PRD acceptance | Passed |  | 2026-12-01T23:18:09Z |

## Tasks

| Task | Result | Attempts | Model | Commit |
|---|---|---|---|---|
| 1 | done | 1 | opus | 629c81ecd867 |
| 2 | done | 1 | sonnet | 702b139 |
| 3 | done | 1 | sonnet | 0adb264 |
| 4 | done | 1 | opus | 12ae2d3d067d |
| 5 | done | 1 | opus | 0eb6346f0419 |
| 6 | done | 1 | opus | fe5f9bb |
| 7 | done | 1 | sonnet | ce7619c9d424 |
| 8 | done | 1 | opus | b09f2dda2996 |
| 9 | done | 1 | sonnet | 718558b |
| 10 | done | 1 | opus | b6925ca |
| 11 | done | 1 | opus | 3db072e96956 |
| 12 | done | 1 | sonnet | fe0fa69 |
| 13 | done | 1 | opus | 3f197c5e852f |
| 14 | done | 1 | opus | bdbb01934427 |
| 15 | done | 1 | opus | 54e84e4 |

## Findings

| ID | Severity | State | File | Rule | Summary |
|---|---|---|---|---|---|
| F-1 | minor | Recorded | tests/test_cli_zombie.py | survives-mutation | The test is named for proving that a file with syntax errors is 'still scored', but none of its assertions depends on that file's Functions being scored. (Raised from minor to major by the breakpoint profile's tests bump.) |
| F-2 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | Methods are grouped by bare class name, so two classes with the same name in one file (different namespaces or blocks) each get both classes' methods, which makes them falsely eligible for the undocumented-complexity sub-score. |
| F-3 | minor | Recorded | src/savviety_instinct/parse/typescript.py | untested-input-assumption | A function value assigned to an object-literal property (`run: () => {...}` or `run: function () {...}`) is not a named Function, while the method shorthand `run() {...}` is; at module level its body, including any swallowed exception, drops out of the scan. |
| F-4 | major | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A callback passed to a call at module level (`export const task = memo(() => {...})`, as with React memo/forwardRef or HOC wrappers) has no enclosing Function, so its body and its signals are dropped from the scan entirely instead of counting toward anything. |
| F-5 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A ternary nested inside another ternary's branch is emitted as a sibling TERNARY, not a child, so cognitive complexity drops the nesting penalty that typescript.yaml configures for it; the integration test pins the undercount. |
| F-6 | minor | Recorded | src/savviety_instinct/parse/python.py | untested-input-assumption | _docstring claims to match CPython but only accepts a single `string` node, so an implicitly concatenated docstring (which CPython stores as __doc__) is classified MISSING. |
| F-7 | minor | Recorded | tests/fixtures/typescript/names.ts | missing-doc-comment | New fixture has no TSDoc: no module comment, and class Account and its private field total carry none. |
| F-8 | minor | Recorded | tests/fixtures/typescript/names.ts | missing-doc-comment | Getter and setter `balance` have no TSDoc comment. |
| F-9 | minor | Recorded | tests/fixtures/typescript/names.ts | missing-doc-comment | Static `create` and instance `create` have no TSDoc comment. |
| F-10 | minor | Recorded | tests/fixtures/typescript/names.ts | missing-doc-comment | Method `deposit` has no TSDoc comment. |
| F-11 | minor | Recorded | tests/fixtures/typescript/names.ts | missing-doc-comment | Method `audit` has no TSDoc comment. |
| F-12 | minor | Recorded | src/savviety_instinct/parse/python.py | abstraction | The silent-handler walk and its allow-list are rewritten per language and duplicated in typescript.py, so a change to what counts as swallowing must be made twice. |
| F-13 | nit | Recorded | src/savviety_instinct/parse/typescript.py | abstraction | Source masking for grammar gaps rewrites the bytes and spans by hand inside the adapter, so the parse tree no longer matches the original text and each gap needs its own detection code. |
| F-16 | nit | Recorded | src/savviety_instinct/analyze/pipeline.py | abstraction | File discovery lives here and is reimplemented in cli/zombie.py, so the two walks have already drifted: the zombie walk does not skip test files or honor suppress patterns. |
| F-17 | minor | Recorded | src/savviety_instinct/analyze/pipeline.py | forethought | Default skips are hard-wired and cannot be switched off, since suppress: [] does not re-include TypeScript files. |
| F-18 | minor | Recorded | src/savviety_instinct/report/zombie.py | abstraction | Scoring reads metric values by string name, so renaming or adding a metric breaks the report silently instead of at import or type-check time. |
| F-19 | minor | Recorded | src/savviety_instinct/cli/zombie.py | abstraction | A second discovery walk with its own extension-to-language map duplicates analyze.pipeline discovery and parse/_read.py read_and_parse instead of reusing them. |
| F-20 | nit | Recorded | src/savviety_instinct/cli/zombie.py | testability | scan does I/O, parsing and metric dispatch in one loop and only the CLI-level tests reach it, so the metric-selection logic cannot be tested without a file tree. |
| F-21 | minor | Recorded | src/savviety_instinct/cli/zombie.py | forethought | A file that cannot be read is skipped, but an adapter exception on odd input would abort the whole scan. |
| F-22 | nit | Recorded | src/savviety_instinct/analyze/metrics/npath.py | scope-discipline | A documentation-standard change rewrites many metric modules with 96 changed lines in npath.py, which makes it hard to tell logic changes from docstring edits. |
| F-14 | minor | Recorded | src/savviety_instinct/parse/typescript.py | scope-discipline | Zombie-signal counting lives inside the structural adapter rather than in the Zombie parse signals module. |
| F-15 | minor | Recorded | src/savviety_instinct/parse/doc_quality.py | abstraction | Doc quality is shared across languages but silent-exception detection is duplicated per adapter, so the two Zombie signals follow different structures. |
| F-23 | nit | Recorded | CLAUDE.md | unplanned-change | fix_cycle_limit.per_run was raised from 20 to 40; no task asks for it. |
| F-24 | minor | Recorded | src/savviety_instinct/analyze/metrics/cognitive.py | unplanned-change | The cognitive metric walk was rewritten from recursion to an explicit stack. The plan allows no metric code change. |
| F-25 | minor | Recorded | src/savviety_instinct/analyze/metrics/cyclomatic.py | unplanned-change | The cyclomatic decision count was rewritten from recursion to an explicit stack, which is a metric code change. |
| F-26 | minor | Recorded | src/savviety_instinct/analyze/metrics/max_nesting_depth.py | unplanned-change | The max-nesting walk was rewritten from recursion to an explicit stack, which is a metric code change. |
| F-27 | minor | Recorded | src/savviety_instinct/analyze/metrics/npath.py | unplanned-change | NPATH was restructured into a bottom-up table keyed by id(node), and the helper signatures changed. The plan allows no metric code change. |
| F-28 | minor | Recorded | src/savviety_instinct/analyze/metrics/_resolve.py | unplanned-change | Function lookup now also matches name and enclosing class, and SourceRange gained a col_start field. No task asks for either. |
| F-30 | minor | Recorded | src/savviety_instinct/parse/hashing.py | unplanned-change | A new iterative s-expression printer, sexp_text, was added to hashing.py. The plan does not ask for it. |
| F-31 | minor | Recorded | src/savviety_instinct/analyze/pipeline.py | unplanned-change | File discovery for `instinct run` now skips SKIP_DIRS, `__tests__` directories and `.test`/`.spec` files for non-Python languages. No task asks for the skip list in run discovery, nor for skipping test files anywhere. |
| F-29 | minor | Recorded | src/savviety_instinct/core/types.py | unplanned-change | A col_start field was added to SourceRange with no task asking for it. |
| F-32 | major | Recorded | docs/size-check.md | unmet-criterion | On requests, click and httpx, top-10 Hotspots must overlap the 10 largest Functions by at most 5; requests overlaps by 8. |

## Evidence

| Checked at | Commit | Result | Checks | Failed or not run |
|---|---|---|---|---|
| Tasks 1, 2 after merge | 5d226d1 | passed | 15 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-00*.md docs/decisions/ADR-010-*.md \| wc -l` prints `10` |
| Task 3 attempt 1 | 5d226d1 | passed | 8 | not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1` |
| Task 4 attempt 1 | 5d226d1 | passed | 7 |  |
| Tasks 5, 6 after merge | 5d226d1 | passed | 12 |  |
| Task 7 attempt 1 | 5d226d1 | passed | 8 | not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing |
| Task 8 attempt 1 | 5d226d1 | passed | 6 | not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Tasks 9, 10 after merge | 5d226d1 | passed | 10 | not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Task 11 attempt 1 | 5d226d1 | passed | 6 | not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing |
| Task 12 attempt 1 | 5d226d1 | passed | 10 |  |
| Tasks 13, 14 after merge | 5d226d1 | passed | 12 | not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing |
| Task 15 attempt 1 | 5d226d1 | passed | 13 | not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| checkpoint:r1 | 5d226d1 | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-00*.md docs/decisions/ADR-010-*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| Documentation pass edits | 288b1db | passed | 2 |  |
| checkpoint:documentation-pass:r1 | 288b1db | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-00*.md docs/decisions/ADR-010-*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
