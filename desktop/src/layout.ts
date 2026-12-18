export function project(x: any) {
  const s: number[][] = x.screens || [x.work];
  const edge = (i: number) => s.map((r) => r[i]);
  const l = Math.min(...edge(0)),
    t = Math.min(...edge(1)),
    w = Math.max(...edge(2)) - l,
    h = Math.max(...edge(3)) - t;
  const [a, b, c, d] = x.rect;
  return {
    left: (100 * (a - l)) / w + "%",
    top: (100 * (b - t)) / h + "%",
    width: (100 * (c - a)) / w + "%",
    height: (100 * (d - b)) / h + "%",
  };
}
