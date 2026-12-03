export const directions = [-1, 0, 1].flatMap(dr => [-1, 0, 1]
  .filter(dc => dr || dc).map(dc => [dr, dc]));
export const other = side => side === 'W' ? 'B' : 'W';
export const coord = (i, n) => String.fromCharCode(97 + i % n) + (n - Math.floor(i / n));
export const notation = (m, n) => coord(m[0], n) + '–' + coord(m[1], n) + '/' + coord(m[2], n);

export function rays(board, i) {
  const n = Math.sqrt(board.length);
  const found = [];
  for (const [dr, dc] of directions) {
    let r = Math.floor(i / n) + dr, c = i % n + dc;
    while (r >= 0 && r < n && c >= 0 && c < n && board[r*n+c] === '.') {
      found.push(r*n+c);
      r += dr;
      c += dc;
    }
  }
  return found;
}

export function slide(board, from, to) {
  const next = Array.from(board);
  next[to] = next[from];
  next[from] = '.';
  return next.join('');
}

export function shots(board, from, to) {
  return rays(slide(board, from, to), to);
}

export function moves(board, side) {
  const results = [];
  for (let i = 0; i < board.length; i++) {
    if (board[i] !== side) continue;
    for (const to of rays(board, i)) {
      for (const wall of shots(board, i, to)) results.push([i, to, wall]);
    }
  }
  return results;
}

export function apply(board, [from, to, wall]) {
  const next = Array.from(slide(board, from, to));
  next[wall] = '#';
  return next.join('');
}

export function legal(board, side, m) {
  return Array.isArray(m) && m.length === 3 && m.every(Number.isInteger)
    && board[m[0]] === side && rays(board, m[0]).includes(m[1])
    && shots(board, m[0], m[1]).includes(m[2]);
}

export const mobile = (board, side) => Array.from(board).some((p, i) => p === side && rays(board, i).length > 0);

export function components(board) {
  const n = Math.sqrt(board.length);
  const tags = Array(board.length).fill(null), regions = [];
  for (let i = 0; i < board.length; i++) {
    if (board[i] === '#' || tags[i] !== null) continue;
    const cells = [i], id = regions.length;
    tags[i] = id;
    const colors = new Set();
    let free = 0;
    for (let k = 0; k < cells.length; k++) {
      const cell = cells[k];
      if (board[cell] === '.') free++; else colors.add(board[cell]);
      for (const [dr, dc] of directions) {
        const r = Math.floor(cell/n) + dr, c = cell%n + dc, j = r*n+c;
        if (r < 0 || r >= n || c < 0 || c >= n || board[j] === '#' || tags[j] !== null) continue;
        cells.push(j);
        tags[j] = id;
      }
    }
    const owner = colors.size === 2 ? 'shared' : [...colors][0] || 'vacant';
    regions.push({owner, free, cells});
  }
  return {tags, regions};
}

// Solve all children. Distance chooses the fastest forced win or longest resistance.
export function solve(board, side, memo = new Map()) {
  const key = side + board;
  if (memo.has(key)) return memo.get(key);
  let best = {win:false, distance:0, move:null};
  for (const move of moves(board, side)) {
    const child = solve(apply(board, move), other(side), memo);
    const win = !child.win, distance = child.distance + 1;
    if (!best.move || (win && !best.win) ||
        (win === best.win && (win ? distance < best.distance : distance > best.distance))) {
      best = {win, distance, move};
    }
  }
  memo.set(key, best);
  return best;
}

export function standard() {
  return ['...B..B...', '..........', '..........', 'B........B', '..........',
    '..........', 'W........W', '..........', '..........', '...W..W...'].join('');
}
