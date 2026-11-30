export type * from "./shapes_a";
export type * as shapes from "./shapes_b";

declare function importOriginal<T>(): Promise<T>;

export async function loadActual(): Promise<unknown> {
  const actual = await importOriginal<typeof import("./shapes_a")>();
  return actual;
}
