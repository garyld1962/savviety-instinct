/**
 * Control flow that sits in a statement's header, not in its body.
 *
 * @remarks
 * Every other fixture puts its booleans and ternaries in plain statements,
 * so the adapter could stop walking `if` conditions, loop headers and
 * `switch` values without any test noticing. Each function here has
 * control flow that only those walks can reach. Serves PZA-FR-5.
 */

/**
 * Has a `&&` in an `if` condition, a `||` in a `while` header and a
 * ternary as a `switch` value.
 *
 * @remarks
 * The three bodies hold no control flow of their own, so each boolean
 * sequence and the ternary can only come from a header walk.
 *
 * @param a - First operand of each header expression.
 * @param b - Second operand of each header expression.
 * @returns A number that tells the taken path apart.
 */
export function headers(a: boolean, b: boolean): number {
  if (a && b) {
    return 1;
  }
  while (a || b) {
    return 2;
  }
  switch (a ? 1 : 2) {
    case 1:
      return 3;
    default:
      return 4;
  }
}

/**
 * Has a `??` chain as its only boolean expression.
 *
 * @remarks
 * No `&&` or `||` appears, so the one boolean sequence exists only if
 * `??` counts as a boolean operator.
 *
 * @param a - Preferred value.
 * @param b - First fallback.
 * @param c - Last fallback.
 * @returns The first operand that is neither `null` nor `undefined`.
 */
export function nullish(a: number | null, b: number | null, c: number): number {
  return a ?? b ?? c;
}
