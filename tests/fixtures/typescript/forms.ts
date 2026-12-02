/**
 * One declaration for each named function form, a class with three kinds of
 * member, and an anonymous callback.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Function declaration that returns its argument. */
export function plain(a: number): number {
  return a;
}

/** Exported async arrow function that awaits `fetchBody` and returns the body. */
export const POST = async (req: string): Promise<string> => {
  const body = await fetchBody(req);
  return body;
};

/** Function expression bound to a name; returns twice its argument. */
const named = function (x: number) {
  return x * 2;
};

/** Generator that yields its argument once. */
function* gen(n: number) {
  yield n;
}

/** Class with a method, a getter and an arrow-function field. */
class Service {
  /** Returns its argument. */
  run(value: number): number {
    return value;
  }

  /** Always 1. */
  get size(): number {
    return 1;
  }

  /** Arrow function held in a field; returns its argument plus one. */
  handler = (v: number) => v + 1;
}

/** Maps `items` through an anonymous callback that holds an `if`. */
export function withCallback(items: number[]) {
  return items.map((i) => {
    if (i > 1) {
      return i;
    }
    return 0;
  });
}
