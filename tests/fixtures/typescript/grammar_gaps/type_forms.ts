/**
 * Star type re-exports, and import types used as type arguments
 * of a call.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

export type * from "./shapes_a";
export type * as shapes from "./shapes_b";

/** Declared generic loader with no body. */
declare function importOriginal<T>(): Promise<T>;

/** Awaits one call whose type argument is a `typeof` import type. */
export async function loadActual(): Promise<unknown> {
  const actual = await importOriginal<typeof import("./shapes_a")>();
  return actual;
}

/** Declared flag compared with `<` in {@link loadVariants}. */
declare const smaller: boolean;

/**
 * Awaits calls whose type arguments are an indexed import type, a union with
 * a second argument, and an import type before an optional call.
 */
export async function loadVariants(): Promise<unknown> {
  const indexed = await importOriginal<typeof import("./shapes_a")["default"]>();
  const several = await importOriginal<typeof import("./shapes_a") | null, string>();
  const optional = smaller < true || (await importOriginal<import("./shapes_b").Shape>?.());
  return [indexed, several, optional];
}
