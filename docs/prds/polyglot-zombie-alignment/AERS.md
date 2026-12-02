# AERS: Paradigm Alignment, TypeScript Adapter and Zombie Report

Date: 2026-11-29
Owner: Gary Davidson
Mode: feature
Source: ./PRD.md (content flows PRD → AERS, never back)
Siblings: ./PRD.md · ./ONTOLOGY.md · ./UBIQUITOUS_LANGUAGE.md

## Problem Summary

Instinct scores structural risk in Python only, has no report command, and its own repository fails three of the commands in its delivery contract. This release fixes the repository first, adds TypeScript and TSX parsing, then adds `instinct zombie`, an in-memory scan that prints a 0–100 Zombie Index and a ranked hotspot list for any local Python or TypeScript folder.

Users are developers at a terminal and CI jobs. Success is measured by one check: Instinct's own `src/` scores 19 or lower. On requests, click and httpx the size check also reports how many of the top 10 hotspots are among the 10 largest functions, as a statistic with no limit.

## Scope

In scope: PZA-FR-1 to PZA-FR-14 in ./PRD.md, delivered as three milestones in order.

Out of scope: any command over stored runs, a database migration, JavaScript files, base-class extraction, an `--output` flag, test-file skipping, `.gitignore` handling, changes to the nine existing metric definitions.

## Functional Requirements

Defined in ./PRD.md § Functional Requirements and cited as `PZA-FR-<n>`. Summary:

| ID | Milestone | Requirement |
|---|---|---|
| PZA-FR-1 | 1 | Tracked `CLAUDE.md` whose commands all pass; ADRs under `docs/decisions/` |
| PZA-FR-2 | 1 | Reasoned docstrings with `Serves` citations and `[inferred]` markers |
| PZA-FR-3 | 1 | One registry; one adapter per extension |
| PZA-FR-4 | 2 | Adapters `python`, `typescript`, `tsx`; `.d.ts` skipped |
| PZA-FR-5 | 2 | TypeScript projected into the existing parse result |
| PZA-FR-6 | 2 | Rename invariance; valid TSX is not a syntax error |
| PZA-FR-7 | 3 | Swallowed-exception count and doc quality |
| PZA-FR-8 | 3 | Zombie Index, sub-scores, bands, determinism |
| PZA-FR-9 | 3 | Hotspot list and ranking |
| PZA-FR-10 | 3 | `instinct zombie` command, flags, file discovery |
| PZA-FR-11 | 3 | Gate and empty-scan exit behaviour |
| PZA-FR-12 | 3 | Self-audit gate in CI |
| PZA-FR-13 | 3 | No network, no writes under the scan root |
| PZA-FR-14 | 3 | Size check on three reference repos |

## Closed Decisions

Product decisions are in ./PRD.md § Closed Decisions. Engineering decisions:

| Decision | Choice | Rationale |
|---|---|---|
| Stack | Python ≥ 3.12, uv, typer, rich, tree-sitter; no new runtime dependency except `tree-sitter-typescript` | Existing `pyproject.toml` |
| Registry | Extend the existing `_REGISTRY` and `get_adapter` in `parse/adapter.py`, keyed by extension. Do not add a second registry class. | One already exists; a second would be a divergent contract |
| Pipeline duplication | Remove the duplicated artifact-building loop and `_module_ast_hash` (`analyze/pipeline.py:143`, `analyze/persistence.py:59`) before wiring the registry | Otherwise the registry change is made twice |
| Language enum | Keep `Language.TYPESCRIPT`; add no `TSX` member | TSX is a grammar, per ontology F3 |
| Control-flow kinds | Add kinds for `switch`, `do` and `catch` to `ControlFlowNodeKind` and bump the metric version, as that enum's docstring requires | Existing rule in `parse/types.py` |
| Cognitive rules | Add `core/cognitive_rules/typescript.yaml` and map it in `analyze/rules.py` | Mirrors `python.yaml` |
| New fields | `silent_exception_count: int = 0` on `FunctionDefNode`; `doc_quality: DocQualityKind = MISSING` on `FunctionDefNode` and `ClassDefNode`. Defaults keep existing constructors valid. | Backwards compatible |
| Persistence | None. No Alembic revision. `instinct run` output and stored data are unchanged apart from the metric-version bump. | UoD boundary |
| Class emission | `report/zombie.py` reads `ParseResult` classes directly; the stored-artifact pipeline still emits no CLASS artifacts | Avoids touching storage |
| Index arithmetic | `index = floor(Σ weightᵢ × min(1, shareᵢ ÷ ceilingᵢ) + 0.5)`, weights as whole percentages. Weights and ceilings are named constants in `report/zombie.py`. | Deterministic; one place to calibrate |
| Parrot arithmetic | Lowercase, split identifiers on `_` and camelCase, drop a fixed English stopword list and doc tags (`@param`, `@returns`, `:param`, `Args:`); overlap = repeated words ÷ remaining words; a doc with no remaining words is `PARROT`; a match for `PZA-FR-\d+`, `N?FR-\d+` or `ADR-\d+` forces `REASONED` | Makes the 70% rule testable |
| Class cognitive complexity | Treated as 0 in hotspot tie-breaks | Classes have none |
| Syntax errors | A file with parse errors is scored on what parsed and counted in a `files_with_errors` total | Existing `ParseErrorKind` handling |
| Exit codes | 0 success; 1 gate failed (index above threshold, or no index with `--fail-above`); 2 usage error | Matches typer's 2 for usage |
| `--version` | Add a `--version` option alongside the `version` subcommand | The `CLAUDE.md` probe expects it |
| JSON output | Written to stdout; keys in fixed order; no timestamp, no absolute path | Determinism |
| Test data | Tests build their own fixtures under `tests/fixtures/typescript/` and temporary directories; no shared mutable state | Existing practice |
| Time | No clock is read during a scan | Determinism |
| Errors | A missing path is a usage error (exit 2); an unreadable file is skipped and counted | Fail loudly on operator error only |
| Requirement citations | `PZA-FR-<n>` in new docstrings; `docs/02-prd.md` numbers left as they are; fix `CLAUDE.md:7,8,10` to match | Three clashing schemes |

## Open Decisions

| Decision | State | Re-entry condition or why unknown |
|---|---|---|
| Stored zombie results, `report --zombie` | deferred | When zombie trends over time are wanted |
| JavaScript files | deferred | When a target repo's `.js`/`.jsx` must be scored |
| Base classes | deferred | When a metric uses inheritance |
| Anonymous callbacks as Functions | deferred | When callback-heavy TypeScript shows missed hotspots |
| `--output <file>` | deferred | When stdout redirection is not enough |
| Commits of requests, click and httpx used by the size check | unknown | Not recorded in this folder; pin them in the first Milestone 3 task and record the SHAs in the test |
| `tree-sitter-typescript` version compatible with `tree-sitter>=0.22,<0.24` | unknown | Not verified this session; resolve with `uv add` and the runtime probe at the start of Milestone 2 |

Neither unknown changes the design. Both are resolved by a first task in their milestone.

## Public Interface

```
instinct --version
instinct zombie [PATH] [--format rich|json] [--top INT] [--lang LANGS] [--fail-above INT]
```

- `PATH` defaults to `.`. `--top` defaults to 10. `--lang` is a comma list of `python`, `typescript`; default both. `--fail-above` takes 0–100.
- Existing commands (`version`, `init`, `run`, and the five reserved stubs) are unchanged.

JSON shape (`--format json`):

```json
{
  "tool_version": "0.1.0",
  "scan_root": ".",
  "languages": ["python", "typescript"],
  "heuristic": true,
  "zombie_index": 12,
  "band": "HEALTHY",
  "sub_scores": [
    {"name": "swallowed_pulse", "weight": 25, "eligible": 140, "tripped": 2, "score": 0.143}
  ],
  "files_scanned": 48,
  "files_with_errors": 0,
  "functions_scored": 310,
  "hotspots": [
    {"file_path": "savviety_instinct/cli/app.py", "line": 42, "qualname": "run",
     "language": "python", "kind": "function",
     "signals": ["swallowed", "undocumented"], "hint": "…"}
  ]
}
```

`scan_root` echoes the argument as typed. With nothing scored, `zombie_index` and `band` are `null` and `hotspots` is empty. Sub-score `score` is rounded to three decimals. Sub-score names: `swallowed_pulse`, `cognitive_black_holes`, `clone_sprawl`, `undocumented_complexity`, `ravioli_bimodal`. Signal names: `swallowed`, `black_hole`, `clone`, `undocumented`.

Python surface: `parse.adapter.get_adapter(extension)`; `report.zombie.compute(parse_results, metrics) -> ZombieReport`.

## Domain Ontology

See ./ONTOLOGY.md. It is the single source for entities, identities, fact types, constraints and modality. Nothing is restated here.

## Data Models

Representation of ontology entities. Source: ./ONTOLOGY.md.

| Structure | Represents | Fields |
|---|---|---|
| `FunctionDefNode` (existing, extended) | Function | existing fields; `silent_exception_count: int` (required, default 0, ≥ 0); `doc_quality: DocQualityKind` (required, default `MISSING`) |
| `ClassDefNode` (existing, extended) | Class | existing fields; `doc_quality: DocQualityKind` |
| `DocQualityKind` (new StrEnum) | doc quality (F9) | `missing`, `parrot`, `reasoned` |
| `ControlFlowNodeKind` (existing, extended) | — | adds `switch`, `do`, `catch` |
| `SeverityBand` (new StrEnum) | Severity Band (F18) | `HEALTHY`, `DRIFTING`, `INFECTED`, `CRITICAL` |
| `SubScore` (new, frozen) | Sub-score (F19) | `name`, `weight: int`, `eligible: int`, `tripped: int`, `score: float` in 0–1 |
| `Hotspot` (new, frozen) | Hotspot (F21, F22) | `file_path: str` (relative, forward slashes), `line: int`, `qualname: str`, `language: Language`, `kind: function\|class`, `signals: tuple[str, ...]` (non-empty), `hint: str` |
| `ZombieReport` (new, frozen) | Ephemeral Scan and its Zombie Index (F13–F21) | `tool_version`, `scan_root`, `languages`, `zombie_index: int \| None`, `band: SeverityBand \| None`, `sub_scores` (exactly five), `hotspots`, `files_scanned`, `files_with_errors`, `functions_scored` |

No table, column or migration changes.

## Verification Matrix

| Layer | Required | What Must Be Proven | Notes |
|---|---|---|---|
| Unit | Yes | Swallowed-handler classification per case; parrot rule at the 70% boundary; band boundaries 19/20, 44/45, 69/70; weights total 100; index arithmetic; hotspot ordering and uniqueness; registry rejects a duplicate extension | Both languages for the two signals |
| Property (hypothesis) | Yes | Renaming identifiers preserves shape hash and structural metrics in `.ts` and `.tsx`; index is always 0–100; output is identical across repeated scans | Mirrors the existing Python property tests |
| Differential / fixture | Yes | TypeScript fixtures: TSX components, generics, decorators, async/await, nested arrow closures, `switch` fallthrough, `??` chains, `.d.ts` skip, malformed syntax recovery; all nine metrics produce values | `tests/fixtures/typescript/` |
| CLI integration | Yes | `zombie` on a temp tree: JSON shape, relative paths, `--top`, `--lang`, `--fail-above` exit codes, empty-scan behaviour, before/after tree snapshot identical | Uses typer's test runner and `tmp_path` |
| Zero-network | Yes | `tests/test_no_network.py` extended to `zombie` | Existing mechanism |
| Regression | Yes | Existing 472 tests still pass; Python metric values unchanged apart from the metric-version bump | Run before and after each milestone |
| Self-audit | Yes | `uv run instinct zombie src/ --fail-above 19` exits 0 | CI step |
| Size check | Yes, outside pytest | Top-10 hotspot overlap with the 10 largest functions on requests, click, httpx at pinned commits, reported and not gated | Needs network to clone, so it is a scripted manual or separate CI job, never part of `uv run pytest` |
| Contract | Yes | Every command in `CLAUDE.md` exits 0 from a clean clone | Add mypy, format check and probes to CI |

Tests create their own data. No test reads the clock.

## Repo Starting State

Existing repository at `78edbdd` on `master`, 472 tests passing in about 10 seconds.

- Implemented: `parse/` (Python adapter, parse types, shape hashing), nine registered metrics, `storage/` (SQLite, one Alembic revision), CLI `version`, `init`, `run`.
- Failing today: `uv run mypy src` (1 error, `analyze/metrics/cognitive.py:45`); `uv run instinct --version` (no such option); the tree-sitter-typescript runtime probe (package not installed).
- `CLAUDE.md` exists locally and is gitignored (`.gitignore:46`). `default_branch` reads `master`.
- CI (`.github/workflows/ci.yml`) runs `ruff check` and `pytest` only.
- `report/__init__.py` is a placeholder. `report`, `trends` and `mcp` commands do not exist.
- `ImportNode` does not exist; PZA-FR-5 does not require one.
- The seed's baseline section has errors; this section supersedes it.

## Tooling Assumptions

- `uv` for all environment and command execution; `ruff` for lint and format; `mypy` with strict mode on `core.*` and `storage.*` only; `pytest` with `hypothesis`.
- `tree-sitter>=0.22,<0.24` and `tree-sitter-python==0.23.*` stay pinned as they are unless the TypeScript grammar forces a change, which would be raised before proceeding.
- No Node.js, `tsc`, or network at runtime.

## Execution Preflight

- Runtime: Python ≥ 3.12, existing `src/` layout, single package `savviety_instinct`. No scaffolding needed.
- Branch from `master`; one PR per milestone.
- First task of Milestone 1: make the existing `CLAUDE.md` commands pass (mypy error, `--version`), untrack-ignore `CLAUDE.md`, and drop the TypeScript probe until Milestone 2 adds the dependency.
- First task of Milestone 2: `uv add tree-sitter-typescript`, confirm the probe passes, restore the probe.
- First task of Milestone 3: pin and record the three reference-repo commits.
- Integration tests are not gated; they run in the normal suite. The size check is the only check outside it.

## Definition of Done

- Every acceptance criterion in ./PRD.md is checked, with evidence
- `uv run pytest`, the `CLAUDE.md` lint command, `uv build` and both runtime probes exit 0 from a clean clone
- CI runs lint, format check, mypy, tests, probes and the self-audit gate
- The size check has been run and its result recorded
- `/code-review-professional` grades the diff `senior` or higher
- No file under `storage/migrations/` changed

## Readiness Assessment

```
Readiness: Ready
Ontology: Ready

Structural score: 0
Ontology contribution: 0
Composite: 0

Blocking gaps:
- none

Recommended follow-ups:
- Confirm a tree-sitter-typescript release works with the pinned tree-sitter before Milestone 2 starts
- Pin the requests, click and httpx commits for the size check
- Treat the five sub-score ceilings as provisional until the size check has run
```

Scoring notes. Structural: all thirteen tallied sections are present and specific to this work; no high-risk ambiguity category is unresolved. Ontology: all eight categories present and substantive; 37 settled, 10 deferred each with a re-entry condition, 0 unknown; mandatory core complete; no ambiguity category fires; no `revision` in the Extension Log. Total 0.
