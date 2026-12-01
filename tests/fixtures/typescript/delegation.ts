/**
 * Functions whose bodies only hand their work to another function, and one
 * that changes its argument first.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Returns the result of {@link inner} called with both arguments unchanged. */
export function passthrough(a: number, b: number): number {
  return inner(a, b);
}

/** Stores the result of {@link inner} in a local and returns that local. */
export function assignDelegate(a: number): number {
  const r = inner(a);
  return r;
}

/** Calls {@link inner} and returns nothing. */
export function wrapper(a: number): void {
  inner(a);
}

/** Arrow function whose expression body is one call to {@link inner}. */
export const arrowPass = (a: number) => inner(a);

/** Calls {@link inner} with its argument plus one and returns the result. */
export function transform(a: number): number {
  return inner(a + 1);
}

/** Returns how many arguments it received. */
function inner(...args: number[]): number {
  return args.length;
}
