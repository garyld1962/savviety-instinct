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

export function nestedTernary(a: number, b: number): number {
  return a > 0 ? (b > 0 ? 1 : 2) : 3;
}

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
