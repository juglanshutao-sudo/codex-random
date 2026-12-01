import test from 'node:test';
import assert from 'node:assert/strict';
import { boardAt, neighbors, winningPath, play, newGame, chooseTurn, decode } from './model.mjs';

test('a diagonal axial neighbor never wraps a row', () => {
  assert.deepEqual(neighbors(2, 3).sort(), [1, 4, 5]);
  assert.equal(neighbors(4, 3).length, 6);
});

test('a connected row with an unsupported plate cannot win', () => {
  const board = Array(9).fill(null);
  for (const i of [0, 1, 2]) board[i] = {side: 0, material: 'plate'};
  assert.deepEqual(winningPath(board, 3, 0), []);
  board[4] = {side: 0, material: 'anchor'};
  assert.deepEqual(winningPath(board, 3, 0), []);
  board[0].material = 'anchor';
  assert.deepEqual(winningPath(board, 3, 0), [0, 1, 2]);
  board[4].side = 1;
  assert.deepEqual(winningPath(board, 3, 0), []);
});

test('turns are atomic, replayable, and reject invalid records', () => {
  const g = newGame(5);
  assert.throws(() => play(g, [1,1]), /distinct/);
  const next = play(g,[1,14]);
  assert.equal(boardAt(g)[14], null);
  assert.deepEqual(boardAt(next).filter(Boolean), [
    {side:0,material:'plate'}, {side:0,material:'anchor'}
  ]);
  assert.deepEqual(decode(JSON.stringify(next)), next);
  assert.throws(() => decode(JSON.stringify({...next, turns:[[1,14],[14,0]]})), /occupied/);
});

test('search takes an immediate winning turn and games terminate', () => {
  let game = newGame(5);
  for (const pair of [[0,1],[20,21],[2,3],[22,23]]) game = play(game,pair);
  const choice = chooseTurn(game);
  assert.ok(choice.includes(4));
  assert.equal(play(game,choice).outcome.winner,0);
  game = newGame(5);
  while (!game.outcome) game = play(game, chooseTurn(game));
  assert.ok(game.turns.length <= 13);
  assert.throws(() => play(game,[0,1]), /finished/);
});

test('invalid replay size cannot silently initialize a new match', () => {
  assert.throws(() => decode('{"version":1,"turns":[]}'), /size/);
});

test('search avoids a one-turn defeat when a defense is available', () => {
  const game = [[14,12],[23,5],[3,13]].reduce(play,newGame(5));
  assert.equal(play(play(game,[0,10]),[11,15]).outcome.winner,0);
  const defense = play(game,chooseTurn(game));
  if (defense.outcome) return;
  const free = boardAt(defense).flatMap((piece,i) => piece===null ? [i] : []);
  for (const plate of free) {
    for (const anchor of free) {
      if (plate!==anchor) assert.notEqual(play(defense,[plate,anchor]).outcome?.winner,0);
    }
  }
});
