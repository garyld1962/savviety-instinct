export function branches(a: number, b: number | null): number {
  if (a > 1) {
    return 1;
  } else if (a > 0) {
    return 2;
  } else {
    return 3;
  }
}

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

export function guarded(path: string): string {
  try {
    return path;
  } catch (e) {
    return "";
  }
}

export function pick(kind: number): string {
  switch (kind) {
    case 1:
    case 2:
      return "low";
    default:
      return "other";
  }
}

export function pickValue(a: number | null, b: number | null): number {
  const t = a ? 1 : 2;
  return (a ?? b ?? t) && (a || b) ? 1 : 0;
}
