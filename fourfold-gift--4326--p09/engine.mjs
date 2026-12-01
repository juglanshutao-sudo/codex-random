export const IDS = Array.from({length: 16}, (_, i) => i);
export const LINES = [
  ...[0, 1, 2, 3].map(row => [0, 1, 2, 3].map(col => row * 4 + col)),
  ...[0, 1, 2, 3].map(col => [0, 1, 2, 3].map(row => row * 4 + col)),
  [0, 5, 10, 15], [3, 6, 9, 12]
];
export const TRAITS = [['麦金', '朱红'], ['圆形', '方形'], ['实心', '穿孔'], ['素面', '刻纹']];
export const coord = cell => 'ABCD'[Math.floor(cell / 4)] + (cell % 4 + 1);
export const traits = piece => TRAITS.map((names, bit) => names[(piece >> bit) & 1]);
export const fresh = () => ({board: Array(16).fill(-1), pool: IDS.slice(), phase: 'give', actor: 0, hand: -1, lines: [], winner: null});
export const legal = state => state.phase === 'give' ? state.pool : state.phase === 'place' ? IDS.filter(i => state.board[i] < 0) : [];

export function matching(pieces) {
  const ones = pieces.reduce((mask, piece) => mask & piece, 15);
  const zeros = pieces.reduce((mask, piece) => mask & ~piece, 15);
  return ones | zeros;
}
export function wins(board, changed) {
  const result = [];
  for (const cells of LINES) {
    if (!cells.includes(changed)) continue;
    const pieces = cells.map(i => board[i]);
    if (pieces.includes(-1)) continue;
    const mask = matching(pieces);
    if (mask) result.push({cells, attributes: traits(pieces[0]).filter((_, bit) => mask & (1 << bit))});
  }
  return result;
}
export function play(state, value) {
  if (!Number.isInteger(value) || !legal(state).includes(value)) throw Error('这一步不符合当前局面');
  if (state.phase === 'give') {
    return {...state, pool: state.pool.filter(i => i !== value), actor: 1 - state.actor, hand: value, phase: 'place'};
  }
  const board = state.board.slice();
  board[value] = state.hand;
  const lines = wins(board, value);
  return {...state, board, lines, hand: -1, phase: lines.length || !state.pool.length ? 'end' : 'give',
    winner: lines.length ? state.actor : null};
}
export const replay = actions => actions.reduce(play, fresh());
export function record(mode, actions) {
  return {format: 'fourfold-gift/1', mode, moves: actions.map((v, i) => i % 2 ? {place: coord(v)} : {give: v})};
}
export function readRecord(data) {
  if (!data || data.format !== 'fourfold-gift/1' || !['solo','duo'].includes(data.mode) ||
      !Array.isArray(data.moves) || data.moves.length > 32) throw Error('棋谱格式、模式或长度有误');
  let state = fresh();
  const actions = [];
  for (const [index, item] of data.moves.entries()) {
    const gift = index % 2 === 0;
    let value = gift ? item?.give : IDS.find(i => coord(i) === item?.place);
    if (!item || Object.keys(item).length !== 1 || !Number.isInteger(value)) throw Error('第 ' + (index + 1) + ' 手记录有误');
    try { state = play(state, value); } catch { throw Error('第 ' + (index + 1) + ' 手不合法'); }
    actions.push(value);
  }
  return {mode: data.mode, actions, state};
}

// A threat is a three-piece line with at least one common feature.
export function threats(board) {
  const result = [];
  for (const cells of LINES) {
    const filled = cells.map(i => board[i]).filter(n => n >= 0);
    if (filled.length !== 3) continue;
    const mask = matching(filled);
    if (mask) result.push({cell: cells.find(i => board[i] < 0), mask, sample: filled[0]});
  }
  return result;
}
export const winningCells = (lines, piece) => [...new Set(lines.filter(line => ((~(line.sample ^ piece)) & line.mask) !== 0).map(line => line.cell))];

function forecast(state) {
  if (state.phase === 'end') return state.winner === null ? 0 : 100 + state.pool.length;
  const watch = threats(state.board);
  if (state.phase === 'place') {
    if (winningCells(watch, state.hand).length) return 100 + state.pool.length;
    return 0;
  }
  const safe = state.pool.filter(piece => !winningCells(watch, piece).length).length;
  if (!safe) return -100 - state.pool.length + 1;
  return (state.pool.length - safe) / state.pool.length;
}
function value(state, depth, alpha, beta) {
  if (state.phase === 'end' || depth <= 0) return forecast(state);
  let best = -Infinity;
  const switching = state.phase === 'give';
  for (const action of legal(state)) {
    const next = play(state, action);
    const score = switching ? -value(next, depth - 1, -beta, -alpha) : value(next, depth - 1, alpha, beta);
    best = Math.max(best, score);
    alpha = Math.max(alpha, best);
    if (alpha >= beta) break;
  }
  return best;
}
export function analysis(state) {
  if (state.phase === 'end') return {exact: true, depth: 0, choices: []};
  const empty = state.board.filter(i => i === -1).length;
  const exact = empty <= 5;
  const depth = exact ? empty * 2 : empty <= 9 ? 4 : 3;
  const switching = state.phase === 'give';
  const choices = legal(state).map(action => {
    const next = play(state, action);
    const score = value(next, depth - 1, -Infinity, Infinity) * (switching ? -1 : 1);
    return {action, score: score || 0};
  });
  return {exact, depth, choices};
}
export function choose(state) {
  const choices = analysis(state).choices;
  if (!choices.length) throw Error('本局已结束');
  const best = Math.max(...choices.map(c => c.score));
  // Rotate equivalent moves with position so ties do not always mimic reading order.
  const tied = choices.filter(c => c.score === best);
  const signature = state.board.reduce((h, p, i) => (h + (p + 2) * (i + 3)) % 619, state.hand + 2);
  return tied[signature % tied.length].action;
}
