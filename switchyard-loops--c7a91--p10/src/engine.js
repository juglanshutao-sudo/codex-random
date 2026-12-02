// Clockwise sides: north, east, south, west. Each bit chooses two quarter arcs.
const exits = [[1, 0, 3, 2], [3, 2, 1, 0]];

export function board(n) {
  if (![3, 4].includes(n)) throw new RangeError('Choose a 3×3 or 4×4 chart.');
  const outer = [], next = new Int16Array(n * n * 4).fill(-1);
  for (let k = 0; k < n; k++) outer.push(k * 4);
  for (let k = 0; k < n; k++) outer.push((k * n + n - 1) * 4 + 1);
  for (let k = 0; k < n; k++) outer.push((n * n - 1 - k) * 4 + 2);
  for (let k = 0; k < n; k++) outer.push((n - k - 1) * n * 4 + 3);
  for (let i = 0; i < n * n; i++) {
    const col = i % n;
    if (i >= n) next[4 * i] = (i - n) * 4 + 2;
    if (col < n - 1) next[4 * i + 1] = (i + 1) * 4 + 3;
    if (i < n * (n - 1)) next[4 * i + 2] = (i + n) * 4;
    if (col) next[4 * i + 3] = (i - 1) * 4 + 1;
  }
  return {n, outer, next, port: new Map(outer.map((h, i) => [h, i]))};
}

export function trace(b, mask) {
  const visited = new Uint8Array(b.next.length);
  const paths = [], loops = [], pairs = [];
  function walk(start) {
    const arcs = [];
    let at = start, end = null;
    while (!visited[at]) {
      const tile = at >> 2, entry = at & 3;
      const exit = exits[(mask >> tile) & 1][entry];
      const other = tile * 4 + exit;
      visited[at] = visited[other] = 1;
      arcs.push([tile, entry, exit]);
      if (b.next[other] < 0) { end = b.port.get(other); break; }
      at = b.next[other];
    }
    return {arcs, end};
  }
  for (const [start, h] of b.outer.entries()) {
    if (visited[h]) continue;
    const path = walk(h);
    pairs.push([start, path.end]);
    paths.push({...path, start});
  }
  for (let h = 0; h < visited.length; h++) {
    if (!visited[h]) loops.push(walk(h).arcs);
  }
  return {mask, paths, loops, pairs, key: signature(pairs, loops.length)};
}
export const sides = ['north','east','south','west'];
export function bendDescription(mask, tile) {
  const wiring = exits[(mask >> tile) & 1];
  return wiring.flatMap((to, from) => from < to ? [sides[from]+' to '+sides[to]] : []).join(' and ');
}
export function itinerary(arcs, reversed) {
  if (!reversed) return arcs;
  return Array.from(arcs, ([tile,entry,exit])=>[tile,exit,entry]).reverse();
}
export const signature = (pairs, rings) => pairs.map(p => p.join('-')).join(',') + '/' + rings;
export const activeTiles = level => Array.from({length: level.n ** 2}, (_, i) => i).filter(i => !level.fixed.includes(i));
export function popcount(bits) {
  let count = 0;
  while (bits) { bits &= bits - 1; count++; }
  return count;
}
export function legalMasks(level) {
  const masks = [level.start];
  for (const tile of activeTiles(level)) {
    const size = masks.length;
    for (let k = 0; k < size; k++) masks.push(masks[k] ^ (1 << tile));
  }
  return masks;
}
export function solutions(level, b = board(level.n)) {
  const goal = signature(level.pairs, level.rings);
  return legalMasks(level).filter(mask => trace(b, mask).key === goal);
}
export function nearest(mask, answers) {
  if (!answers.length) throw new Error('Chart has no legal solution.');
  let distance = Infinity, difference = 0;
  for (const answer of answers) {
    const delta = mask ^ answer, steps = popcount(delta);
    if (steps < distance) { distance = steps; difference = delta; }
  }
  let tile = 0;
  while (difference && !((difference >> tile) & 1)) tile++;
  return {distance, tile: distance ? tile : null};
}
export const portName = id => String.fromCharCode(65 + id);
export const tileName = (id, n) => String.fromCharCode(65 + id % n) + (1 + Math.floor(id / n));
