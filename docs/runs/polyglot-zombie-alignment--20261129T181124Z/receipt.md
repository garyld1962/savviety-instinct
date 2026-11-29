# Run Receipt: polyglot-zombie-alignment--20261129T181124Z

Terminal state: Exhausted

## Stages

| Stage | Result | Skip reason | Recorded |
|---|---|---|---|
| PRD validation | Passed |  | 2026-11-29T18:12:50Z |
| Planning | Passed |  | 2026-11-29T18:12:50Z |
| Implementation | Passed |  | 2026-11-29T20:10:18Z |
| Milestone review | Passed |  | 2026-11-29T20:10:18Z |
| Checkpoint | Passed |  | 2026-11-29T20:15:31Z |
| Domain review | Failed |  | 2026-11-29T20:27:12Z |
| Adversarial review | Not reached |  | 2026-11-29T20:27:12Z |
| Documentation pass | Not reached |  | 2026-11-29T20:27:12Z |
| Professional review | Not reached |  | 2026-11-29T20:27:12Z |
| Plan alignment | Not reached |  | 2026-11-29T20:27:12Z |
| PRD acceptance | Not reached |  | 2026-11-29T20:27:12Z |

## Tasks

| Task | Result | Attempts | Model | Commit |
|---|---|---|---|---|
| 1 | done | 1 | opus | 629c81ecd867 |
| 2 | done | 1 | opus | 702b1394a3c1 |
| 3 | done | 1 | sonnet | 0adb264 |
| 4 | done | 1 | opus | 12ae2d3 |
| 5 | done | 1 | opus | 0eb6346f0419 |
| 6 | done | 1 | opus | fe5f9bbb0646 |
| 7 | done | 1 | opus | ce7619c9d424 |
| 8 | done | 1 | opus | b09f2dda2996 |
| 9 | done | 1 | opus | 718558b |
| 10 | done | 1 | opus | b6925caa8d3d |
| 11 | done | 1 | opus | 3db072e96956 |
| 12 | done | 1 | sonnet | fe0fa69 |
| 13 | done | 1 | opus | 3f197c5 |
| 14 | done | 1 | opus | bdbb019 |
| 15 | done | 1 | opus | 54e84e4 |

## Findings

| ID | Severity | State | File | Rule | Summary |
|---|---|---|---|---|---|
| F-1 | major | Verified | src/savviety_instinct/cli/zombie.py | silent-wrong-answer | Rich output drops any bracketed text from hotspot rows, because file paths and symbol names are passed to Rich as markup. A Next.js route `app/[id]/page.tsx` prints as `app//page.tsx`, and the adapter's own `[getter]`/`[setter]` suffixes vanish, so an accessor pair prints as two identical rows. |
| F-2 | major | Verified | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A doc comment above a decorated class method is not found, so the method is classed MISSING. In the TypeScript grammar a member decorator is a sibling of `method_definition` in the class body, so `prev_sibling` is the decorator, not the comment. Documented, decorated methods (the norm in Angular and NestJS) then trip `undocumented_complexity` once their cognitive complexity reaches 15. |
| F-3 | major | Verified | tests/test_cli_zombie.py | survives-mutation | The rich format, which is the default, is only checked for the strings 'Zombie Index' and 'Heuristic'. Deleting the hotspot table, the sub-score table or the counts line from `render_rich` would leave every test green, and the bracket-dropping bug in the rows went unnoticed. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-4 | minor | Recorded | src/savviety_instinct/cli/zombie.py | untested-input-assumption | One file that makes a parser raise aborts the whole scan with a traceback and exit 1, and the traceback does not name the file. `scan` guards only `read_bytes`. The new TypeScript control-flow walk recurses two frames per tree level, so an expression nested about 500 deep inside a function (a long `+` or `\|\|` chain in generated code) hits the recursion limit. With `--fail-above` in CI the exit 1 reads as a failed gate. |
| F-5 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A comment between `else` and what follows hides the whole else branch. `inner` is the first named child of the `else_clause`, and a comment is a named node, so `else /* istanbul ignore next */ if (...) {...}` is recorded as a childless ELSE: the `else if` is not an ELIF and every branch inside it is lost, which lowers cognitive, cyclomatic and NPATH for that Function. |
| F-6 | minor | Recorded | src/savviety_instinct/parse/typescript.py | arithmetic-error | A classic `for (let i = 0; ...; ...)` loop counts one statement more than the same loop written as `for...of` or in Python, because the header's `lexical_declaration` (or `expression_statement` initializer) is in `_STATEMENT_NODE_TYPES` and the walk visits loop headers. `statement_count` feeds the swallowed-pulse (>= 3) and clone (>= 5) eligibility thresholds, so TypeScript Functions cross them earlier than equivalent Python ones. |
| F-7 | minor | Recorded | src/savviety_instinct/cli/zombie.py | silent-wrong-answer | On Windows the ravioli sub-score can never trip for a file in a subdirectory. `scan` parses under the forward-slash `rel` path, but builds artifacts with `Path(rel)`, and `build_artifacts` names the MODULE artifact `str(source_path)`, which uses backslashes on Windows. `compute` then looks up module metrics by `r.file_path` (forward slashes) and finds none, and a missing metric counts as not tripped. Not run on Windows; this follows from pathlib semantics. |
| F-8 | major | Verified | src/savviety_instinct/parse/typescript.py | untested-input-assumption | The control-flow walk recurses once per AST level (two Python frames per level via `_walk_children`), so one TypeScript file with a deep expression raises RecursionError and aborts the whole `instinct zombie` scan with a traceback. |
| F-9 | minor | Recorded | src/savviety_instinct/parse/typescript.py | untested-input-assumption | A doc comment above a set of TypeScript overload signatures is not found, because the previous sibling of the implementation is the last overload signature, not the comment. A documented overloaded function or method is classed MISSING. |
| F-10 | minor | Recorded | src/savviety_instinct/parse/doc_quality.py | untested-input-assumption | `_WORD` matches ASCII letters only, so a doc comment written in a non-Latin script yields no words and is classed PARROT by the 'no words remain' rule, however much it explains. |
| F-11 | minor | Recorded | src/savviety_instinct/cli/zombie.py | correctness-other | The Rich hotspot table has columns Location, Symbol, Signals and Hint only. PZA-FR-9 says each hotspot shows its Language too; the JSON output carries it, the default output does not. |
| F-12 | major | Verified | tests/test_parse_typescript.py | survives-mutation | The TypeScript shape hash is only tested for equality (same shape gives the same hash; a rename keeps the hash). No test checks that different shapes give different hashes, so a hash that is constant, or far too coarse, passes the whole suite. |
| F-13 | major | Verified | src/savviety_instinct/cli/zombie.py | happy-path-only | No test covers the unreadable-file path of `scan`: the OSError catch, the skip, and the `[skipped] N unreadable file(s)` note on stderr. AERS makes this a stated behaviour ('an unreadable file is skipped and counted'). |
| F-14 | major | Verified | src/savviety_instinct/cli/zombie.py | happy-path-only | `discover` has two behaviours no test reaches through `instinct zombie`: a single file given as PATH (named by its basename), and the command's own extension map for `.mts` and `.cts`. The map in cli/zombie.py is separate from the adapter registry, so the registry tests do not protect it. |
| F-15 | major | Verified | src/savviety_instinct/cli/app.py | missing-negative-test | No test checks that an invalid `--format` value is rejected with exit 2. `--lang` and a missing path have such tests; `--format` does not. |
| F-16 | major | Verified | src/savviety_instinct/parse/typescript.py | survives-mutation | No test or fixture has a `finally` block, so the code that walks control flow inside `finally` is never run by the suite. |
| F-17 | major | Verified | tests/test_parse_typescript.py | nondeterministic-test | The new 20,000-term test sits close to a native stack overflow, so whether it passes depends on the process stack size. `hash_ast_sexp(str(signature))` makes tree-sitter print the tree with C recursion, and when that overflows the whole pytest process dies with a segfault instead of one failed test. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-18 | major | Verified | tests/test_parse_silent_exceptions.py | survives-mutation | The loud-handler cases never try a handler that calls a plain function or returns a non-empty collection, so two wrong swallowed-exception rules pass the suite in both languages. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-19 | major | Verified | src/savviety_instinct/parse/typescript.py | survives-mutation | No test has control flow inside an `if` condition, a loop header or a `switch` value, so the code that walks them can be deleted with the suite still green. A `&&` in `if (a && b)` is the most common boolean in TypeScript. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-20 | major | Verified | src/savviety_instinct/parse/typescript.py | survives-mutation | No test fails when `??` stops counting as a boolean operator. The only `??` in the fixtures sits under an `&&` that already forms the sequence. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-21 | major | Verified | tests/test_parse_typescript.py | nondeterministic-test | The 5,000-arm else-if test depends on the process stack size, the same fault just fixed in the deep-expression test beside it. With a 2 MB stack it kills the whole pytest process with a segfault instead of failing one test. Raw severity minor; raised to major by the breakpoint profile's severity_bump for concept/tests. |
| F-22 | minor | Recorded | src/savviety_instinct/parse/typescript.py | correctness-other | A linter or compiler directive on the line above a function is read as its doc comment and classed REASONED. A complex function whose only comment is `// eslint-disable-next-line complexity` therefore never trips undocumented-complexity, and those are the functions that carry such a line. |
| F-23 | minor | Recorded | src/savviety_instinct/cli/zombie.py | silent-wrong-answer | A subdirectory that cannot be listed is dropped from the scan with no note. `os.walk` swallows the error by default, so the index is computed on part of the tree and looks complete. An unreadable file is counted and noted on stderr; an unreadable directory is not. |
| F-24 | major | Unresolved | src/savviety_instinct/report/zombie.py | silent-wrong-answer | The black-hole rule trips on npath > 200 alone, and on TypeScript the NPATH approximation passes 200 for short, simple functions. The Cognitive Black Holes sub-score reached its cap of 1.0 (25 points) on all three TypeScript repositories scanned, mostly from npath-only trips. |
| F-25 | major | Unresolved | src/savviety_instinct/parse/typescript.py | untested-input-assumption | Valid TSX and TypeScript is reported as a syntax error, against PZA-FR-6. instinct zombie counts the file in files_with_errors, and instinct run skips the whole file because the pipeline drops any result that is not ok. |
| F-26 | major | Unresolved | src/savviety_instinct/parse/python.py | unhandled-partial-failure | One Python file with a deeply nested expression raises RecursionError in the Python adapter and aborts the whole instinct zombie scan with a traceback and exit code 1, the same code as a failed gate. The TypeScript adapter was rewritten to an explicit stack for this exact failure; the Python walk still recurses. |
| F-27 | major | Unresolved | src/savviety_instinct/analyze/pipeline.py | unchecked-caller-assumption | instinct run now discovers every registered extension, but the default suppress list was written for Python. On a TypeScript project it analyses and stores files under node_modules and .next, and it no longer skips test files (*.test.ts). |
| F-28 | major | Unresolved | docs/size-check.md | partial-delivery | PZA-FR-14 is not met: on requests, 8 of the top 10 Hotspots are among the 10 largest Functions, where the requirement allows at most 5. The PRD's own success signal names this check. |
| F-29 | major | Unresolved | src/savviety_instinct/parse/python.py | stale-doc-comment | The new docstring says a condition's boolean operators come after the if/elif/else chain and calls that layout a contract. The code emits them straight after the IF, before ELIF and ELSE. |
| F-30 | major | Unresolved | scripts/size_check.py | stale-doc-comment | The docstring says exit code 1 is accepted, but the call uses check=True, which raises on any non-zero exit. |
| F-31 | minor | Recorded | src/savviety_instinct/report/zombie.py | silent-wrong-answer | The ravioli and bimodal rule reads the metric value and ignores its confidence. The two module metrics return a real ratio or coefficient with LOW confidence on small files, so a two-function file with one wrapper trips the sub-score. |
| F-32 | minor | Recorded | src/savviety_instinct/parse/doc_quality.py | untested-input-assumption | Words are matched with an ASCII-only pattern, so a doc written in a non-Latin script has no words left and is classed PARROT. |
| F-33 | minor | Recorded | src/savviety_instinct/parse/typescript.py | silent-wrong-answer | A switch is mapped to MATCH and CASE, which npath.py scores as 1 without reading the arm bodies. Control flow inside switch arms adds nothing to NPATH, so a switch-heavy function cannot trip the npath half of the black-hole rule. |
| F-34 | minor | Recorded | src/savviety_instinct/cli/zombie.py | parallel-implementation | The zombie scan has its own file discovery and its own hard-coded extension-to-language table beside analyze/pipeline.py _discover_files and the adapter registry. The two walks already differ in what they skip, and a newly registered adapter would be parsed by instinct run but not found by instinct zombie. |
| F-35 | minor | Recorded | tests/test_docstring_standard.py | meaningless-assertion | The test cannot fail on its own. The test above it already requires every public docstring to contain 'Serves <citation>', and the classifier returns REASONED for any doc that contains a citation, so every docstring that passes the first test passes this one whatever else it says. |
| F-36 | minor | Recorded | src/savviety_instinct/cli/zombie.py | log-missing-identifier | Skipped and errored files are reported as counts only. Neither stderr nor the JSON says which file was unreadable or which files had parse errors, so a user cannot find them without writing a script. |
| F-37 | minor | Recorded | src/savviety_instinct/parse/typescript.py | hidden-quadratic-work | Each call site scans the full list of Function byte ranges to find its enclosing Function, so parse time grows with calls times Functions per file. |
| F-38 | minor | Recorded | src/savviety_instinct/parse/typescript.py | missing-doc-comment | The constructor added in this diff has no docstring; the Python standard requires one on every method. |
| F-39 | minor | Recorded | src/savviety_instinct/cli/zombie.py | missing-doc-comment | The nested function added in this diff has no docstring. |
| F-40 | minor | Recorded | src/savviety_instinct/cli/zombie.py | missing-doc-comment | The module constant added in this diff has no doc comment; the neighbouring constants have one. |
| F-41 | minor | Recorded | src/savviety_instinct/parse/python.py | missing-doc-comment | This diff changed the function to compute doc quality for each class, and it still has no docstring. |
| F-42 | nit | Recorded | src/savviety_instinct/cli/zombie.py | api-contract-other | scan_root is str(path), which normalises the argument, while AERS says it echoes the argument as typed. The guard for an empty string can never be true. |
| F-43 | nit | Recorded | scripts/size_check.py | missing-timeout | The git fetch from GitHub runs with no timeout, so a stalled connection hangs the script. |
| F-44 | nit | Recorded | .github/workflows/ci.yml | operability-other | CI lint was narrowed from the whole repository to src and tests, so the new scripts/size_check.py is neither linted nor type-checked in CI. |

## Evidence

| Checked at | Commit | Result | Checks | Failed or not run |
|---|---|---|---|---|
| Tasks 1, 2 after merge | 8a9e3b6 | passed | 15 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10` |
| Task 3 attempt 1 | 8a9e3b6 | passed | 8 | not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1` |
| Task 4 attempt 1 | 8a9e3b6 | passed | 7 |  |
| Tasks 5, 6 after merge | f2ecef5 | passed | 12 |  |
| Task 7 attempt 1 | f2ecef5 | passed | 8 | not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing |
| Task 8 attempt 1 | f2ecef5 | passed | 6 | not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Tasks 9, 10 after merge | aec289d | passed | 10 | not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing |
| Task 11 attempt 1 | aec289d | passed | 6 | not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing |
| Task 12 attempt 1 | aec289d | passed | 10 |  |
| Tasks 13, 14 after merge | 33a1869 | passed | 12 | not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing |
| Task 15 attempt 1 | 54e84e4 | passed | 13 | not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
| checkpoint:r1 | 54e84e4 | passed | 88 | not_run: `rg -n '\bFR-[0-9]+' CLAUDE.md \| rg -v 'PZA-FR-[0-9]+'` prints nothing; not_run: `ls docs/decisions/ADR-0*.md \| wc -l` prints `10`; not_run: `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing; not_run: `rg -c 'def _module_ast_hash' src/savviety_instinct \| wc -l` prints `1`; not_run: `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero; not_run: `rg -n 'import subprocess\|from subprocess\|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `uv run python scripts/size_check.py --list \| rg -c '^(requests\|click\|httpx) [0-9a-f]{40}$'` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'tree_sitter\|import time\|datetime\|import socket\|open\(' src/savviety_instinct/report` prints nothing; not_run: `rg -c '^.*(requests\|click\|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS\|FAIL)' docs/size-check.md` prints `3`; not_run: `uv run python scripts/size_check.py --list \| wc -l` prints `3`; not_run: `rg -n 'size_check' src tests` prints nothing; not_run: `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` prints nothing; not_run: `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` prints nothing; not_run: `rg -c '^\\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29` |
