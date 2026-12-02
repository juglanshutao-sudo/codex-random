export const directions = {
  U: {x: 0, y: -1, name: 'up', arrow: '↑'},
  R: {x: 1, y: 0, name: 'right', arrow: '→'},
  D: {x: 0, y: 1, name: 'down', arrow: '↓'},
  L: {x: -1, y: 0, name: 'left', arrow: '←'}
};
export const fruit = ['Apple', 'Pear', 'Plum'];

export function parse(rows) {
  const width = rows[0]?.length;
  const height = rows.length;
  if (!width || rows.some(row => row.length !== width || /[^.ABCabc#]/.test(row))) throw Error('Invalid plot');
  const cells = rows.join('');
  const start = [], goals = [];
  for (const token of 'ABC') {
    const home = token.toLowerCase();
    if (!cells.includes(token) && !cells.includes(home)) continue;
    if (cells.split(token).length !== 2 || cells.split(home).length !== 2 || start.length !== 'ABC'.indexOf(token)) throw Error('Invalid fruit pair');
    start.push(cells.indexOf(token)); goals.push(cells.indexOf(home));
  }
  if (!start.length) throw Error('Empty orchard');
  return {width, height, cells, start, goals};
}

// Along the fall line a piece can depend only on a piece ahead of it. Resolve
// these dependencies from the leading edge. A harvested fruit immediately
// vacates the lane. Disjoint lanes share no cells and may resolve in any order.
export function tilt(board, positions, dir) {
  const {x: dx, y: dy} = directions[dir];
  const {width, height, cells, goals} = board;
  const next = positions.slice(), endpoints = positions.slice();
  const projection = pos => (pos % width) * dx + Math.floor(pos / width) * dy;
  const active = positions.map((pos, id) => ({pos, id})).filter(p => p.pos >= 0);
  active.sort((a, b) => projection(b.pos) - projection(a.pos));
  const stopped = new Set();
  for (const {pos, id} of active) {
    let x = pos % width, y = Math.floor(pos / width);
    while (true) {
      const xx = x + dx, yy = y + dy, cell = yy * width + xx;
      if (xx < 0 || yy < 0 || xx >= width || yy >= height || cells[cell] === '#' || stopped.has(cell)) break;
      x = xx; y = yy; endpoints[id] = cell;
      if (cell === goals[id]) { next[id] = -1; break; }
    }
    if (next[id] >= 0) {next[id] = endpoints[id]; stopped.add(next[id]);}
  }
  return {next, endpoints, changed: next.some((pos, id) => pos !== positions[id])};
}

export function won(positions) { return positions.every(p => p === -1); }

// FIFO expansion in unit-cost changed tilts certifies the first goal is optimal.
export function solve(board, positions = board.start, limit = Infinity) {
  const queue = [{positions, path: ''}];
  const seen = new Set([positions.join(',')]);
  for (let i = 0; i < queue.length; i++) {
    const {positions: state, path} = queue[i];
    if (won(state)) return {path, searched: i + 1};
    if (path.length >= limit) continue;
    for (const dir of Object.keys(directions)) {
      const {next} = tilt(board, state, dir), key = next.join(',');
      if (seen.has(key)) continue;
      seen.add(key); queue.push({positions: next, path: path + dir});
    }
  }
  return {path: null, searched: queue.length};
}

export function replay(board, route, budget) {
  if (typeof route !== 'string' || route.length > budget) return null;
  const states = [board.start];
  for (const dir of route) {
    if (!Object.hasOwn(directions, dir) || won(states.at(-1))) return null;
    const move = tilt(board, states.at(-1), dir);
    if (!move.changed) return null;
    states.push(move.next);
  }
  return states;
}
