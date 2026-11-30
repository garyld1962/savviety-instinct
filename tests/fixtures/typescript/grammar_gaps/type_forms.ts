export type * from "./shapes_a";
export type * as shapes from "./shapes_b";

declare function importOriginal<T>(): Promise<T>;

export async function loadActual(): Promise<unknown> {
  const actual = await importOriginal<typeof import("./shapes_a")>();
  return actual;
}

declare const smaller: boolean;

export async function loadVariants(): Promise<unknown> {
  const indexed = await importOriginal<typeof import("./shapes_a")["default"]>();
  const several = await importOriginal<typeof import("./shapes_a") | null, string>();
  const optional = smaller < true || (await importOriginal<import("./shapes_b").Shape>?.());
  return [indexed, several, optional];
}
