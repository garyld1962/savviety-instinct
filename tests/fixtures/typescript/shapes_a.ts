/**
 * One function with the same structure as the one in `shapes_b.ts`, under
 * different identifiers and literals.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Returns `second` plus 5 when `first` is above 10, otherwise `first`. */
export function total(first: number, second: number): number {
  if (first > 10) {
    return second + 5;
  }
  return first;
}
