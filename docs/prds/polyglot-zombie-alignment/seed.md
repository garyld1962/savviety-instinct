# Seed Specification: Savviety Instinct — Paradigm Alignment, TypeScript Adapter & Zombie Report

**Target Repository:** `garyld1962/savviety-instinct`
**Workflow Entry Point:** `/prd-create --seed docs/prds/polyglot-zombie-alignment/seed.md` (followed by `/prd-validate` -> `/execute-prd` -> `/execute-plan`)
**Date:** 2026-11-29
**Owner:** Gary Davidson

---

## 1. Thesis & Strategic Intent

**Savviety Instinct** is for independent developers and technical leads who want an objective, local-first X-ray for **Zombie Code** — unlike traditional linters (`ruff`, `eslint`, `tsc`) that pass syntactically valid spaghetti, Instinct parses concrete syntax trees via `tree-sitter` to measure cognitive opacity, ravioli fragmentation, swallowed exceptions, parrot documentation, and structural clone sprawl across both Python and TypeScript/TSX codebases.

This initiative accomplishes two tightly coupled goals in deliberate sequence:
1. **Eat Our Own Cooking First (Paradigm Alignment):** Bring the existing Slice 1–4b codebase (`src/savviety_instinct/` and `docs/`) into 100% compliance with the November 2026 **Savviety Skills** delivery paradigm (`CLAUDE.md ## Commands`, `ONTOLOGY.md`, `AERS.md`, `docs/decisions/` ADRs, and reasoning-first Python docstrings with `Serves FR-<n>` and `[inferred]` honesty markers) so Instinct scores **Healthy** under its own rules and passes `/code-review-professional` at `senior`+ grade.
2. **Polyglot TypeScript + Zombie Diagnostic (`instinct zombie`):** Add first-class `tree-sitter-typescript` (`.ts` and `.tsx`) support behind the existing `LanguageAdapter` boundary and complete the reserved `report/` slice with a zero-config `instinct zombie <path>` subcommand that scans any local Python or TypeScript repository without requiring prior `instinct init`.

---

## 2. Current Codebase Baseline (Grounded Facts for `/prd-create`)

Agents seeding the PRD should verify rather than re-discover these existing facts in `savviety-instinct`:
- **Package & Toolchain:** Python `>=3.12`, managed via `uv` (`pyproject.toml` + `uv.lock`), strict `mypy`, `ruff`, `pytest` + `hypothesis`, `rich>=13.9`, `blake3>=0.4`, `sqlalchemy>=2.0`, `alembic>=1.14`, `tree-sitter>=0.23`.
- **Implemented Slices:**
  - `parse/`: `LanguageAdapter` protocol (`adapter.py`), `ParseResult` / `FunctionDefNode` / `ClassDefNode` / `ControlFlowNode` / `ImportNode` / `CallSiteNode` (`types.py`), shape-invariant `blake3` s-expression hashing (`hashing.py`), and full Python adapter (`python.py`).
  - `analyze/metrics/`: Nine registered metrics (`cyclomatic_complexity`, `cognitive_complexity`, `npath_complexity`, `max_nesting_depth`, `statement_count`, `identifier_quality`, `median_function_length`, `function_length_bimodality`, `trivial_delegation_ratio`).
  - `storage/`: SQLite persistence (`sqlite_store.py`), Alembic migration `001_initial_schema.py`, content-fingerprint skip logic (`fingerprint.py`).
  - `cli/app.py`: Implements `init`, `run`, and `--version`; `report`, `trends`, `suggest`, `curate`, and `mcp` are currently stubbed via `_reserved()` exiting with code `2`.
- **Current Paradigm Gaps Against Savviety Skills:**
  1. Missing root `CLAUDE.md` with `_internal/repo-delivery` `## Commands` and `runtime_probes`.
  2. Legacy `docs/01-locked-decisions.md` through `docs/05-metric-catalog.md` predate the `docs/prds/<slug>/{PRD,ONTOLOGY,AERS,UBIQUITOUS_LANGUAGE}.md` and `docs/decisions/` ADR index layout.
  3. Existing Python modules and classes in `src/savviety_instinct/` contain sparse or descriptive ("what", not "why") docstrings and zero `FR-<n>` citations.
  4. Only `PythonAdapter` is registered in `analyze/pipeline.py` and `config/models.py` (`languages: list[str] = ["python"]`).
  5. `src/savviety_instinct/report/__init__.py` is a 64-byte placeholder stub.

---

## 3. Core Domain Vocabulary (Seed for `ONTOLOGY.md` & `UBIQUITOUS_LANGUAGE.md`)

- **Zombie Code:** Live production code that executes requests and mutates state while neither the human developer nor an AI model understands why it was structured that way. *(Never substitute "Orphan Code", which denotes dead/unreachable code.)*
- **Source File:** A tracked repository file mapped by extension (`.py` -> `python`, `.ts` -> `typescript`, `.tsx` -> `tsx`) to exactly one `LanguageAdapter`.
- **Language Adapter:** A pure, deterministic parser implementing `LanguageAdapter` that transforms raw `bytes` into a language-neutral `ParseResult` without leaking `tree_sitter` C-extension nodes downstream.
- **Swallowed Pulse (`SilentExceptionSite`):** An exception catch handler (`except` in Python; `catch` in TypeScript/TSX) whose body neither re-raises/throws, returns a typed error/result value, nor terminates control flow — allowing corrupted execution to shuffle forward silently.
- **Parrot Docstring (`DocQualityKind`):** A docstring or JSDoc/TSDoc comment whose non-stopword vocabulary overlaps `>= 70%` with the target symbol and parameter identifiers and contains no design rationale or requirement/ADR reference (`MISSING`, `PARROT`, `REASONED`).
- **Structural Clone Group:** Two or more non-trivial `FunctionDefNode`s (`statement_count >= 5`) across a repository that share an identical shape-invariant `ast_hash` (demonstrating copy-paste/context-drift duplication regardless of renamed identifiers).
- **Zombie Index:** A deterministic `0..100` composite repository score computed from five bounded sub-scores: Cognitive Black Holes, Swallowed Pulse Density, Structural Clone Sprawl, Parrot/Missing Reasoning Docs on Complex Symbols, and Ravioli/Bimodal Module Split.
- **Ephemeral Scan:** An in-memory analysis pass (`instinct zombie <path>`) over any target directory that requires no `.instinct/` directory, writes zero files into the target repository unless `--output <file>` is requested, and enforces the zero-network guarantee.

---

## 4. Scope Breakdown & Functional Requirements Seed (`FR-1` to `FR-11`)

### Milestone 1: Savviety Skills Paradigm Alignment (Fix Current Codebase First)

- **FR-1 (Repository Delivery Contract & ADR Migration):** Establish root `CLAUDE.md` with exact `uv` commands and native `tree-sitter` ABI `runtime_probes` (catching wheel/ABI mismatches between `tree-sitter` `0.26+`/`0.27` and grammar wheels at gate time). Extract locked architectural choices from `docs/01-locked-decisions.md` into numbered ADRs under `docs/decisions/` with `docs/decisions/INDEX.md` while preserving existing `docs/01..05` as historical design references.
- **FR-2 (Python Documentation Standard & `[inferred]` Backfill):** Audit and upgrade module, class, protocol, and public function docstrings across `src/savviety_instinct/` to comply with `domain-review/standards/python.md`:
  - State design reasoning, invariants, and boundaries rather than restating symbol names.
  - Cite `Serves FR-<n>` and link relevant ADRs in `docs/decisions/`.
  - Prefix any post-hoc rationale not explicitly stated in `docs/01-locked-decisions.md` or `docs/04-architecture-spec.md` with `[inferred]`.
- **FR-3 (Adapter Registry Refactor):** Replace the hardcoded `PythonAdapter()` instantiation in `analyze/pipeline.py` with a deterministic `AdapterRegistry` mapping file extensions (`.py`, `.ts`, `.tsx`) and canonical language keys (`python`, `typescript`, `tsx`) to their respective `LanguageAdapter` instances, excluding generated/vendor paths (`node_modules/`, `.next/`, `dist/`, `build/`, `.venv/`, `*.d.ts`).

### Milestone 2: TypeScript & TSX Language Adapter (`tree-sitter-typescript`)

- **FR-4 (Dependency & Dual-Grammar Initialization):** Add `tree-sitter-typescript>=0.23.2` to `pyproject.toml` and `uv.lock`. Support both `language_typescript()` (for `.ts`, `.mts`, `.cts`) and `language_tsx()` (for `.tsx`, ensuring JSX elements `<Component prop={x} />` never trigger false `has_syntax_errors` flags). *(Exclude `.d.ts` ambient declaration files by default because ambient declarations contain type signatures without executable bodies.)*
- **FR-5 (TypeScript AST -> `ParseResult` Projection):** Implement `src/savviety_instinct/parse/typescript.py` (`TypeScriptAdapter` and `TsxAdapter`) projecting TypeScript syntax into existing `ParseResult` nodes so all nine existing metrics run unchanged:
  - **Functions & Methods:** Extract `function_declaration`, `method_definition`, `generator_function_declaration`, and named `lexical_declaration` / `variable_declarator` holding `arrow_function` or `function_expression` (including exported React components and Next.js route handlers like `export const POST = async (req) => ...`).
  - **Classes:** Extract `class_declaration` and `abstract_class_declaration` into `ClassDefNode` with base heritage clauses.
  - **Control Flow (`core/cognitive_rules/typescript.yaml`):** Map `if_statement`, `else_clause`, `ternary_expression`, `switch_statement` / `switch_case`, `for_statement`, `for_in_statement` (`for..in` and `for..of`), `while_statement`, `do_statement`, `try_statement`, `catch_clause`, binary logical chains (`&&`, `||`, `??` sequence handling matching Sonar cognitive rules), and recursion.
  - **Delegation Kind:** Classify single-return pass-through arrow/function wrappers (`RETURN_PASSTHROUGH`, `ASSIGN_DELEGATE`, `WRAPPER_NO_TRANSFORM`) so `trivial_delegation_ratio` works identically on TypeScript service/controller layers.
  - **Imports & Calls:** Extract ESM `import_statement`, dynamic `import()`, and `call_expression` into `ImportNode` and `CallSiteNode` for `graph/builder.py`.
- **FR-6 (TypeScript Differential, Property & Adversarial Tests):** Mirror Python's verification rigor with `tests/fixtures/typescript/` (covering TSX components, generics, decorators, async/await, nested arrow closures, `switch` fallthrough, `??` chains, `.d.ts` skip behavior, and malformed syntax recovery) plus shape-invariance tests proving variable renaming in `.ts`/`.tsx` preserves `ast_hash` and all structural metrics.

### Milestone 3: Zombie Signal Extraction & `instinct zombie` Report

- **FR-7 (AST Zombie Signals on `ParseResult`):** Extend `FunctionDefNode` and `ClassDefNode` (with backwards-compatible defaults and Alembic migration `002_zombie_signals.py` if persisted, plus pure in-memory support) with two deterministic structural fields extracted in both `python.py` and `typescript.py`:
  1. `silent_exception_count: int`: Count of `except_clause` / `catch_clause` blocks within the function (excluding nested function scopes) that contain no re-raise/throw (`raise_statement` / `throw_statement`), no `sys.exit` / `process.exit` / `return` of an explicit error object/Result, and either `pass`, empty block `{}`, bare `console.log`/`console.error`/`print`, or literal fallback return (`None`, `null`, `undefined`, `{}`, `[]`, `false`).
  2. `doc_quality: DocQualityKind` (`MISSING`, `PARROT`, `REASONED`): Extracted from Python docstrings and leading JSDoc/TSDoc `/** ... */` comments immediately preceding declarations. Classifies as `PARROT` when `< 6` non-identifier tokens remain after stripping symbol/parameter tokens and standard boilerplate tags (`@param`, `@returns`), and `REASONED` otherwise.
- **FR-8 (Deterministic Zombie Index & Hotspot Ranking):** Implement `src/savviety_instinct/report/zombie.py` computing a reproducible `0..100` **Zombie Index** with four severity bands (`0–19 HEALTHY`, `20–44 DRIFTING`, `45–69 INFECTED`, `70–100 CRITICAL — 90-DAY WALL RISK`) from five normalized sub-scores:
  1. **Swallowed Pulse (25%):** Density of `silent_exception_count` across functions with `statement_count >= 3`.
  2. **Cognitive Black Holes (25%):** Proportion and tail severity of functions exceeding `cognitive_complexity > 25` or `npath_complexity > 200`.
  3. **Structural Clone Sprawl (20%):** Share of non-trivial functions (`statement_count >= 5`) participating in duplicate `ast_hash` groups (`count >= 2`).
  4. **Undocumented / Parrot Complexity (15%):** Percentage of complex functions (`cognitive_complexity >= 15`) or multi-method classes whose `doc_quality` is `MISSING` or `PARROT`.
  5. **Ravioli & Bimodal Split (15%):** Proportion of modules breaching `trivial_delegation_ratio > 0.40` or `function_length_bimodality > 0.555`.
  - Also emit a deterministically sorted **Top N Hotspots** list (`file_path`, `line`, `qualname`, `language`, contributing signals, and concrete remediation hint).
- **FR-9 (`instinct zombie` Zero-Config CLI & JSON Output):** Wire `instinct zombie [PATH]` (default `.`) in `cli/app.py` (and keep `instinct report --zombie` as an alias over stored SQLite runs):
  - Runs ephemerally on *any* target directory without requiring `.instinct/config.yaml` or writing to the target directory.
  - Supports `--format rich|json` (Rich terminal scorecard by default; machine-readable JSON schema for CI/video overlays when `--format json`), `--top <int>` (default `10`), `--lang python,typescript`, and `--fail-above <int>` (optional CI exit-code gate).
- **FR-10 (Self-Audit Gate — Dogfood Proof):** Running `uv run instinct zombie src/ --fail-above 19` against `savviety-instinct` itself must exit `0` (`HEALTHY` band), serving as a permanent regression gate in CI and live proof for Episode 1.
- **FR-11 (Strict Zero-Network & Read-Only Target Guarantee):** Ephemeral scans must never write files inside the scanned target path (verified by pre/post directory tree snapshot in integration tests) and must pass `tests/test_no_network.py`.

---

## 5. Settled Decisions vs. Decisions to Confirm in `/prd-validate`

### Closed Decisions (Do Not Re-Litigate)
- **Terminology:** Always use **Zombie Code** (never "Orphan Code").
- **Parser Engine:** `tree-sitter` native bindings (`tree-sitter-python` + `tree-sitter-typescript` exposing both `typescript` and `tsx` grammars); zero `tsc` / Node.js subprocess dependency so `uvx savviety-instinct zombie <repo>` works standalone on any machine.
- **Execution Order:** Milestone 1 (paradigm alignment + registry refactor) lands before Milestone 2 (TypeScript adapter), which lands before Milestone 3 (`instinct zombie`), so new code inherits clean abstractions and standards from Task 1 onward.

### Open Questions for `/prd-validate` (If Any Need Tuning)
1. **JavaScript (`.js` / `.jsx`) Inclusion:** `tree-sitter-typescript`'s `tsx` and `typescript` grammars (or `tree-sitter-javascript`) can also parse plain `.js`/`.jsx` files common in mixed vibe-coded repos. Should v1 of this PRD strictly scan `.py`/`.ts`/`.tsx`, or map `.js`/`.jsx` through the TSX grammar as well? *(Recommended default: strictly `.py`, `.ts`, `.mts`, `.cts`, `.tsx` first for zero grammar edge-case surprises, configurable via `--include-js` later.)*
2. **SQLite Schema Persistence vs. Ephemeral-Only for Zombie Signals:** Should `silent_exception_count` and `doc_quality` also be persisted into `function_metrics` / `artifacts` via Alembic `002` for historical trend tracking in `instinct run`, or kept purely on `ParseResult` + `analyze` metric registry? *(Recommended default: register `silent_exception_count` and `doc_quality_score` as standard `Metric` implementations in `analyze/metrics/` so `instinct run` SQLite trends get them automatically **without** needing a breaking SQLite schema migration!)*