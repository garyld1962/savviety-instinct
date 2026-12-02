/**
 * One function with the same structure as the one in `shapes_a.ts`, under
 * different identifiers and literals.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Returns `right` plus 7 when `left` is above 99, otherwise `left`. */
export function sum(left: number, right: number): number {
  if (left > 99) {
    return right + 7;
  }
  return left;
}
