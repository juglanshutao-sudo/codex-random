export const SIDE = 7;
export const NAMES = ["Coral", "Tide"];
export const DIRECTIONS = [
  [-1, -1],
  [-1, 0],
  [-1, 1],
  [0, -1],
  [0, 1],
  [1, -1],
  [1, 0],
  [1, 1],
];
const CELLS = Array.from({ length: SIDE * SIDE }, (_, i) => i);
const RAYS = CELLS.map((i) =>
  DIRECTIONS.map(([dx, dy]) => {
    let x = (i % SIDE) + dx,
      y = Math.floor(i / SIDE) + dy;
    const result = [];
    while (x >= 0 && x < SIDE && y >= 0 && y < SIDE) {
      result.push(y * SIDE + x);
      x += dx;
      y += dy;
    }
    return result;
  }),
);
export const coord = (i) =>
  String.fromCharCode(65 + (i % SIDE)) + (1 + Math.floor(i / SIDE));
export function fromRows(rows) {
  const terrain = rows.join("");
  if (
    rows.length !== SIDE ||
    rows.some((r) => r.length !== SIDE) ||
    !/^[.#CT]+$/.test(terrain) ||
    [...["C", "T"]].some((c) => terrain.split(c).length !== 2)
  )
    throw Error("Invalid chart");
  return {
    terrain: terrain.replace(/[CT]/g, "."),
    pieces: [terrain.indexOf("C"), terrain.indexOf("T")],
    turn: 0,
  };
}
export function rays(state, from, other = state.pieces[1 - state.turn]) {
  const legal = [];
  for (const ray of RAYS[from])
    for (const cell of ray) {
      if (state.terrain[cell] !== "." || cell === other) break;
      legal.push(cell);
    }
  return legal;
}
export const slides = (s) => rays(s, s.pieces[s.turn]);
export const seals = (s, to) => rays(s, to);
export function moves(s) {
  return slides(s).flatMap((to) => seals(s, to).map((seal) => ({ to, seal })));
}
export function after(s, { to, seal }) {
  const pieces = s.pieces.slice();
  pieces[s.turn] = to;
  return {
    terrain: s.terrain.slice(0, seal) + "x" + s.terrain.slice(seal + 1),
    pieces,
    turn: 1 - s.turn,
  };
}
export function play(s, m) {
  if (
    !m ||
    !Number.isInteger(m.to) ||
    !Number.isInteger(m.seal) ||
    !slides(s).includes(m.to) ||
    !seals(s, m.to).includes(m.seal)
  )
    throw Error("Illegal slide or seal");
  return after(s, m);
}
export const winner = (s) => (slides(s).length ? null : 1 - s.turn);
export function queenDistances(s, side) {
  const start = s.pieces[side],
    other = s.pieces[1 - side],
    dist = CELLS.map(() => Infinity),
    queue = [start];
  dist[start] = 0;
  for (let k = 0; k < queue.length; k++) {
    const cell = queue[k];
    for (const next of rays(s, cell, other)) {
      if (dist[next] !== Infinity) continue;
      dist[next] = dist[cell] + 1;
      queue.push(next);
    }
  }
  return dist;
}
export function analyze(s) {
  const [a, b] = [queenDistances(s, 0), queenDistances(s, 1)];
  const counts = { coral: 0, tide: 0, shared: 0, stranded: 0 },
    owners = CELLS.map((i) => {
      if (s.terrain[i] !== "." || s.pieces.includes(i)) return null;
      const owner =
        a[i] === Infinity && b[i] === Infinity
          ? "stranded"
          : a[i] === Infinity
            ? "tide"
            : b[i] === Infinity
              ? "coral"
              : "shared";
      counts[owner]++;
      return owner;
    });
  const seen = new Set();
  const islands = [];
  for (const cell of CELLS) {
    if (s.terrain[cell] !== "." || seen.has(cell)) continue;
    const queue = [cell];
    seen.add(cell);
    for (let k = 0; k < queue.length; k++)
      for (const ray of RAYS[queue[k]]) {
        const next = ray[0];
        if (next === undefined || s.terrain[next] !== "." || seen.has(next))
          continue;
        seen.add(next);
        queue.push(next);
      }
    islands.push(queue);
  }
  return { counts, owners, islands, distances: [a, b] };
}
export const openCount = (s) => s.terrain.split(".").length - 3;
const NEIGHBORS = RAYS.map((rays) =>
  rays.filter((ray) => ray.length).map((ray) => ray[0]),
);
function walkingDistances(s, side) {
  // A one-cell flood cheaply estimates which side is closer to contested space.
  const dist = new Uint8Array(49).fill(64),
    queue = [s.pieces[side]],
    other = s.pieces[1 - side];
  dist[queue[0]] = 0;
  for (let at = 0; at < queue.length; at++) {
    const cell = queue[at];
    for (const next of NEIGHBORS[cell]) {
      if (dist[next] !== 64 || s.terrain[next] !== "." || next === other)
        continue;
      dist[next] = dist[cell] + 1;
      queue.push(next);
    }
  }
  return dist;
}
const staticScore = (s) => {
  const active = s.turn,
    opponent = 1 - active;
  const mine = rays(s, s.pieces[active], s.pieces[opponent]).length;
  if (!mine) return -1000 - openCount(s);
  const theirs = rays(s, s.pieces[opponent], s.pieces[active]).length;
  const ownDistance = walkingDistances(s, active),
    otherDistance = walkingDistances(s, opponent);
  let space = 0;
  for (const cell of CELLS) {
    if (s.terrain[cell] !== "." || s.pieces.includes(cell)) continue;
    const exclusive = ownDistance[cell] === 64 || otherDistance[cell] === 64;
    space +=
      Math.sign(otherDistance[cell] - ownDistance[cell]) * (exclusive ? 3 : 1);
  }
  return space + 2 * (mine - theirs);
};
function exact(s, memo) {
  const key = s.terrain + s.pieces.join(",") + ":" + s.turn;
  if (memo.has(key)) return memo.get(key);
  const children = moves(s);
  let score = -1000 - openCount(s);
  for (const m of children) score = Math.max(score, -exact(after(s, m), memo));
  memo.set(key, score);
  return score;
}
export function solveEndgame(s) {
  if (openCount(s) > 8)
    throw Error("Exact search supports up to eight open cells");
  const memo = new Map();
  return moves(s)
    .map((move) => ({ move, value: -exact(after(s, move), memo) }))
    .sort((a, b) => b.value - a.value);
}
export function choose(s) {
  if (openCount(s) <= 8) return solveEndgame(s)[0]?.move ?? null;
  const candidates = moves(s).map((move) => ({ move, s: after(s, move) }));
  for (const c of candidates) c.value = -staticScore(c.s);
  candidates.sort((a, b) => b.value - a.value);
  let best = -Infinity,
    chosen = null;
  for (const c of candidates.slice(0, 24)) {
    const enemy = moves(c.s);
    let worst = enemy.length ? Infinity : 1000 + openCount(c.s);
    for (const reply of enemy) {
      worst = Math.min(worst, staticScore(after(c.s, reply)));
      if (worst <= best) break;
    }
    if (worst > best) {
      best = worst;
      chosen = c.move;
    }
  }
  return chosen;
}
