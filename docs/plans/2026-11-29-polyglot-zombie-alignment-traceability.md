# Traceability: Paradigm Alignment, TypeScript Adapter and Zombie Report

Serves PZA-FR-1 to PZA-FR-14. This file maps each acceptance criterion in `docs/prds/polyglot-zombie-alignment/PRD.md` and each Definition of Done item in `docs/prds/polyglot-zombie-alignment/AERS.md` to the test or command that proves it, with the result observed on 2026-11-29 at run-branch commit `33a1869`.

Two items are not met: the size check fails on requests, and `/code-review-professional` has not graded the diff yet. A third passes with a note about metric files that changed for reasons other than TypeScript support. All three are listed under Findings. None was edited around.

## PRD acceptance criteria

| # | Criterion | Evidence (test or command) | Observed result |
|---|---|---|---|
| 1 | From a clean clone, the `lint`, `build`, `test` and both `runtime_probes` commands in `CLAUDE.md` exit 0 | Fresh `git clone` of the run branch, `uv sync --all-extras --dev`, then each `CLAUDE.md` command | PASS: lint 0, build 0, `uv run pytest` 833 passed, TypeScript/TSX grammar probe 0, `uv run instinct --version` 0 |
| 2 | `CLAUDE.md` is tracked by git and `default_branch` reads `master` | `git ls-files CLAUDE.md`; `rg -n default_branch CLAUDE.md` | PASS: tracked; line 19 reads `default_branch: master` |
| 3 | `docs/decisions/INDEX.md` lists one ADR per locked decision in `docs/01-locked-decisions.md`; `docs/01..05` are unchanged | Compare `docs/decisions/INDEX.md` with the `## D<n>` headings; `git diff --quiet master -- docs/01-locked-decisions.md docs/02-prd.md docs/03-executive-summary.md docs/04-architecture-spec.md docs/05-metric-catalog.md` | PASS: ADR-001 to ADR-010 match D1 to D10; diff exits 0 |
| 4 | No `FR-<n>` citation in `CLAUDE.md` or `src/` is ambiguous | `tests/test_docstring_standard.py::test_citations_resolve`; `CLAUDE.md` lines 7, 8, 10 cite `PZA-FR-13`, `PZA-FR-5`, `PZA-FR-2` | PASS |
| 5 | Registering two adapters for one extension raises at startup | `tests/test_parse_adapter.py::test_register_rejects_already_claimed_extension` | PASS |
| 6 | A `.ts`, `.mts`, `.cts` and `.tsx` file each resolve to exactly one adapter; a `.d.ts` file is skipped; a `.js` file is skipped | `tests/test_parse_adapter.py::test_typescript_extensions_resolve_to_typescript_adapter`, `::test_tsx_extension_resolves_to_tsx_adapter`, `::test_js_has_no_adapter`, `::test_discovery_skips_declaration_and_js_files`; `tests/test_cli_zombie.py::test_skip_list_and_declaration_files_are_not_scanned` | PASS |
| 7 | A fixture of valid TSX with JSX elements parses with no syntax error | `tests/test_parse_typescript.py::test_valid_tsx_yields_no_parse_error` (`tests/fixtures/typescript/component.tsx`) | PASS |
| 8 | For every TypeScript fixture, renaming all local identifiers leaves each Function's shape hash and structural metrics unchanged | `tests/test_parse_typescript_properties.py::test_rename_leaves_shape_metrics_unchanged`, `::test_fixture_set_covers_ts_and_tsx`; `tests/test_parse_typescript.py::test_shape_hash_ignores_identifier_and_literal_renames` | PASS |
| 9 | All nine registered metrics produce values on TypeScript fixtures without metric code changes | `tests/integration/test_typescript_metrics.py::test_typescript_fixtures_yield_every_registered_metric`; `git diff master -- src/savviety_instinct/analyze/metrics \| rg '^[+-]\s+version: str'` | PASS, with a note: all nine metrics produce values and no metric version changed. Metric files did change, but not for TypeScript support (see Finding 2) |
| 10 | An anonymous arrow callback produces no Function, and a named `export const POST = async () => …` produces one | `tests/test_parse_typescript.py::test_anonymous_callback_yields_no_function_and_counts_toward_enclosing`, `::test_each_named_function_form_yields_one_function` (`POST` in `tests/fixtures/typescript/forms.ts`) | PASS |
| 11 | Silent handlers count 1, acting handlers count 0, nested-function handlers do not count toward the outer one, in both Languages | `tests/test_parse_silent_exceptions.py` (Python and TypeScript cases): `::test_silent_handler_counts_one`, `::test_handler_that_acts_counts_zero`, `::test_nested_function_handler_counts_toward_nested_function_only` | PASS |
| 12 | A doc comment at 70% name overlap is `PARROT`, one just under is `REASONED`, one citing `PZA-FR-3` is `REASONED` at any overlap, and none is `MISSING` | `tests/test_parse_doc_quality.py::test_exactly_seventy_percent_is_parrot`, `::test_one_word_under_seventy_percent_is_reasoned`, `::test_citation_forces_reasoned_at_full_overlap`, `::test_no_doc_is_missing` | PASS |
| 13 | Same-shape 5-statement functions form one clone group; a 4-statement pair does not; Python and TypeScript never share a group | `tests/test_report_zombie.py::test_same_shape_five_statement_functions_form_one_group`, `::test_four_statement_pair_forms_no_group`, `::test_clone_groups_never_cross_languages` | PASS |
| 14 | The five weights total 100, and every index lands in exactly one band at 19/20, 44/45, 69/70 | `tests/test_report_zombie.py::test_weights_total_100`, `::test_band_boundaries`; `tests/test_report_zombie_properties.py::test_index_is_a_whole_number_from_0_to_100` | PASS |
| 15 | Two scans of the same tree produce byte-identical JSON with no timestamp or random id | `tests/test_cli_zombie.py::test_output_is_byte_identical_and_has_no_absolute_path`, `::test_json_key_set_and_order`; two `instinct zombie tests/fixtures --format json \| sha256sum` runs compared | PASS: hashes equal |
| 16 | No two Hotspots point at the same symbol; a two-signal symbol ranks above a one-signal symbol regardless of size | `tests/test_report_zombie.py::test_no_two_hotspots_share_a_symbol`, `::test_two_signal_symbol_outranks_one_signal_symbol_of_any_size` | PASS |
| 17 | Output file paths are relative to the scan root with forward slashes | `tests/test_cli_zombie.py::test_paths_are_relative_with_forward_slashes` | PASS |
| 18 | An empty folder prints no index; with `--fail-above 100` it exits non-zero; without the flag it exits 0 | `tests/test_cli_zombie.py::test_empty_folder_has_no_index`; `instinct zombie <empty temp dir>` with and without `--fail-above 100` | PASS: exit 0 without the flag, exit 1 with it |
| 19 | A scan with index above `--fail-above` exits non-zero; at or below it exits 0 | `tests/test_cli_zombie.py::test_fail_above_threshold`; `instinct zombie src/` (index 15) with `--fail-above 14` and `--fail-above 15` | PASS: exit 1 at 14, exit 0 at 15 |
| 20 | A before/after snapshot of the scanned tree is identical after `instinct zombie` | `tests/test_cli_zombie.py::test_scan_writes_nothing` | PASS |
| 21 | `tests/test_no_network.py` exercises `zombie` and passes | `tests/test_no_network.py::test_zombie_opens_no_sockets`; `rg -n 'import (httpx\|requests\|aiohttp)\|urllib\.request' src/savviety_instinct` | PASS: test passes, `rg` prints nothing |
| 22 | `uv run instinct zombie src/ --fail-above 19` exits 0 and is a CI step | The command itself; `tests/test_self_audit.py::test_instinct_source_passes_its_own_gate`; last step of `.github/workflows/ci.yml` | PASS: exit 0, index 15, band `HEALTHY`, 53 files, 223 Functions, 0 files with errors |
| 23 | On requests, click and httpx, top-10 Hotspots overlap the 10 largest Functions by at most 5 | `uv run python scripts/size_check.py`, recorded in `docs/size-check.md` (2026-11-29, instinct 0.1.0) | FAIL: requests `3c7baaa05ab4aa49cc819ce3a819d260de19c157` overlap=8 FAIL; click `08b803cf32ceb2ae6a772c62d5da42757a897d44` overlap=4 PASS; httpx `e347fb5e93b91f7cf63a575f595f33db8d90fe20` overlap=2 PASS (see Finding 1) |

## AERS Definition of Done

| # | Item | Evidence | Observed result |
|---|---|---|---|
| D1 | Every acceptance criterion in the PRD is checked, with evidence | The table above | PASS: all 23 checked; criterion 23 fails |
| D2 | `uv run pytest`, the `CLAUDE.md` lint command, `uv build` and both runtime probes exit 0 from a clean clone | Same clean-clone run as criterion 1 | PASS |
| D3 | CI runs lint, format check, mypy, tests, probes and the self-audit gate | `.github/workflows/ci.yml` steps: ruff check, ruff format --check, mypy, `uv build`, `uv run pytest`, grammar probe, `instinct --version`, `instinct zombie src/ --fail-above 19` | PASS |
| D4 | The size check has been run and its result recorded, pass or fail | `docs/size-check.md` | PASS: run and recorded; the result is FAIL (criterion 23) |
| D5 | `/code-review-professional` grades the diff `senior` or higher | No grade recorded on the run branch or in the run folder | NOT MET: review not yet run (see Finding 3) |
| D6 | No file under `storage/migrations/` changed | `git diff --quiet master -- src/savviety_instinct/storage/migrations` | PASS: exit 0 |

## Findings

1. **Size check fails on requests (PZA-FR-14).** 8 of the 10 requests hotspots are among its 10 largest Functions, so the ranking there mostly follows size. Per the Size check decision, weights, ceilings, ranking and the check were left unchanged. The owner decides what happens next.
2. **Metric files changed, but not for TypeScript (criterion 9).** No metric needed a change to run on TypeScript, and no `version` field changed. Two metric files did change in other ways. `analyze/metrics/cognitive.py` gained an `assert context.parse_result is not None` to fix the mypy error (Task 1). `analyze/metrics/function_length_bimodality.py` had `_central_moment` and `_calibration` helpers pulled out to pass the self-audit gate (Task 13). Both keep the same behaviour, and the full suite passes. Every other metric file changed only in docstrings. If "without metric code changes" means no edits at all, criterion 9 fails on these two files.
3. **No professional code-review grade yet (AERS DoD).** `/code-review-professional` has not been run on the milestone diff. It must grade the diff `senior` or higher before the milestone pull request merges.
