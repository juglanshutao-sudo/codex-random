import {apply, moves, other, solve} from './engine.mjs';

export function mainLine(board, side, memo) {
  const line = [];
  while (true) {
    const move = solve(board, side, memo).move;
    if (!move) return line;
    line.push(move);
    board = apply(board, move);
    side = other(side);
  }
}

export function alternatives(board, side, memo) {
  return moves(board, side).map(move => {
    const child = solve(apply(board, move), other(side), memo);
    return {move, win: !child.win, plies: child.distance + 1};
  });
}

export function certificate(board, side) {
  const memo = new Map(), root = solve(board, side, memo), nodes = {};
  // A win needs one winning witness. A loss must cover every legal reply.
  function prove(position, color) {
    const key = color + position;
    if (nodes[key]) return;
    const result = memo.get(key);
    const choices = result.win ? [result.move] : moves(position, color);
    nodes[key] = {win: result.win, choices};
    for (const move of choices) prove(apply(position, move), other(color));
  }
  prove(board, side);
  return {board, side, win: root.win, plies: root.distance,
    line: mainLine(board, side, memo), alternatives: alternatives(board, side, memo), nodes, examined: memo.size};
}

export function branchCertificate(id, prefix, board, side, move) {
  const continuation = certificate(apply(board, move), other(side));
  return {format:'chamber-arrows/branch-proof/1', id, prefix, board, side, move,
    win:!continuation.win, plies:continuation.plies+1, continuation};
}
