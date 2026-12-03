export const N = 11, throne = 60, corners = [0, 10, 110, 120];
export const opposite = side => side === 'A' ? 'D' : 'A';
export const owner = piece => piece === 'K' ? 'D' : piece;
export const coord = i => String.fromCharCode(65 + i % N) + (N - Math.floor(i / N));
export function index(name) {
  if (!/^[A-K](?:[1-9]|10|11)$/.test(name)) throw Error('无效坐标');
  return (N - Number(name.slice(1))) * N + name.charCodeAt(0) - 65;
}
const dirs = [[-1,0],[1,0],[0,-1],[0,1]];
function step(i, [dx,dy]) {
  const x = i % N + dx, y = Math.floor(i / N) + dy;
  return x < 0 || y < 0 || x >= N || y >= N ? -1 : y * N + x;
}
export const adjacent = i => dirs.map(d => step(i,d)).filter(j => j >= 0);
const edge = i => i < N || i >= N * (N - 1) || i % N === 0 || i % N === N - 1;
export function layout(A, D, K) {
  const b = Array(N*N).fill('.');
  for (const [piece,list] of Object.entries({A,D,K})) {
    for (const n of list.trim().split(/\s+/).filter(Boolean)) {
      const i = index(n);
      if (b[i] !== '.') throw Error('棋子重叠');
      b[i] = piece;
    }
  }
  return b;
}
export function targets(board, from) {
  const p = board[from], moves = [];
  if (!p || p === '.') return moves;
  for (const d of dirs) {
    for (let i = step(from,d); i >= 0 && board[i] === '.'; i = step(i,d)) {
      if (p === 'K' || (i !== throne && !corners.includes(i))) moves.push(i);
    }
  }
  return moves;
}
export function movesFor(board, side) {
  const result = [];
  board.forEach((p,from) => {
    if (owner(p) === side) for (const to of targets(board,from)) result.push([from,to]);
  });
  return result;
}
function canMove(board, side) {
  return board.some((p,i) => owner(p) === side && targets(board,i).length > 0);
}
function interiorBoundary(board, blocks) {
  const seen = new Set(), wall = new Set();
  for (let i = 0; i < board.length; i++) {
    if (owner(board[i]) !== 'D' || seen.has(i)) continue;
    const queue = [i];
    seen.add(i);
    for (let n = 0; n < queue.length; n++) {
      const pos = queue[n];
      if (edge(pos)) return null;
      for (const next of adjacent(pos)) {
        if (blocks(next)) wall.add(next);
        else if (!seen.has(next)) {seen.add(next); queue.push(next);}
      }
    }
  }
  return wall;
}
export function surround(board) {
  // Adjacent corners of black squares block a rook's orthogonal passage.
  const boundary = interiorBoundary(board, i => board[i] === 'A');
  if (!boundary) return [];
  const visited = new Set();
  for (const seed of boundary) {
    if (visited.has(seed)) continue;
    const group = new Set([seed]), queue = [seed];
    visited.add(seed);
    for (let n = 0; n < queue.length; n++) {
      for (const d of [...dirs,[-1,-1],[1,-1],[1,1],[-1,1]]) {
        const i = step(queue[n],d);
        if (i >= 0 && board[i] === 'A' && !visited.has(i)) {
          visited.add(i); group.add(i); queue.push(i);
        }
      }
    }
    // Require one continuous cordon around all white pieces. Remove redundant
    // cells so an attacker standing inside the enclosure isn't drawn as a wall.
    if (!interiorBoundary(board, i => group.has(i))) continue;
    for (const stone of [...group]) {
      group.delete(stone);
      if (!interiorBoundary(board, i => group.has(i))) group.add(stone);
    }
    return [...group].sort((a,b) => a-b);
  }
  return [];
}
function captureKing(board,king) {
  const near = adjacent(king);
  if (edge(king)) {
    return !board.includes('D') && near.every(i => board[i] === 'A') ? near : [];
  }
  return near.every(i => board[i] === 'A' || i === throne) ? near : [];
}
function anchor(board,i,side) {
  if (i < 0) return false;
  return owner(board[i]) === side || corners.includes(i) ||
    (i === throne && (side === 'D' || board[i] === '.'));
}
export function line(from,to) {
  const d = from % N === to % N ? Math.sign(to - from)*N : Math.sign(to - from);
  const cells = [from];
  if (d) for (let i=from; i !== to;) {i += d; cells.push(i);}
  return cells;
}
export function move(board, side, from, to) {
  if (owner(board[from]) !== side || !targets(board,from).includes(to)) throw Error('该步不合法');
  const next = board.slice(), enemy = opposite(side), captures = [];
  next[to] = next[from]; next[from] = '.';
  for (const d of dirs) {
    const victim = step(to,d);
    if (victim < 0 || next[victim] !== enemy) continue;
    const support = step(victim,d);
    if (anchor(next,support,side)) captures.push({at:victim, support});
  }
  for (const c of captures) next[c.at] = '.';
  const king = next.indexOf('K');
  let result = null;
  if (corners.includes(king)) result = {winner:'D', reason:'escape', cells:line(from,to)};
  if (!result && side === 'A') {
    const guards = captureKing(next,king);
    if (guards.length) result = {winner:'A', reason:'king', cells:[king,...guards]};
    else {
      const wall = surround(next);
      if (wall.length) result = {winner:'A', reason:'ring', cells:wall};
    }
  }
  if (!result && !canMove(next,enemy)) result = {winner:side,reason:'immobile',cells:[]};
  return {board:next, side:enemy, from,to,captures,result};
}
export const positionKey = state => state.side + state.board.join('');
export function advance(history,from,to) {
  const last = history.at(-1);
  if (last.result) throw Error('棋局已结束');
  const next = move(last.board,last.side,from,to);
  next.ply = last.ply + 1;
  if (!next.result) {
    const key = positionKey(next);
    if (history.filter(h => positionKey(h) === key).length >= 2) {
      next.result = {winner:'=',reason:'repeat',cells:[]};
    }
  }
  return next;
}
export const puzzles = {
  opening: {
    name:'标准开局', side:'A', cue:'选中一枚黑子，沿直线移动，逐步封住四角。',
    board:layout('D11 E11 F11 G11 H11 F10 A8 K8 A7 K7 A6 B6 J6 K6 A5 K5 A4 K4 F2 D1 E1 F1 G1 H1',
      'F8 E7 F7 G7 D6 E6 G6 H6 E5 F5 G5 F4','F6')
  },
  escape:{
    name:'沿边入堡', side:'D', cue:'王已经到达北边线。哪一座角堡可以一手抵达？',
    board:layout('H11 B8 G8 F5 J4','D9 E7','D11')
  },
  ring:{
    name:'合上围城', side:'A', cue:'守军聚在王座附近。找出合围圈唯一的缺口。',
    board:layout('F10 E7 G7 D6 H6 E5 G5 F4 B8 J3','E6 G6','F6')
  },
  throne:{
    name:'王座之侧', side:'A', cue:'王与空王座相邻。攻方只需占据另外三面。',
    board:layout('E7 G7 B8 B4 K6','J7','F7')
  },
  edge:{
    name:'边线援军', side:'A', cue:'王身处西边，盘外不能夹吃。观察圈外守军是否还有合法步。',
    board:layout('A7 A5 D6 J8','J3','A6')
  },
  fork:{
    name:'一着双夹', side:'D', cue:'两枚攻子各有一侧靠近白子。让第三枚白子同时合上两个夹口。',
    board:layout('C6 D7 G4 H8 B10','B6 D8 D3','F6')
  }
};
export function initial(id) {
  const p = puzzles[id];
  if (!Object.hasOwn(puzzles,id)) throw Error('未知局面');
  return {board:p.board.slice(),side:p.side,ply:0,result:null,captures:[]};
}
export function agreement(last, mode) {
  if (mode !== 'duo' || last.result) throw Error('无效和局');
  return {board:last.board, side:last.side, ply:last.ply, event:'agreement',
    captures:[], result:{winner:'=',reason:'agreed',cells:[]}};
}
export function readGame(data) {
  if (!data || data.format !== 'corner-king/1' || !['duo','soloA','soloD'].includes(data.mode) ||
      !Object.hasOwn(puzzles,data.start) || !Array.isArray(data.moves) || data.moves.length > 4000) throw Error('棋谱格式或版本错误');
  const history = [initial(data.start)];
  for (const pair of data.moves) {
    if (!Array.isArray(pair) || pair.length !== 2) throw Error('棋谱步法错误');
    history.push(advance(history,index(pair[0]),index(pair[1])));
  }
  if (data.draw === true) history.push(agreement(history.at(-1),data.mode));
  return history;
}
