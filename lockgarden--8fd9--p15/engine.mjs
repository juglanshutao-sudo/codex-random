export const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
export const sum = values => values.reduce((total, value) => total + value, 0);

export function amount(level, water, gateIndex) {
  const gate = level.gates[gateIndex];
  if (!gate) return 0;
  const [from, to, type] = gate;
  const available = type === '平' ? Math.max(0, Math.floor((water[from] - water[to]) / 2)) : water[from];
  return Math.min(available, level.cap[to] - water[to]);
}

export function transfer(level, water, gateIndex) {
  const units = amount(level, water, gateIndex);
  if (!units) return null;
  const [from, to] = level.gates[gateIndex];
  const next = [...water];
  next[from] -= units;
  next[to] += units;
  return next;
}

// Each edge costs one opening. The first discovered goal has the fewest openings.
export function shortest(level, start = level.start) {
  const key = water => water.join(',');
  const root = key(start), goal = key(level.goal);
  if (root === goal) return [];
  const previous = new Map([[root, null]]);
  const frontier = [start];
  for (let cursor = 0; cursor < frontier.length; cursor++) {
    const water = frontier[cursor];
    for (let g = 0; g < level.gates.length; g++) {
      const next = transfer(level, water, g);
      if (!next) continue;
      const id = key(next);
      if (previous.has(id)) continue;
      previous.set(id, [key(water), g]);
      if (id === goal) {
        const moves = [];
        let back = id;
        while (back !== root) {
          const [parent, move] = previous.get(back);
          moves.push(move);
          back = parent;
        }
        return moves.reverse();
      }
      frontier.push(next);
    }
  }
  return null;
}

export function trace(level, moves) {
  const frames = [[...level.start]];
  for (const g of moves) {
    if (!Number.isInteger(g) || same(frames.at(-1), level.goal)) break;
    const next = transfer(level, frames.at(-1), g);
    if (!next) break;
    frames.push(next);
  }
  return frames;
}

export function status(level, water, used, limit) {
  if (same(water, level.goal)) return 'won';
  if (used >= limit) return 'spent';
  if (level.gates.every((_, i) => amount(level, water, i) === 0)) return 'stuck';
  return 'playing';
}

// Compare the best possible finish conditional on committing to each legal first gate.
// Tail excludes the committed move. A null tail means the goal is unreachable.
export function branches(level, water, remaining) {
  if (same(water, level.goal) || remaining < 1) return [];
  const choices = [];
  level.gates.forEach((_, gate) => {
    const after = transfer(level, water, gate);
    if (!after) return;
    const tail = shortest(level, after);
    const distance = tail === null ? null : 1 + tail.length;
    choices.push({gate, after, tail, distance, spare:distance === null ? null : remaining-distance});
  });
  return choices;
}
