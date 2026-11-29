import { useState } from "react";

function logged(target: unknown): void {
  void target;
}

@logged
export class Panel<T> {
  items: T[] = [];

  render(label: string, count: number): string {
    return label + count;
  }
}

export abstract class Shape {
  abstract area(): number;

  describe(): string {
    return "shape";
  }
}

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
