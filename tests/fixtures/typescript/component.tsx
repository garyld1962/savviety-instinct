/**
 * TSX source with a decorated generic class, an abstract class and a
 * component that returns JSX.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

import { useState } from "react";

/** Class decorator that does nothing with its target. */
function logged(target: unknown): void {
  void target;
}

/** Decorated generic class with one field and one method. */
@logged
export class Panel<T> {
  /** The items the panel holds. */
  items: T[] = [];

  /** Returns `label` followed by `count`. */
  render(label: string, count: number): string {
    return label + count;
  }
}

/** Abstract class with one abstract and one concrete method. */
export abstract class Shape {
  /** Area of the shape; each subclass supplies it. */
  abstract area(): number;

  /** Returns the word "shape". */
  describe(): string {
    return "shape";
  }
}

/**
 * Component with a state hook, a nested arrow callback and JSX that holds an
 * inline handler and a `&&` expression.
 */
export function Counter(props: { start: number }) {
  const [n, setN] = useState(props.start);
  const items = [1, 2, 3].map((x) => {
    if (x > n) {
      return x;
    }
    return n;
  });
  return (
    <div className="counter">
      <button onClick={() => setN(n + 1)}>{items.length}</button>
      {n > 0 && <span>positive</span>}
    </div>
  );
}
