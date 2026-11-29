export function passthrough(a: number, b: number): number {
  return inner(a, b);
}

export function assignDelegate(a: number): number {
  const r = inner(a);
  return r;
}

export function wrapper(a: number): void {
  inner(a);
}

export const arrowPass = (a: number) => inner(a);

export function transform(a: number): number {
  return inner(a + 1);
}

function inner(...args: number[]): number {
  return args.length;
}
