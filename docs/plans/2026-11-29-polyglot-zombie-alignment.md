---
slug: polyglot-zombie-alignment
source_prd: docs/prds/polyglot-zombie-alignment/AERS.md
intent: Bring the repo up to its delivery contract, add TypeScript and TSX parsing behind the adapter registry, and add the in-memory `instinct zombie` command with a 0–100 Zombie Index and ranked hotspots.
type: feature
readiness:
  verdict: Ready
  prd_sha: a62ecb417a98ba255433b144b6ce70d58adddea7d221f70ea6584ed7e4cfc65d
  structural: 0
  ontology: Ready
  composite: 0
  gaps:
    - AERS control-flow-kinds decision conflicted with the PRD criterion "without metric code changes"; resolved by the owner on 2026-11-29 (reuse existing kinds)
    - The PRD's stated remedy for a failing size check (weights and ceilings) cannot change hotspot ranking; a failure is recorded and reported, not fixed in this plan
---

# Paradigm Alignment, TypeScript Adapter and Zombie Report

**Source:** docs/prds/polyglot-zombie-alignment/AERS.md — PZA-FR-1 to PZA-FR-14 (functional requirements and acceptance criteria in the sibling PRD.md; entities and rules in the sibling ONTOLOGY.md)

Audit baseline at `78edbdd` on `master`: 472 tests pass; `ruff check` and `ruff format --check` pass; `uv run mypy src` fails with one error (`analyze/metrics/cognitive.py:45`); `uv run instinct --version` fails (no such option); `tree_sitter_typescript` is not installed; `CLAUDE.md` is gitignored (`.gitignore:46`); the adapter registry in `parse/adapter.py` is keyed by `Language` and bypassed by `analyze/pipeline.py` and `analyze/persistence.py`, which duplicate the artifact-building loop and `_module_ast_hash`; `cyclomatic.py`, `npath.py` and `max_nesting_depth.py` hard-code the control-flow kinds they count.

## Closed Decisions

- Documentation: every agent that writes or fixes code in this plan writes its Documentation Comments with that code, to the Documentation Standard for the file's language, and those comments are planned work (Gary Davidson, 2026-11-29).
- Control-flow kinds: the TypeScript adapters map `switch` to `MATCH`, each `case` and `default` arm to `CASE`, `do…while` to `WHILE` and `catch` to `EXCEPT`, so `ControlFlowNodeKind` gains no member, no metric code changes and no metric version is bumped (owner decision 2026-11-29, overriding the AERS "Control-flow kinds" row).
- Stack: Python 3.12 or later, uv, typer, rich and tree-sitter, with `tree-sitter-typescript` as the only new runtime dependency.
- Registry: extend the existing `_REGISTRY` and `get_adapter` in `parse/adapter.py` to be keyed by file extension, with no second registry class.
- Pipeline duplication: remove the duplicated artifact-building loop and the second `_module_ast_hash` before wiring the registry into the pipeline.
- Language enum: keep `Language.TYPESCRIPT` and add no `TSX` member, because TSX is a grammar of `typescript`.
- Cognitive rules: add `core/cognitive_rules/typescript.yaml` and map it in `analyze/rules.py`, mirroring `python.yaml`.
- New fields: `silent_exception_count: int = 0` on `FunctionDefNode` and `doc_quality: DocQualityKind = MISSING` on `FunctionDefNode` and `ClassDefNode`, with defaults that keep existing constructors valid.
- Persistence: none, with no Alembic revision and no change to `instinct run` output or stored data.
- Class emission: `report/zombie.py` reads `ParseResult` classes directly and the stored-artifact pipeline still emits no CLASS artifacts.
- Index arithmetic: `index = floor(Σ weightᵢ × min(1, shareᵢ ÷ ceilingᵢ) + 0.5)` with weights 25, 25, 20, 15, 15 and ceilings 10%, 10%, 20%, 100%, 50% held as named constants in `report/zombie.py`.
- Parrot arithmetic: lowercase the doc text, split identifiers on `_` and camelCase, drop a fixed English stopword list and doc tags (`@param`, `@returns`, `:param`, `Args:`), compute overlap as repeated words ÷ remaining words, classify a doc with no remaining words as `PARROT` and 70% or more as `PARROT`, and force `REASONED` on a match for `PZA-FR-\d+`, `N?FR-\d+` or `ADR-\d+`.
- Class cognitive complexity: treated as 0 in hotspot tie-breaks.
- Missing metric values: a file for which `trivial_delegation_ratio` or `function_length_bimodality` yields no value does not trip the Ravioli and Bimodal Split sub-score on that metric (planner assumption, low risk).
- Syntax errors: a file with parse errors is scored on what parsed and counted in `files_with_errors`.
- Exit codes: 0 for success, 1 when the gate fails (index above the threshold, or no index with `--fail-above`), and 2 for a usage error including a missing path.
- Version flag: add a `--version` option alongside the existing `version` subcommand.
- JSON output: written to stdout with keys in the fixed order shown in the AERS Public Interface section, with no timestamp and no absolute path.
- Test data: tests build their own fixtures under `tests/fixtures/typescript/` and temporary directories, share no mutable state and never read the clock.
- Unreadable files: an unreadable file is skipped and counted, not fatal.
- Requirement citations: new docstrings cite `PZA-FR-<n>`, `docs/02-prd.md` numbers keep their meaning, and `CLAUDE.md` is corrected to match.
- Self-audit remedy: when `instinct zombie src/ --fail-above 19` fails, the fix is made in the scanned source code and never by changing weights, ceilings, thresholds or the gate value.
- Size check: the size check runs outside pytest, its overlap counts are recorded pass or fail, and a failing overlap is reported to the owner and not fixed by changing weights, ceilings or the check.
- Dependency pins: `tree-sitter>=0.22,<0.24` and `tree-sitter-python==0.23.*` stay as they are, and a TypeScript grammar that cannot load under them stops the run for an owner decision.
- History: `docs/01-locked-decisions.md` through `docs/05-metric-catalog.md` and `src/savviety_instinct/storage/migrations/` are not edited.
- Worktree base: a worker whose worktree does not contain the run's Base-SHA first runs `git reset --hard execute-plan/polyglot-zombie-alignment-20261129T165011Z` in that worktree, before searching for task trailers or changing any file.
- Delivery: branch from `master` and open one pull request per milestone, in the order Milestone 1, 2, 3.
- Later decision records: `docs/decisions/ADR-011-nested-function-handlers.md`, added by review fix `cc59953`, stays, and Task 2's count check covers only ADR-001 to ADR-010 (Gary Davidson, 2026-12-01).

## Expected Findings

- `docs/size-check.md` — `PZA-FR-14` — the owner accepted the size-check miss for this release on 2026-11-30 (requests overlap 8 against a limit of 5); PZA-FR-14 stays reported as unmet
- `scripts/size_check.py` — `PZA-FR-14` — the owner accepted the size-check miss for this release on 2026-11-30 (requests overlap 8 against a limit of 5); PZA-FR-14 stays reported as unmet
- `src/savviety_instinct/report/zombie.py` — `PZA-FR-14` — the owner accepted the size-check miss for this release on 2026-11-30 (requests overlap 8 against a limit of 5); PZA-FR-14 stays reported as unmet
- `docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` — `PZA-FR-14` — the owner accepted the size-check miss for this release on 2026-11-30 (requests overlap 8 against a limit of 5); PZA-FR-14 stays reported as unmet
- `src/savviety_instinct/analyze/metrics/npath.py` — `_leaf_npath` — critical — NPATH scores every MATCH and CASE as 1, so branching inside a TypeScript switch arm is uncounted; the owner accepted it for this release on 2026-12-01, because the fix changes metric code and needs a metric version bump, which this plan forbids; fixing it is a follow-up with its own version bump
- `src/savviety_instinct/analyze/metrics/npath.py` — `_if_chain_npath` — NPATH expects ELIF and ELSE before the condition's boolean sequence and both adapters emit the boolean first, a fault that predates this plan; the owner accepted it for this release on 2026-12-01, because the fix changes metric code and needs a metric version bump, which this plan forbids; fixing it is a follow-up with its own version bump
- `src/savviety_instinct/parse/python.py` — `_count_statements` — a decorated nested function is skipped by the statement count, a fault that predates this plan; the owner accepted it for this release on 2026-12-01, because the fix changes metric code and needs a metric version bump, which this plan forbids; fixing it is a follow-up with its own version bump

## Task 1: Make the delivery contract pass and track CLAUDE.md

```yaml
depends_on: []
write_scope:
  - CLAUDE.md
  - .gitignore
  - .github/workflows/ci.yml
  - src/savviety_instinct/analyze/metrics/cognitive.py
  - src/savviety_instinct/cli/app.py
  - tests/test_cli_version.py
milestone_end: false
```

Serves PZA-FR-1. Write the failing test first: `tests/test_cli_version.py` gains a case that `instinct --version` exits 0 and prints the same version string as the `version` subcommand. Then:

- Add an eager `--version` option to the existing `@app.callback()` in `cli/app.py`.
- Fix the mypy `union-attr` error at `analyze/metrics/cognitive.py:45` without changing the metric's computed values.
- Remove the `CLAUDE.md` line from `.gitignore` (line 46) and add `CLAUDE.md` to git. Leave the `.claude/` and `CLAUDE.local.md` ignore lines alone.
- In `CLAUDE.md`: remove the tree-sitter-typescript runtime probe (Task 5 restores it), keeping the `uv run instinct --version` probe and adding a Python-grammar-only tree-sitter probe; change the three requirement citations so none is a bare `FR-<n>` (zero network → `PZA-FR-13`, language-neutral boundary → `PZA-FR-5`, documentation standard → `PZA-FR-2`); keep `default_branch: master`.
- In `.github/workflows/ci.yml`: run the `CLAUDE.md` lint command (ruff check, ruff format check, mypy), `uv build`, the tests and every runtime probe listed in `CLAUDE.md`.

**Acceptance:**
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0
- `uv run instinct --version` exits 0
- `uv run pytest tests/test_cli_version.py -q --no-cov` exits 0
- `uv run pytest -q --no-cov` exits 0
- `uv build` exits 0
- `git ls-files --error-unmatch CLAUDE.md` exits 0
- `rg -q '^default_branch: master$' CLAUDE.md` exits 0
- `rg -n '\bFR-[0-9]+' CLAUDE.md | rg -v 'PZA-FR-[0-9]+'` prints nothing
- `rg -q 'mypy src' .github/workflows/ci.yml && rg -q 'ruff format --check' .github/workflows/ci.yml && rg -q 'instinct --version' .github/workflows/ci.yml && rg -q 'uv build' .github/workflows/ci.yml` exits 0

## Task 2: Migrate locked decisions to numbered ADRs

```yaml
depends_on: []
write_scope:
  - docs/decisions/**
milestone_end: false
```

Serves PZA-FR-1. Create one ADR per locked decision D1 to D10 in `docs/01-locked-decisions.md`, as `docs/decisions/ADR-001-<slug>.md` to `ADR-010-<slug>.md`, each carrying the decision, its rationale and a pointer back to its source heading. Create `docs/decisions/INDEX.md` listing all ten with number, title and file link. Copy meaning faithfully; do not add new decisions. `docs/01` to `docs/05` stay unedited.

**Acceptance:**
- `test -f docs/decisions/INDEX.md` exits 0
- `ls docs/decisions/ADR-00*.md docs/decisions/ADR-010-*.md | wc -l` prints `10`
- `for n in 001 002 003 004 005 006 007 008 009 010; do rg -q "ADR-$n" docs/decisions/INDEX.md || exit 1; done` exits 0
- `git diff --quiet master -- docs/01-locked-decisions.md docs/02-prd.md docs/03-executive-summary.md docs/04-architecture-spec.md docs/05-metric-catalog.md` exits 0

## Task 3: Key the adapter registry by extension and route all parsing through it

```yaml
depends_on: [1]
write_scope:
  - src/savviety_instinct/parse/adapter.py
  - src/savviety_instinct/parse/__init__.py
  - src/savviety_instinct/parse/python.py
  - src/savviety_instinct/analyze/pipeline.py
  - src/savviety_instinct/analyze/persistence.py
  - tests/test_parse_adapter.py
  - tests/test_analyze_pipeline.py
  - tests/test_analyze_persistence.py
milestone_end: false
```

Serves PZA-FR-3. The existing suite is the characterization baseline for `instinct run`; it must pass unchanged in behaviour before and after. Write failing tests first in `tests/test_parse_adapter.py`:

- `get_adapter(".py")` returns the Python adapter, and an unregistered extension raises `ValueError` naming the supported extensions.
- Registering a second adapter that claims an already-claimed extension raises at registration (import) time.
- Each adapter exposes its grammar name and its tuple of extensions.

Then: add `name` and `extensions` to the `LanguageAdapter` protocol; key `_REGISTRY` by extension; change `get_adapter` to take an extension; expose the set of registered extensions. Extract the duplicated artifact-building loop and `_module_ast_hash` from `pipeline.py` and `persistence.py` into one shared function in `pipeline.py` that both call. Replace direct `PYTHON_ADAPTER` use in both modules with `get_adapter(path.suffix)`, take the artifact language from `ParseResult.language`, and make `_discover_files` enumerate files by registered extension. No metric value and no stored row may change.

**Acceptance:**
- `uv run pytest tests/test_parse_adapter.py tests/test_analyze_pipeline.py tests/test_analyze_persistence.py -q --no-cov` exits 0
- `uv run pytest -q --no-cov` exits 0
- `rg -n 'PYTHON_ADAPTER' src/savviety_instinct/analyze` prints nothing
- `rg -c 'def _module_ast_hash' src/savviety_instinct | wc -l` prints `1`
- `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; assert get_adapter('.py').language.value == 'python'"` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 4: Apply the docstring standard to every existing module

```yaml
depends_on: [3]
write_scope:
  - src/savviety_instinct/**
  - tests/test_docstring_standard.py
milestone_end: true
```

Serves PZA-FR-2. Write `tests/test_docstring_standard.py` first. Using the standard-library `ast` module it walks every `.py` file under `src/savviety_instinct/` and asserts:

- every module, every public class (including dataclasses and protocols) and every public function or method (name not starting with `_`) has a docstring;
- every such docstring contains `Serves ` followed by at least one citation;
- every citation in `src/` is either `PZA-FR-<n>` with n from 1 to 14, or an `FR-<n>` or `NFR-<n>` number that appears in `docs/02-prd.md`.

Then write or extend the docstrings so the test passes. Each docstring explains why the code is shaped as it is (invariants, tradeoffs), not what its name already says. Rationale that is not stated in `docs/01-locked-decisions.md` or `docs/04-architecture-spec.md` carries the `[inferred]` marker. Change docstrings only; no behaviour changes.

**Acceptance:**
- `uv run pytest tests/test_docstring_standard.py -q --no-cov` exits 0
- `uv run pytest -q --no-cov` exits 0
- `rg -q '\[inferred\]' src/savviety_instinct` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0
- `uv run instinct --version` exits 0

## Task 5: Add the tree-sitter-typescript dependency and restore its probe

```yaml
depends_on: [4]
write_scope:
  - pyproject.toml
  - uv.lock
  - CLAUDE.md
  - .github/workflows/ci.yml
milestone_end: false
```

Serves PZA-FR-4. Run `uv add tree-sitter-typescript` with a version that loads under the existing `tree-sitter>=0.22,<0.24` pin, and add `tree_sitter_typescript` to the mypy `ignore_missing_imports` override. Restore the full three-grammar runtime probe in `CLAUDE.md` exactly as the first acceptance bullet below writes it, and make CI run it. If no release loads under the existing pins, stop and report; do not change the `tree-sitter` or `tree-sitter-python` pins.

**Acceptance:**
- `uv run python -c "import tree_sitter, tree_sitter_python, tree_sitter_typescript; from tree_sitter import Language, Parser; Parser(Language(tree_sitter_python.language())); Parser(Language(tree_sitter_typescript.language_typescript())); Parser(Language(tree_sitter_typescript.language_tsx()))"` exits 0
- `rg -q 'language_tsx' CLAUDE.md` exits 0
- `rg -q 'tree_sitter_typescript' .github/workflows/ci.yml` exits 0
- `rg -q '"tree-sitter>=0.22,<0.24"' pyproject.toml && rg -q '"tree-sitter-python==0.23.\*"' pyproject.toml` exits 0
- `uv run pytest -q --no-cov` exits 0
- `uv build` exits 0

## Task 6: Add the TypeScript cognitive rule table

```yaml
depends_on: [4]
write_scope:
  - src/savviety_instinct/core/cognitive_rules/typescript.yaml
  - src/savviety_instinct/analyze/rules.py
  - tests/test_analyze_rules.py
milestone_end: false
```

Serves PZA-FR-5. Write failing tests first: `load_cognitive_rules(Language.TYPESCRIPT)` returns a rule for every `ControlFlowNodeKind`, and the Python table is byte-for-byte unchanged. Add `core/cognitive_rules/typescript.yaml` (`language: typescript`) covering all existing kinds, and map it in `_LANG_TO_FILENAME`. Under the control-flow-kinds decision, `switch` arrives as `MATCH` with `CASE` children, `do…while` as `WHILE`, and `catch` as `EXCEPT`; set the TypeScript increments for those kinds to Sonar cognitive-complexity semantics and document the choice in the YAML header. Add no enum member.

**Acceptance:**
- `uv run pytest tests/test_analyze_rules.py -q --no-cov` exits 0
- `uv run python -c "from savviety_instinct.analyze.rules import load_cognitive_rules; from savviety_instinct.core.types import Language; from savviety_instinct.parse.types import ControlFlowNodeKind; r = load_cognitive_rules(Language.TYPESCRIPT); assert set(r.increments) == set(ControlFlowNodeKind)"` exits 0
- `git diff --quiet master -- src/savviety_instinct/core/cognitive_rules/python.yaml` exits 0
- `uv run python -c "from savviety_instinct.parse.types import ControlFlowNodeKind; assert len(ControlFlowNodeKind) == 12"` exits 0

## Task 7: Implement and register the typescript and tsx adapters

```yaml
depends_on: [5, 6]
write_scope:
  - src/savviety_instinct/parse/typescript.py
  - src/savviety_instinct/parse/adapter.py
  - src/savviety_instinct/parse/__init__.py
  - src/savviety_instinct/analyze/pipeline.py
  - tests/fixtures/typescript/**
  - tests/test_parse_typescript.py
  - tests/test_parse_adapter.py
milestone_end: false
```

Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6. Write fixtures and failing tests first, then `parse/typescript.py` with two adapter singletons sharing one implementation: `typescript` (`.ts`, `.mts`, `.cts`; `language_typescript()` grammar) and `tsx` (`.tsx`; `language_tsx()` grammar). Both report `Language.TYPESCRIPT`. Register both in `parse/adapter.py`. File discovery skips any file whose name ends `.d.ts`.

The adapters project TypeScript into the existing `ParseResult`:

- Function: each named function declaration, method, generator, and named arrow or function expression (`const f = () => …`, `export const POST = async () => …`). Anonymous callbacks produce no Function; their statements, control flow and identifiers count toward the enclosing Function.
- Class: each class and abstract class, with its method qualified names.
- Control flow mapped to existing kinds only, per the closed decision (`if`/`else if`/`else`, `for` family, `while` and `do…while`, `try`/`catch`, `switch`/`case`/`default`, ternary, `&&`/`||`/`??` sequences).
- Statement count, identifier names, delegation kind, call sites and line count, with the same meanings as the Python adapter.
- Shape hash through `parse/hashing.py`, invariant to identifier and literal renaming.

Fixtures under `tests/fixtures/typescript/`: TSX component with JSX elements, generics, decorators, async/await, nested arrow closures, `switch` with fallthrough, `??` chains, a `.d.ts` file, and a malformed file. `tests/test_parse_typescript.py` covers: one Function per named form listed above; no Function for an anonymous callback; classes and abstract classes; each control-flow mapping; delegation kinds; valid TSX yields no `ParseError`; the malformed file yields a `SYNTAX` error with partial output. `tests/test_parse_adapter.py` adds: `.ts`, `.mts`, `.cts` resolve to `typescript`; `.tsx` resolves to `tsx`; `.js` has no adapter; discovery of a temp tree returns no `.d.ts` and no `.js` file.

**Acceptance:**
- `uv run pytest tests/test_parse_typescript.py tests/test_parse_adapter.py -q --no-cov` exits 0
- `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; a = {e: get_adapter(e) for e in ('.ts', '.mts', '.cts', '.tsx')}; assert a['.ts'].name == a['.mts'].name == a['.cts'].name == 'typescript'; assert a['.tsx'].name == 'tsx'; assert all(x.language.value == 'typescript' for x in a.values())"` exits 0
- `uv run python -c "from savviety_instinct.parse.adapter import get_adapter; get_adapter('.js')"` exits non-zero
- `rg -n 'import subprocess|from subprocess|shutil\.which' src/savviety_instinct/parse/typescript.py` prints nothing
- `uv run pytest -q --no-cov` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 8: Prove TypeScript rename invariance and metric coverage

```yaml
depends_on: [7]
write_scope:
  - tests/test_parse_typescript_properties.py
  - tests/integration/test_typescript_metrics.py
milestone_end: true
```

Serves PZA-FR-5 and PZA-FR-6. Tests only, mirroring the existing Python property and integration tests:

- `tests/test_parse_typescript_properties.py` (hypothesis): for every fixture under `tests/fixtures/typescript/` except the malformed and `.d.ts` files, consistently renaming all local identifiers leaves each Function's shape hash, statement count, cyclomatic, cognitive, npath and max-nesting values unchanged, for both `.ts` and `.tsx` sources.
- `tests/integration/test_typescript_metrics.py`: running the pipeline over the TypeScript fixtures yields a value from each of the nine registered metrics; a TSX fixture reports no syntax error; Python fixture metric values equal their values on `master`.

If a test exposes an adapter defect, the fix belongs to Task 7's files and is reported as a finding, not patched here.

**Acceptance:**
- `uv run pytest tests/test_parse_typescript_properties.py tests/integration/test_typescript_metrics.py -q --no-cov` exits 0
- `uv run pytest -q --no-cov` exits 0
- `git diff master -- src/savviety_instinct/analyze/metrics | rg '^[+-]\s+version: str'` prints nothing
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 9: Pin the size-check reference commits

```yaml
depends_on: [8]
write_scope:
  - scripts/size_check.py
milestone_end: false
```

Serves PZA-FR-14. Create `scripts/size_check.py`, a standalone script that is never imported by `src/` or by pytest. In this task it holds a constant mapping of the three reference repositories (psf/requests, pallets/click, encode/httpx) to a full 40-character commit SHA each, resolved today from each repository's default branch with `git ls-remote`, and a `--list` flag that prints `<repo> <sha>` per line. Task 14 adds the measurement.

**Acceptance:**
- `uv run python scripts/size_check.py --list | wc -l` prints `3`
- `uv run python scripts/size_check.py --list | rg -c '^(requests|click|httpx) [0-9a-f]{40}$'` prints `3`
- `rg -n 'size_check' src tests` prints nothing

## Task 10: Extract swallowed-exception counts and doc quality in both languages

```yaml
depends_on: [8]
write_scope:
  - src/savviety_instinct/parse/types.py
  - src/savviety_instinct/parse/doc_quality.py
  - src/savviety_instinct/parse/python.py
  - src/savviety_instinct/parse/typescript.py
  - src/savviety_instinct/parse/__init__.py
  - tests/test_parse_silent_exceptions.py
  - tests/test_parse_doc_quality.py
  - tests/fixtures/python/zombie/**
  - tests/fixtures/typescript/zombie/**
milestone_end: false
```

Serves PZA-FR-7. Write failing tests first. Add `DocQualityKind` (`missing`, `parrot`, `reasoned`), `silent_exception_count: int = 0` on `FunctionDefNode`, and `doc_quality: DocQualityKind = DocQualityKind.MISSING` on `FunctionDefNode` and `ClassDefNode`. Put the language-neutral parrot classifier in `parse/doc_quality.py` (a pure function over doc text, symbol name and parameter names, following the Parrot arithmetic decision); both adapters call it with the Python docstring or the TypeScript JSDoc/leading doc comment.

A handler (`except` or `catch`) counts when its body does not re-raise, throw or exit and is empty, `pass`, only logging calls (`print`, `console.*`, or a logger method), or a return of `None`, `null`, `undefined`, `{}`, `[]` or `false`. Handlers inside nested functions do not count toward the outer Function.

`tests/test_parse_silent_exceptions.py`, parametrized over both languages: empty, `pass` (Python), log-only and empty-value-return handlers each count 1; handlers that re-raise or throw, assign a default, or record the error count 0; a handler in a nested function counts toward the nested function only. `tests/test_parse_doc_quality.py`: exactly 70% overlap is `PARROT`; one word under is `REASONED`; a doc citing `PZA-FR-3` is `REASONED` at 100% overlap; a doc of only stopwords and tags is `PARROT`; no doc is `MISSING`; the same cases hold for Functions and Classes in both languages.

**Acceptance:**
- `uv run pytest tests/test_parse_silent_exceptions.py tests/test_parse_doc_quality.py -q --no-cov` exits 0
- `uv run python -c "from savviety_instinct.parse.types import DocQualityKind; assert [k.value for k in DocQualityKind] == ['missing', 'parrot', 'reasoned']"` exits 0
- `uv run pytest -q --no-cov` exits 0
- `git diff master -- src/savviety_instinct/analyze/metrics | rg '^[+-]\s+version: str'` prints nothing
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 11: Compute the Zombie Index, sub-scores, bands and hotspots

```yaml
depends_on: [10]
write_scope:
  - src/savviety_instinct/report/**
  - tests/test_report_zombie.py
  - tests/test_report_zombie_properties.py
milestone_end: false
```

Serves PZA-FR-8 and PZA-FR-9. Write failing tests first. `report/zombie.py` defines frozen `SubScore`, `Hotspot`, `ZombieReport`, the `SeverityBand` enum, the weight, ceiling and threshold constants, and `compute(parse_results, metrics) -> ZombieReport` as specified in the AERS Data Models and Public Interface sections and PRD PZA-FR-8 and PZA-FR-9. It operates only on `ParseResult`, `FunctionDefNode`, `ClassDefNode` and metric values, never on tree-sitter nodes, reads no clock and performs no I/O.

- Five sub-scores in the fixed order `swallowed_pulse`, `cognitive_black_holes`, `clone_sprawl`, `undocumented_complexity`, `ravioli_bimodal`, each `min(1, share ÷ ceiling)` rounded to three decimals for output, 0 when nothing is eligible.
- Clone groups: two or more Functions of one Language with the same shape hash, each with 5 or more statements.
- Index per the Index arithmetic decision; `zombie_index` and `band` are `None` when no Function is scored.
- Hotspots: at most one per Function or Class, only symbols tripping at least one of `swallowed`, `black_hole`, `clone`, `undocumented`; ordered by signal count descending, cognitive complexity descending (0 for a Class), then file path, line, qualified name; truncated to `top`; each with a remediation hint.

`tests/test_report_zombie.py`: a constants test asserting weights 25, 25, 20, 15, 15, ceilings 0.10, 0.10, 0.20, 1.00, 0.50 and thresholds cognitive > 25, npath > 200, delegation > 0.40, bimodality > 0.555; weights total 100; bands at 19/20, 44/45 and 69/70; index arithmetic on hand-computed cases including rounding at .5; each sub-score's eligibility and trip rule; ceiling cap at 1; two same-shape 5-statement functions with different names form one group, a 4-statement pair forms none, and a Python and a TypeScript function with equal hash never share a group; no two hotspots share a symbol; a two-signal symbol outranks a one-signal symbol of any size; exactly five sub-scores; empty input gives `None` index and no hotspots. `tests/test_report_zombie_properties.py` (hypothesis): the index is always a whole number from 0 to 100, and `compute` on the same inputs in shuffled order returns an equal report.

**Acceptance:**
- `uv run pytest tests/test_report_zombie.py tests/test_report_zombie_properties.py -q --no-cov` exits 0
- `rg -n 'tree_sitter|import time|datetime|import socket|open\(' src/savviety_instinct/report` prints nothing
- `uv run pytest -q --no-cov` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 12: Add the `instinct zombie` command

```yaml
depends_on: [11]
write_scope:
  - src/savviety_instinct/cli/app.py
  - src/savviety_instinct/cli/zombie.py
  - tests/test_cli_zombie.py
  - tests/test_no_network.py
milestone_end: false
```

Serves PZA-FR-10, PZA-FR-11 and PZA-FR-13. Write failing tests first. Add `instinct zombie [PATH] [--format rich|json] [--top INT] [--lang LANGS] [--fail-above INT]` (`PATH` default `.`, `--top` default 10, `--lang` a comma list of `python`, `typescript` defaulting to both, `--fail-above` 0 to 100). Scan logic lives in `cli/zombie.py`; `app.py` only registers the command.

- Discovery walks the path for `.py`, `.ts`, `.mts`, `.cts`, `.tsx` in sorted order, skipping `node_modules/`, `.next/`, `dist/`, `build/`, `.venv/` and `*.d.ts`. It needs no `.instinct/` directory, no config file and no git, and does not use the `instinct run` suppress list.
- Each file is parsed through the registry, metrics are computed in memory, and `report.zombie.compute` is called. Nothing is stored; no file is written anywhere.
- JSON goes to stdout with the keys, order and null rules of the AERS Public Interface section; `scan_root` echoes the argument as typed; file paths are relative to the scan root with forward slashes; `heuristic` is `true`. The rich format shows the index, band, five sub-scores, counts, the hotspot table and a line labelling the index a heuristic; with nothing scored it says nothing was found.
- Exit codes per the Exit codes decision. A missing path and an unknown `--lang` value are usage errors.

`tests/test_cli_zombie.py` uses typer's `CliRunner` and `tmp_path`: JSON key set and order; relative forward-slash paths; `--top` limits hotspots; `--lang python` excludes TypeScript files and the reverse; skip-list directories and `.d.ts` are not scanned; two runs give byte-identical JSON containing no absolute path; empty folder prints no index, exits 0 without `--fail-above` and exits 1 with `--fail-above 100`; index above the threshold exits 1, at or below exits 0; missing path exits 2; a recursive snapshot of names, sizes and content hashes of the scanned tree is identical before and after; a file with a syntax error is counted in `files_with_errors` and still scored. `tests/test_no_network.py` gains a case that runs `zombie` on a temp tree with sockets blocked.

**Acceptance:**
- `uv run pytest tests/test_cli_zombie.py tests/test_no_network.py -q --no-cov` exits 0
- `uv run instinct zombie tests/fixtures --format json | uv run python -c "import json, sys; d = json.load(sys.stdin); assert list(d)[:6] == ['tool_version', 'scan_root', 'languages', 'heuristic', 'zombie_index', 'band']; assert len(d['sub_scores']) == 5; assert d['scan_root'] == 'tests/fixtures'"` exits 0
- `a=$(uv run instinct zombie tests/fixtures --format json | sha256sum); b=$(uv run instinct zombie tests/fixtures --format json | sha256sum); test "$a" = "$b"` exits 0
- `d=$(mktemp -d); uv run instinct zombie "$d" && { uv run instinct zombie "$d" --fail-above 100; test $? -eq 1; }` exits 0
- `uv run instinct zombie /nonexistent-path-for-instinct` exits 2
- `uv run instinct run --help` exits 0
- `uv run pytest -q --no-cov` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 13: Pass the self-audit gate and wire it into CI

```yaml
depends_on: [12]
write_scope:
  - src/savviety_instinct/**
  - tests/test_docstring_standard.py
  - tests/test_self_audit.py
  - .github/workflows/ci.yml
milestone_end: false
```

Serves PZA-FR-2 and PZA-FR-12. Extend `tests/test_docstring_standard.py`: parse every file under `src/savviety_instinct/` with the Python adapter and assert every public Function and Class has `doc_quality` `REASONED`. Add `tests/test_self_audit.py`, which runs `zombie src/ --fail-above 19 --format json` through `CliRunner` and asserts exit code 0 and band `HEALTHY`. Run `uv run instinct zombie src/` and, if the index exceeds 19 or either test fails, fix the reported source (document complex symbols, remove swallowed handlers, split black-hole functions, merge clones) per the Self-audit remedy decision. Behaviour of existing commands must not change. Add `uv run instinct zombie src/ --fail-above 19` as a CI step.

**Acceptance:**
- `uv run instinct zombie src/ --fail-above 19` exits 0
- `uv run pytest tests/test_docstring_standard.py tests/test_self_audit.py -q --no-cov` exits 0
- `rg -q 'instinct zombie src/ --fail-above 19' .github/workflows/ci.yml` exits 0
- `uv run pytest tests/test_report_zombie.py -q --no-cov` exits 0
- `uv run pytest -q --no-cov` exits 0
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0

## Task 14: Run and record the size check

```yaml
depends_on: [9, 12]
write_scope:
  - scripts/size_check.py
  - docs/size-check.md
milestone_end: false
```

Serves PZA-FR-14. Complete `scripts/size_check.py`: for each pinned repository, shallow-fetch the pinned commit into a temporary directory outside the repo, run `instinct zombie <clone> --format json --top 10`, compute the 10 largest Functions by statement count over the same files, and count how many of the top-10 hotspots are among them. Print one line per repository (`<repo> <sha> overlap=<n> PASS|FAIL`, PASS when n ≤ 5) and exit 0 only when all three pass. Run it once and record the output, the date and the tool version in `docs/size-check.md`, together with one sentence stating that the index is a heuristic. Record the result whether it passes or fails; per the Size check decision, do not change weights, ceilings, ranking or the check to make it pass. The script uses the network only through `git`; nothing under `src/` changes.

**Acceptance:**
- `test -f docs/size-check.md` exits 0
- `rg -c '^.*(requests|click|httpx) [0-9a-f]{40} overlap=[0-9]+ (PASS|FAIL)' docs/size-check.md` prints `3`
- `uv run python scripts/size_check.py --list | wc -l` prints `3`
- `rg -n 'size_check' src tests` prints nothing

## Task 15: Verify the full contract and record traceability

```yaml
depends_on: [13, 14]
write_scope:
  - docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md
milestone_end: true
```

Serves PZA-FR-1 to PZA-FR-14. Write `docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md`: one row per PRD acceptance criterion (23 rows, in PRD order) naming the test case or command that proves it and its observed result, plus one row per AERS Definition of Done item. The size-check row copies the recorded overlap counts and states PASS or FAIL plainly. Change no other file; a criterion that is not met is reported as a finding, not edited around.

**Acceptance:**
- `uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src` exits 0
- `uv build` exits 0
- `uv run pytest` exits 0
- `uv run python -c "import tree_sitter, tree_sitter_python, tree_sitter_typescript; from tree_sitter import Language, Parser; Parser(Language(tree_sitter_python.language())); Parser(Language(tree_sitter_typescript.language_typescript())); Parser(Language(tree_sitter_typescript.language_tsx()))"` exits 0
- `uv run instinct --version` exits 0
- `uv run instinct zombie src/ --fail-above 19` exits 0
- `git diff --quiet master -- src/savviety_instinct/storage/migrations` exits 0
- `git diff --quiet master -- docs/01-locked-decisions.md docs/02-prd.md docs/03-executive-summary.md docs/04-architecture-spec.md docs/05-metric-catalog.md` exits 0
- `git diff master -- src/savviety_instinct/analyze/metrics | rg '^[+-]\s+version: str'` prints nothing
- `rg -n 'import (httpx|requests|aiohttp)|urllib\.request' src/savviety_instinct` prints nothing
- `rg -c '^\| ' docs/plans/2026-11-29-polyglot-zombie-alignment-traceability.md` prints a number of at least `29`
