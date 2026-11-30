# ADR-011: A swallowed handler in a nested function counts toward the enclosing Function

**Status:** Accepted
**Date:** 2026-11-30
**Source:** owner decision on review finding F-21 of the `polyglot-zombie-alignment` run (option 1: keep the new rule). The rule itself landed in commit `006853a` (review fix F-13).

## Decision

`silent_exception_count` on a **Function** counts every swallowed handler under that Function's body, including handlers inside nested functions, lambdas, callbacks and classes defined in it. Both adapters (Python and TypeScript) apply the same rule.

## What this replaces

The PRD set the opposite rule in three places. This ADR supersedes each of them:

| Place | Superseded text | Reads as, under this ADR |
|---|---|---|
| `docs/prds/polyglot-zombie-alignment/PRD.md`, PZA-FR-7 | "Handlers in nested functions do not count toward the outer **Function**." | Handlers in nested functions count toward the enclosing **Function**. |
| `docs/prds/polyglot-zombie-alignment/PRD.md`, acceptance criterion 11 | "a handler in a nested function does not count toward the outer one" | a handler in a nested function counts toward the enclosing one |
| `docs/prds/polyglot-zombie-alignment/ONTOLOGY.md`, fact F8 (repeated in `UBIQUITOUS_LANGUAGE.md`) | "excludes handlers in nested functions" | includes handlers in nested functions |

The plan (`docs/plans/2026-11-29-polyglot-zombie-alignment.md`, Task 9) carries the same superseded sentence.

The rest of PZA-FR-7 stands: which handler bodies count as a Swallowed Pulse is unchanged.

## Why

The adapters emit a Function only for a top-level function or a method. A function nested inside another is not emitted as a Function of its own. Under the PRD rule, a silent `except` or `catch` in a decorator wrapper, closure or named nested function was therefore counted for no Function at all, and the zombie report never saw it. The enclosing Function already owns the nested function's statements for every other metric, so it owns the handler too.

## Consequences

- A Function that defines a nested function with a silent handler now has a count of at least 1 where the PRD rule gave 0. Its Swallowed Pulses share in the zombie report rises accordingly.
- The shared test is `tests/test_parse_silent_exceptions.py::test_nested_function_handler_counts_toward_enclosing_function`, which asserts the rule for both Languages. The traceability row for criterion 11 cites it.
- No metric version, weight, ceiling or stored data changes.
