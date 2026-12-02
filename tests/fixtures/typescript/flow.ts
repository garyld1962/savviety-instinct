/**
 * One function for each control-flow form the adapter maps: branches, loops,
 * `try`/`catch`, `switch` and expression-level choices.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Returns 1, 2 or 3 through an `if` / `else if` / `else` chain. */
export function branches(a: number, b: number | null): number {
  if (a > 1) {
    return 1;
  } else if (a > 0) {
    return 2;
  } else {
    return 3;
  }
}

/** Adds to a total in a `for`, a `for…of`, a `while` and a `do…while` loop. */
export function loops(xs: number[]): number {
  let total = 0;
  for (let i = 0; i < xs.length; i++) {
    total += i;
  }
  for (const x of xs) {
    total += x;
  }
  while (total > 100) {
    total -= 1;
  }
  do {
    total += 1;
  } while (total < 5);
  return total;
}

/** Returns `path` from a `try` block, or an empty string from its `catch`. */
export function guarded(path: string): string {
  try {
    return path;
  } catch (e) {
    return "";
  }
}

/** Names `kind` with a `switch` in which case 1 falls through to case 2. */
export function pick(kind: number): string {
  switch (kind) {
    case 1:
    case 2:
      return "low";
    default:
      return "other";
  }
}

/** Combines a ternary, a `??` chain and a `||` inside a second ternary. */
export function pickValue(a: number | null, b: number | null): number {
  const t = a ? 1 : 2;
  return (a ?? b ?? t) && (a || b) ? 1 : 0;
}
