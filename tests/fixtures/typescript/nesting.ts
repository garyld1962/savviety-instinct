/**
 * Control flow nested inside `switch` arms, ternaries, `catch` and `finally`.
 *
 * @remarks
 * Fixture for the TypeScript adapter tests. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
 * @see docs/plans/2026-11-29-polyglot-zombie-alignment.md
 */

/** Holds an `if` in one `switch` arm and a second `switch` in another. */
export function nestedSwitch(kind: number, flag: boolean): string {
  switch (kind) {
    case 1:
      if (flag) {
        return "one";
      }
      return "uno";
    case 2:
      switch (flag) {
        case true:
          return "two";
        default:
          return "dos";
      }
    default:
      return "other";
  }
}

/** Holds one ternary inside the true branch of another. */
export function nestedTernary(a: number, b: number): number {
  return a > 0 ? (b > 0 ? 1 : 2) : 3;
}

/** Holds an `if` inside a `catch` block. */
export function catchWithIf(path: string): string {
  try {
    return path;
  } catch (e) {
    if (path) {
      return "retry";
    }
    return "";
  }
}

/** Holds an `if` inside a `finally` block. */
export function finallyWithIf(path: string): string {
  let result = "";
  try {
    result = path;
  } catch (e) {
    result = "failed";
  } finally {
    if (result) {
      result = result.trim();
    }
  }
  return result;
}
