# PRD: Paradigm Alignment, TypeScript Adapter and Zombie Report

Date: 2026-11-29
Status: draft
Owner: Gary Davidson
Mode: feature
Thesis: Instinct is a local-first X-ray for Zombie Code across Python and TypeScript/TSX codebases.
Siblings: ./AERS.md · ./ONTOLOGY.md · ./UBIQUITOUS_LANGUAGE.md
Source notes: ./seed.md

## Summary

Instinct measures structural risk in Python code today. This release does three things in order. It brings the existing code and docs up to the Savviety Skills delivery standard. It adds TypeScript and TSX parsing behind the existing adapter boundary. It adds `instinct zombie <path>`, a zero-config command that scans a folder in memory and prints a 0–100 **Zombie Index** with a ranked list of **Hotspots**.

The release stores nothing. Zombie results over saved runs are deferred.

Requirements in this PRD are cited as `PZA-FR-<n>`. Plain `FR-<n>` and `NFR-<n>` keep their meaning in `docs/02-prd.md`.

## Problem and Outcome

- Current pain: linters and type checkers pass code that nobody can explain. Instinct covers Python only, has no report command, and its own repo does not meet the delivery standard it is meant to demonstrate. Three of the commands in the local `CLAUDE.md` fail today.
- Affected users: independent developers and technical leads reviewing Python or TypeScript repositories, often AI-assisted ones.
- Desired outcome: one command gives a reproducible score and a short list of the symbols most worth reading, on any local Python or TypeScript folder, with no setup and no network.
- Success signal: `uv run instinct zombie src/ --fail-above 19` exits 0 on Instinct itself. On requests, click and httpx the size check reports how many of the top 10 **Hotspots** are among the 10 largest functions; the count is a statistic, not a gate.

## Thesis and UoD Boundary

Thesis: Instinct is a local-first X-ray for Zombie Code across Python and TypeScript/TSX codebases.

Representable this release:
- A **Source File**, its **Language**, and the **Language Adapter** that parsed it
- A **Function** or **Class**, where it is defined, its shape hash, its swallowed-exception count and its doc quality
- A **Structural Clone Group** of functions with the same shape
- One **Ephemeral Scan**, its **Zombie Index**, five **Sub-scores**, **Severity Band** and **Hotspots**

Not representable this release:
- Saved runs, stored observations, rankings and profiles, and any zombie result over time
- JavaScript files (`.js`, `.jsx`)
- Dead or unreachable code ("Orphan Code")
- Base classes and inheritance
- Anonymous callbacks as functions in their own right
- LLM verdicts and patterns
- When a scan happened

Scope bounds the work; the UoD bounds representable truth. See ./ONTOLOGY.md.

## Users and Actors

| Actor | Goal | Permissions boundary |
|---|---|---|
| Developer at a terminal | Scan a local folder and read the scorecard | Reads files under the scan root; writes only to stdout |
| CI job | Fail a build when the index is too high | Same as above; acts on the exit code |
| Maintainer of Instinct | Keep Instinct's own source in the HEALTHY band | Runs the self-audit gate in CI |

There is no authentication, no remote service, and no multi-user state.

## Scope

In scope:
- Milestone 1: delivery contract, ADR migration, docstring standard, adapter registry
- Milestone 2: TypeScript and TSX adapters with tests equal in rigour to Python's
- Milestone 3: two new signals, the Zombie Index, `instinct zombie`, the self-audit gate and the size check

Out of scope:
- `instinct report --zombie` and any command over stored runs
- A database migration (`002_zombie_signals`)
- JavaScript files
- Base-class extraction
- A `--output <file>` flag; JSON goes to stdout
- Honouring `.gitignore`

Later:
- Persisting the two signals as ordinary metrics in `instinct run`
- `--include-js`
- Zombie trends

The milestones land in order: 1, then 2, then 3.

## Current State → Target State

| Aspect | Current | Target | Change class |
|---|---|---|---|
| Delivery contract | `CLAUDE.md` is gitignored (`.gitignore:46`); `uv run mypy src` has 1 error (`analyze/metrics/cognitive.py:45`); `instinct --version` is not an option (`cli/app.py:42` has only a `version` subcommand); the tree-sitter-typescript probe fails | `CLAUDE.md` is tracked and every command in it exits 0 from a clean clone | addition |
| Requirement citations | Three meanings of `FR-10` across `docs/02-prd.md`, `CLAUDE.md` and the seed | `PZA-FR-<n>` for this PRD; `docs/02-prd.md` numbers unchanged | addition |
| Decisions | `docs/01-locked-decisions.md` | Numbered ADRs under `docs/decisions/` with `INDEX.md`; `docs/01..05` kept as history | addition |
| Docstrings | Sparse, descriptive, no requirement citations | Reasoned docstrings citing `Serves PZA-FR-<n>`, with `[inferred]` on post-hoc rationale | addition |
| Adapter lookup | A registry exists (`parse/adapter.py:33-54`) but the pipeline imports `PYTHON_ADAPTER` directly (`analyze/pipeline.py:27,63`, `analyze/persistence.py:43`) and discovers only `*.py` (`pipeline.py:124`) | All parsing goes through the registry, keyed by file extension | addition |
| Languages | Python only; `Language` has `TYPESCRIPT` but no adapter (`core/types.py:18-22`) | `python` and `typescript`; three adapters `python`, `typescript`, `tsx` | addition |
| Control-flow kinds | No switch, do-while or catch kind (`parse/types.py:47-67`) | Kinds added for TypeScript, with a metric-version bump | addition |
| Function and Class records | No docstring or handler-body information (`parse/python.py:286-291`) | `silent_exception_count` on Function; `doc_quality` on Function and Class | addition |
| Report | `report/__init__.py` is a one-line placeholder | `report/zombie.py` computes the index and hotspots | addition |
| CLI | `version`, `init`, `run`; five reserved stubs (`cli/app.py:164-196`) | adds `zombie` and a `--version` flag | addition |
| Zero-network test | Covers `version`, `init`, `sync` only (`tests/test_no_network.py:59-73`) | Also covers `zombie` | addition |

No change in this table alters an existing identity, tightens an existing rule, or reclassifies one.

## Functional Requirements

### Milestone 1 — paradigm alignment

- **PZA-FR-1** — The repository **shall** track a root `CLAUDE.md` whose lint, build, test and runtime-probe commands all exit 0 from a clean clone, and **shall** hold each locked decision from `docs/01-locked-decisions.md` as a numbered ADR under `docs/decisions/` with an `INDEX.md`. *(deontic)*
- **PZA-FR-2** — Every module, public class, protocol and public function under `src/savviety_instinct/` **shall** carry a docstring that Instinct itself classifies as `REASONED`, cites `Serves PZA-FR-<n>` or a `docs/02-prd.md` number, and marks rationale not found in `docs/01-locked-decisions.md` or `docs/04-architecture-spec.md` with `[inferred]`. *(deontic)*
- **PZA-FR-3** — Each **Source File** **shall** be parsed by exactly one **Language Adapter**, chosen by file extension through one registry; two adapters claiming one extension is a startup error. *(alethic)*

### Milestone 2 — TypeScript and TSX

- **PZA-FR-4** — The system **shall** register three **Language Adapters**: `python` (`.py`), `typescript` (`.ts`, `.mts`, `.cts`) and `tsx` (`.tsx`); the last two report the **Language** `typescript`. Files ending `.d.ts` are skipped. *(alethic for the mapping; deontic for the skip)*
- **PZA-FR-5** — The `typescript` and `tsx` adapters **shall** project TypeScript syntax into the existing parse result so the nine registered metrics run unchanged: each named function, method, generator and named arrow or function expression becomes a **Function**; each class and abstract class becomes a **Class**; control flow, delegation kind and call sites are extracted. Anonymous callbacks are not **Functions**; their code counts toward the enclosing **Function**. *(alethic)*
- **PZA-FR-6** — Renaming identifiers in a `.ts` or `.tsx` **Source File** **shall not** change any **Function**'s shape hash or structural metrics, and valid TSX **shall not** be reported as a syntax error. *(alethic)*

### Milestone 3 — zombie signals and report

- **PZA-FR-7** — Each **Function** **shall** carry a swallowed-exception count, and each **Function** and **Class** exactly one doc quality (`MISSING`, `PARROT`, `REASONED`), computed the same way for both **Languages**. A handler counts only when it catches every error: every TypeScript `catch`, and a Python `except` that is bare or names `Exception` or `BaseException` (owner decision 2026-12-03: on requests, click and httpx, 40 of 53 counted handlers caught a named error on purpose).
  - A handler is a **Swallowed Pulse** when its body does not re-raise, throw or exit, and is empty, `pass`, only logging calls (`print`, `console.*`, or a logger method), or a return of `None`, `null`, `undefined`, `{}`, `[]` or `false`. Handlers in nested functions do not count toward the outer **Function**.
  - A doc comment is a **Parrot Docstring** when 70% or more of its non-stopword words repeat the symbol's name or parameter names. A doc comment that cites a requirement or ADR is always `REASONED`. No doc comment is `MISSING`. *(alethic)*
- **PZA-FR-8** — An **Ephemeral Scan** that scores at least one **Function** **shall** produce exactly one **Zombie Index**, a whole number from 0 to 100, in exactly one **Severity Band** (`HEALTHY` 0–19, `DRIFTING` 20–44, `INFECTED` 45–69, `CRITICAL` 70–100). The index is the weighted sum of five **Sub-scores**, each `min(1, share ÷ ceiling)`:

  | Sub-score | Weight | Eligible | Trips when | Ceiling |
  |---|---|---|---|---|
  | Swallowed Pulse | 25 | Functions with 3+ statements | swallowed-exception count ≥ 1 | 10% |
  | Cognitive Black Holes | 25 | all Functions | cognitive complexity > 25, or npath > 200 with cognitive complexity ≥ 15 | 10% |
  | Structural Clone Sprawl | 20 | Functions with 5+ statements | member of a **Structural Clone Group** | 20% |
  | Undocumented Complexity | 15 | Functions with cognitive complexity ≥ 15, and Classes with 2+ methods | doc quality `MISSING` or `PARROT` | 100% |
  | Ravioli and Bimodal Split | 15 | Source Files with at least one Function | trivial delegation ratio > 0.40 | 50% |

  A **Structural Clone Group** is two or more **Functions** in one **Language** with the same shape hash, each with 5+ statements. A sub-score with nothing eligible is 0. The same inputs **shall** give byte-identical output. *(alethic)*
- **PZA-FR-9** — A scan **shall** list up to `--top` **Hotspots**, at most one per **Function** or **Class**, ranked by the number of signals tripped (swallowed, black hole, clone, undocumented), then cognitive complexity per statement descending, then file path, line and qualified name. Each shows file path, line, qualified name, **Language**, signals and a remediation hint. *(alethic)*
- **PZA-FR-10** — `instinct zombie [PATH]` (default `.`) **shall** scan every `.py`, `.ts`, `.mts`, `.cts` and `.tsx` file under the path, skipping `node_modules/`, `.next/`, `dist/`, `build/`, `.venv/` and `*.d.ts`, without needing `.instinct/` or git. Below the path it also skips test, docs and example files (`tests/`, `test/`, `__tests__/`, `docs/`, `examples/`, `test_*.py`, `*_test.py`, `conftest.py`, `*.test.*`, `*.spec.*`) unless `--include-tests` is given (owner decision 2026-12-03). It supports `--format rich|json`, `--top <int>` (default 10), `--lang python,typescript`, `--fail-above <int>` and `--include-tests`. File paths in output are relative to the scan root with forward slashes. *(deontic for the skip list)*
- **PZA-FR-11** — When the **Zombie Index** exceeds `--fail-above`, the command **shall** exit non-zero. When no **Function** is scored, there is no index: the report says nothing was found, JSON carries a null index, and the command exits non-zero if `--fail-above` was given. *(deontic)*
- **PZA-FR-12** — `uv run instinct zombie src/ --fail-above 19` on this repository **shall** exit 0, and CI **shall** run it. *(deontic)*
- **PZA-FR-13** — An **Ephemeral Scan** **shall** make no network call and **shall** write no file under the scan root. *(deontic)*
- **PZA-FR-14** — The size check **shall** report, for requests, click and httpx at pinned commits, how many of the top 10 **Hotspots** are among the 10 largest **Functions** by statement count, as a statistic with no pass or fail limit; the report labels the index a heuristic. *(deontic)*

Every bold term resolves to a row in ./ONTOLOGY.md.

The seed numbered eleven requirements. PZA-FR-9 and PZA-FR-11 split out of seed FR-8 and FR-9, and PZA-FR-14 is new, so seed FR-10 and FR-11 are PZA-FR-12 and PZA-FR-13 here.

## Non-functional Requirements

- Performance: no target set this release. The existing suite runs in about 10 seconds; the new tests should not change its order of magnitude.
- Security and permissions: no network, no writes under the scan root, no subprocess to `tsc` or Node.js.
- Operability: `uvx savviety-instinct zombie <repo>` works on a machine with only Python and uv.

## Acceptance Criteria

- [ ] From a clean clone, the `lint`, `build`, `test` and both `runtime_probes` commands in `CLAUDE.md` exit 0
- [ ] `CLAUDE.md` is tracked by git and `default_branch` reads `master`
- [ ] `docs/decisions/INDEX.md` lists one ADR per locked decision in `docs/01-locked-decisions.md`; `docs/01..05` are unchanged
- [ ] No `FR-<n>` citation in `CLAUDE.md` or `src/` is ambiguous: each is `PZA-FR-<n>` or resolves in `docs/02-prd.md`
- [ ] Registering two adapters for one extension raises at startup
- [ ] A `.ts`, `.mts`, `.cts` and `.tsx` file each resolve to exactly one adapter; a `.d.ts` file is skipped; a `.js` file is skipped
- [ ] A fixture of valid TSX with JSX elements parses with no syntax error
- [ ] For every TypeScript fixture, renaming all local identifiers leaves each Function's shape hash and structural metrics unchanged
- [ ] All nine registered metrics produce values on TypeScript fixtures without metric code changes
- [ ] An anonymous arrow callback produces no Function, and a named `export const POST = async () => …` produces one
- [ ] Handlers that are empty, `pass`, log-only, or return an empty value each count as 1; handlers that re-raise, set a default, or record the error count as 0; a handler in a nested function does not count toward the outer one — in both Languages
- [ ] A doc comment at 70% name overlap is `PARROT`, one just under is `REASONED`, one citing `PZA-FR-3` is `REASONED` at any overlap, and none is `MISSING`
- [ ] Two same-shape 5-statement functions with different names form one clone group; a 4-statement pair does not; a Python and a TypeScript function never share a group
- [ ] The five weights total 100, and every index lands in exactly one band at the boundaries 19/20, 44/45, 69/70
- [ ] Two scans of the same tree produce byte-identical JSON; the JSON has no timestamp or random id
- [ ] No two Hotspots point at the same symbol; a symbol tripping two signals ranks above one tripping one regardless of size
- [ ] Output file paths are relative to the scan root with forward slashes
- [ ] A scan of an empty folder prints no index; with `--fail-above 100` it exits non-zero; without the flag it exits 0
- [ ] A scan with index above `--fail-above` exits non-zero; at or below it exits 0
- [ ] A before/after snapshot of the scanned tree is identical after `instinct zombie`
- [ ] `tests/test_no_network.py` exercises `zombie` and passes
- [ ] `uv run instinct zombie src/ --fail-above 19` exits 0 and is a CI step
- [ ] On requests, click and httpx, the size check prints the top-10 Hotspot overlap with the 10 largest Functions and exits 0

## Closed Decisions

Product-level only; engineering decisions live in ./AERS.md.

| Decision | Choice | Rationale |
|---|---|---|
| Terminology | Always "Zombie Code", never "Orphan Code" | Seed; orphan means dead code |
| Parser | tree-sitter bindings only; no `tsc` or Node.js | Seed; standalone `uvx` use |
| Order | Milestone 1, then 2, then 3 | Seed; new code inherits the standards |
| Storage | This release stores nothing | Interview; three large pieces already |
| TSX | A grammar of `typescript`, not a language | Interview; `.ts`→`.tsx` copies are clones |
| Module | A synonym for one Source File | Interview; matches code, same in both languages |
| Parrot rule | 70% name overlap | Interview; the token-count rule flags all short docstrings |
| Swallowed rule | Narrow list; log-only counts | Interview; fewer false alarms |
| Hotspot rank | Signals tripped, then cognitive complexity per statement | Interview; avoids a size ranking |
| Sub-score shape | Share ÷ ceiling, capped at 1 | Interview; plain shares never leave HEALTHY |
| Empty scan | No index; fails a gate | Interview; a wrong path must not pass CI |
| Citations | `PZA-FR-<n>` | Interview; three clashing schemes |
| `CLAUDE.md` | Tracked in the public repo | Interview; the contract must be visible to CI |
| File discovery | Folder walk with a fixed skip list; tests included | Interview; no git dependency |

## Open Decisions

| Decision | State | Re-entry condition or why unknown |
|---|---|---|
| Zombie results over saved runs, `report --zombie` | deferred | When zombie trends over time are wanted |
| JavaScript files | deferred | When a target repo's `.js`/`.jsx` code must be scored (`--include-js`) |
| Base classes | deferred | When a metric uses inheritance |
| Anonymous callbacks as Functions | deferred | When callback-heavy TypeScript shows missed hotspots |
| `--output <file>` | deferred | When stdout redirection is not enough |
| Which commits of requests, click and httpx the size check pins | unknown | The September test's commits are not recorded in this folder |

## Risks and Assumptions

- Risk: the five ceilings (10%, 10%, 20%, 100%, 50%) are proposed values, not measured ones. They are named constants in one place so calibration is a one-file change.
- Risk: the hotspot ranking tracks function size. The size check reports the overlap so the trend is visible; it does not gate a release. Decision 2026-12-02: a limit of 5 could be met only by tuning the ranking to the check.
- Risk: the self-audit gate scores Instinct with rules this release writes. It guards against regression; it does not validate the index.
- Risk: test files are recognised by name and directory only, so tests kept elsewhere are scored as source, and a source directory named `test`, `docs` or `examples` is skipped.
- Risk: the 5-statement floor is the only guard against boilerplate clones.
- Load-bearing assumption: `tree-sitter-typescript` has a release compatible with the pinned `tree-sitter>=0.22,<0.24`. Not verified this session; the runtime probe in `CLAUDE.md` is the check.
- Load-bearing assumption: the seed's thresholds (cognitive > 25, npath > 200, delegation > 0.40, bimodality > 0.555) are kept as written, except that the npath trigger needs cognitive complexity ≥ 15 (owner decision 2026-12-02: npath alone tripped most black holes on requests, click, httpx and Instinct), and that length bimodality no longer trips the ravioli sub-score (owner decision 2026-12-03: the coefficient rises with skew, and on requests, click and httpx it tripped 60 of the 62 flagged files, 24 of the 27 with 30 or more Functions).

## Non-goals

- Validating that a high Zombie Index predicts defects
- Changing how `instinct run` stores or ranks anything
- Rewriting `docs/01..05`
- Editing the nine existing metrics' definitions
