export function plain(a: number): number {
  return a;
}

export const POST = async (req: string): Promise<string> => {
  const body = await fetchBody(req);
  return body;
};

const named = function (x: number) {
  return x * 2;
};

function* gen(n: number) {
  yield n;
}

class Service {
  run(value: number): number {
    return value;
  }

  get size(): number {
    return 1;
  }

  handler = (v: number) => v + 1;
}

export function withCallback(items: number[]) {
  return items.map((i) => {
    if (i > 1) {
      return i;
    }
    return 0;
  });
}
