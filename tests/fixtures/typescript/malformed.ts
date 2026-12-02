/**
 * One well-formed function followed by a declaration that is cut off partway.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Well-formed function that returns its argument. */
export function good(a: number): number {
  return a;
}

/** Declaration cut off inside its parameter list. */
export function broken( {
  if (
