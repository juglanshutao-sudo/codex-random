export const START = 'bbb...rrr';
export const HUMAN = 'r', BOT = 'b';
export const other = side => side === HUMAN ? BOT : HUMAN;
export const coord = pos => 'ABC'[pos % 3] + (3 - Math.floor(pos / 3));
export const notation = move => coord(move[0]) + '→' + coord(move[1]);
export const mirrorPos = p => Math.floor(p / 3) * 3 + 2 - p % 3;
export const mirror = board => Array.from(board, (_, i) => board[mirrorPos(i)]).join('');
export const mirrorMove = move => move.map(mirrorPos);
export function apply(board, [from, to]) {
  const cells = [...board];
  cells[to] = cells[from];
  cells[from] = '.';
  return cells.join('');
}
function boardResult(board) {
  if (board.slice(0,3).includes(HUMAN)) return {winner:HUMAN, reason:'突破底线'};
  if (board.slice(6).includes(BOT)) return {winner:BOT, reason:'突破底线'};
  if (!board.includes(HUMAN)) return {winner:BOT, reason:'吃光对手'};
  if (!board.includes(BOT)) return {winner:HUMAN, reason:'吃光对手'};
  return null;
}
export function moves(board, side) {
  if (boardResult(board)) return [];
  const result = [];
  const step = side === HUMAN ? -3 : 3;
  for (let from = 0; from < 9; from++) {
    if (board[from] !== side) continue;
    for (const offset of [-1,0,1]) {
      const to = from + step + offset, col = from % 3 + offset;
      if (col >= 0 && col < 3 && board[to] === (offset ? other(side) : '.')) result.push([from, to]);
    }
  }
  return result;
}
export function ending(board, side) {
  return boardResult(board) || (moves(board, side).length ? null : {winner:other(side),reason:'对手无路可走'});
}
const cache = new Map();
export function oracle(board, side) {
  const key = side + board;
  if (!cache.has(key)) {
    const end = ending(board,side);
    const options = moves(board,side).map(move => {
      const child = oracle(apply(board,move), other(side));
      return {move, win:!child.win, plies:child.plies + 1};
    });
    const win = end ? end.winner === side : options.some(o => o.win);
    const distances = options.filter(o => o.win === win).map(o => o.plies);
    const plies = end ? 0 : (win ? Math.min(...distances) : Math.max(...distances));
    cache.set(key,{win,plies,options});
  }
  return cache.get(key);
}
export function boxFor(board) {
  const reflected = mirror(board);
  return reflected < board ? {key:reflected, flipped:true} : {key:board,flipped:false};
}
const seen = new Set(), keys = new Set();
function visit(board, side) {
  if (seen.has(side + board)) return;
  seen.add(side + board);
  const choices = moves(board,side);
  if (side === BOT && choices.length) keys.add(boxFor(board).key);
  for (const move of choices) visit(apply(board,move),other(side));
}
visit(START,HUMAN);
export const boxes = [...keys].sort();
export const boxID = board => String(boxes.indexOf(boxFor(board).key) + 1).padStart(2,'0');
export function beads(board, memory) {
  const {key,flipped} = boxFor(board);
  return moves(key,BOT).map((canonical,i) => ({
    move:flipped ? mirrorMove(canonical) : canonical,
    token:canonical.join(''), number:i+1,
    present:!(memory[key] || []).includes(canonical.join(''))
  }));
}
// Exactly one draw per machine turn. Every unsigned 32-bit seed is valid.
export function draw(board, memory, rng) {
  const remaining = beads(board,memory).filter(b=>b.present);
  if (!remaining.length) return null;
  const nextRng = (Math.imul(rng,1664525) + 1013904223) >>> 0;
  const chosen = remaining[Math.floor(nextRng / 4294967296 * remaining.length)];
  return {move:chosen.move,token:chosen.token,key:boxFor(board).key,nextRng};
}
export function newGame(seed) {
  return {seed,rng:seed,board:START,side:HUMAN,log:[],result:null,penalty:null};
}
function doMove(game, move, decision = null) {
  const before = game.board, side = game.side;
  game.log.push({before,side,move,decision});
  game.board = apply(before,move);
  game.side = other(side);
  game.result = ending(game.board,game.side);
}
export function advance(game, memory, move) {
  if (game.result || game.side !== HUMAN || !moves(game.board,HUMAN).some(m=>m.join() === move.join())) throw new Error('非法走法');
  doMove(game,move);
  if (!game.result) {
    const snapshot = beads(game.board,memory);
    const choice = draw(game.board,memory,game.rng);
    if (choice) {
      game.rng = choice.nextRng;
      doMove(game,choice.move,{key:choice.key,token:choice.token,beads:snapshot});
    } else {
      game.result = {winner:HUMAN,reason:'棋盒已空，学徒认输'};
      game.emptyBox = game.board;
    }
  }
  if (game.result?.winner === HUMAN) {
    const last = game.log.findLast(m=>m.side === BOT);
    if (last) {
      const {key,token} = last.decision;
      memory[key] = [...(memory[key] || []),token];
      game.penalty = {key,token,board:last.before,move:last.move,ply:game.log.indexOf(last)+1};
    }
  }
  return game;
}
export function frame(game, ply) {
  if (!ply) return START;
  const entry=game.log[ply-1];
  return apply(entry.before, entry.move);
}
