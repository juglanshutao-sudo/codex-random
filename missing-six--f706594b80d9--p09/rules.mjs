export const faces = [1, 2, 3, 4, 5, 6];
export const home = [0, 1, 2, 5, 6, 10];
export const normal = [[1, 3, 5, 2, 6, 4], [1, 3, 5, 2, 6, 4]];
export const label = p => 'ABCDE'[p % 5] + (1 + Math.floor(p / 5));
export const sideName = s => s === 1 ? '琥珀' : '白瓷';
export function initial(layout = normal) {
  if (!Array.isArray(layout) || layout.length !== 2 ||
      !layout.every(a => Array.isArray(a) && a.length === 6 && faces.every(n => a.includes(n)))) {
    throw Error('布阵须为两组 1 至 6 的排列');
  }
  const board = Array(25).fill(0);
  home.forEach((p, i) => { board[p] = layout[0][i]; board[24 - p] = -layout[1][i]; });
  return {board, side:1, winner:0, reason:''};
}
export function alive(board, side) {
  return faces.filter(n => board.includes(side*n));
}
export function eligible(numbers, die) {
  if (numbers.includes(die)) return [die];
  const lower = Math.max(0, ...numbers.filter(n => n < die));
  const upper = Math.min(7, ...numbers.filter(n => n > die));
  return [lower, upper].filter(n => n >= 1 && n <= 6);
}
export function coverage(numbers, n) {
  return faces.filter(f => eligible(numbers, f).includes(n));
}
export function targets(pos, side) {
  const x = pos % 5, y = Math.floor(pos / 5);
  const result = [];
  for (const [dx,dy] of [[side,0],[0,side],[side,side]]) {
    if (x+dx >= 0 && x+dx < 5 && y+dy >= 0 && y+dy < 5) result.push((y+dy)*5 + x+dx);
  }
  return result;
}
export function choices(state, roll) {
  if (state.winner) return [];
  const pieces = alive(state.board, state.side);
  if (pieces.length === 1) return roll === 0 ? pieces : [];
  return faces.includes(roll) ? eligible(pieces, roll) : [];
}
export function play(state, roll, from, to) {
  const {board,side} = state;
  if (!Number.isInteger(from) || !Number.isInteger(to) ||
      !choices(state,roll).includes(board[from]*side) || !targets(from,side).includes(to)) {
    throw Error('棋谱含非法骰面、棋子或落点');
  }
  const next = board.slice();
  next[to] = board[from];
  next[from] = 0;
  const reason = to === (side === 1 ? 24 : 0) ? '抵达对角' :
    alive(next,-side).length === 0 ? '清空对手' : '';
  return {board:next, side:-side, winner:reason ? side : 0, reason};
}
export function replay(data) {
  if (data?.version !== 1 || !Array.isArray(data.moves) || data.moves.length > 96) throw Error('棋谱格式不受支持');
  const states = [initial(data.layout)];
  if (!data.layout) throw Error('缺少布阵');
  for (const m of data.moves) {
    if (!Array.isArray(m) || m.length !== 3) throw Error('每手应含骰面、起点、落点');
    states.push(play(states.at(-1), ...m));
  }
  if (data.pending !== null && !choices(states.at(-1),data.pending).length) throw Error('保存的待走骰面无效');
  return states;
}
export function fresh(layout = normal) {
  return {version:1,layout:layout.map(a=>a.slice()),moves:[],pending:null};
}
export function randomIndex(size) {
  const word = new Uint32Array(1), limit = 2**32 - (2**32 % size);
  do { crypto.getRandomValues(word); } while (word[0] >= limit);
  return word[0] % size;
}
export function describe(state, move) {
  const [roll,from,to] = move, stone = state.board[from], taken = state.board[to];
  return {side:sideName(state.side), stone:Math.abs(stone), roll:roll || '免掷',
    route:label(from)+' → '+label(to), capture:taken ? (stone*taken > 0 ? '收己' : '吃敌')+Math.abs(taken) : ''};
}
