'use strict';
const MOVE_LIMIT = 10000;
const DIRECTIONS = Object.freeze({U:[0,-1], R:[1,0], D:[0,1], L:[-1,0]});

function parse(name, budget, rows) {
  const width = rows[0].length;
  const height = rows.length;
  if (rows.some(row => row.length !== width)) throw Error('Board must be rectangular.');
  const walls = new Set();
  const goals = new Set();
  const crates = [];
  let anchor;
  for (const [i, c] of [...rows.join('')].entries()) {
    if (c === '#') walls.add(i);
    if (c === 'T') goals.add(i);
    if (c === 'B') crates.push(i);
    if (c === 'O') anchor = i;
  }
  if (anchor === undefined || goals.size !== crates.length || !crates.length) throw Error('Invalid board.');
  return {name, budget, width, height, walls, goals, crates, anchor};
}

function initial(stage) {
  return {player:stage.anchor, crates:stage.crates, rope:[stage.anchor], won:false};
}

function neighbor(stage, i, dx, dy) {
  const x = i % stage.width + dx, y = Math.floor(i / stage.width) + dy;
  if (x < 0 || x >= stage.width || y < 0 || y >= stage.height) return -1;
  const n = y * stage.width + x;
  return stage.walls.has(n) ? -1 : n;
}

function reel(stage, previous, next) {
  const rope = [...previous, next];
  while (rope.length > 2) {
    const end = rope.length - 1;
    if (rope[end-2] === next) {
      rope.splice(end-1);
      break;
    }
    if (end < 3) break;
    const [a,b,c] = rope.slice(end-3,end);
    const distance = (i,j) => Math.abs(i%stage.width-j%stage.width)+Math.abs(Math.floor(i/stage.width)-Math.floor(j/stage.width));
    if (distance(a,next) !== 1 || distance(a,c) !== 2 || distance(b,next) !== 2) break;
    // A square turn contracts only if its two diagonals have the same midpoint.
    const [ax,ay] = [a%stage.width,Math.floor(a/stage.width)];
    const [bx,by] = [b%stage.width,Math.floor(b/stage.width)];
    const [cx,cy] = [c%stage.width,Math.floor(c/stage.width)];
    const [nx,ny] = [next%stage.width,Math.floor(next/stage.width)];
    if (ax+cx !== bx+nx || ay+cy !== by+ny) break;
    rope.splice(end-2,2);
  }
  return rope;
}

function advance(stage, state, move) {
  const delta = DIRECTIONS[move];
  if (!delta || state.won) return {state, reason:'closed'};
  const player = neighbor(stage,state.player,...delta);
  if (player < 0) return {state, reason:'wall'};
  let crates = state.crates;
  if (crates.includes(player)) {
    const beyond = neighbor(stage,player,...delta);
    if (beyond < 0 || crates.includes(beyond)) return {state, reason:'crate'};
    crates = crates.map(i => i === player ? beyond : i).sort((a,b)=>a-b);
  }
  const rope = reel(stage,state.rope,player);
  if (rope.length - 1 > stage.budget) return {state, reason:'tether'};
  return {state:{player, crates, rope, won:crates.every(i=>stage.goals.has(i))}, reason:null};
}

function trace(stage, moves) {
  if (typeof moves !== 'string' || !/^[URDL]*$/.test(moves)) throw Error('Invalid replay direction.');
  if (moves.length > MOVE_LIMIT) throw Error('Replay can contain at most 10,000 moves.');
  let state = initial(stage);
  const states = [state];
  for (const [i, move] of [...moves].entries()) {
    const result = advance(stage,state,move);
    if (result.reason) throw Error('Move '+(i+1)+': '+result.reason);
    state = result.state;
    states.push(state);
  }
  return states;
}

function replay(stage, moves) {
  return trace(stage, moves).at(-1);
}

function solve(stage, start = initial(stage), limit = 250000) {
  if (start.rope.length - 1 > stage.budget) return null;
  const queue = [[start,'']];
  const seen = new Set();
  for (let head=0; head<queue.length; head++) {
    const [state,moves] = queue[head];
    if (state.won) return moves;
    const key = state.crates.join(',')+';'+state.rope.join(',');
    if (seen.has(key)) continue;
    if (seen.size === limit) throw Error('Search budget exhausted.');
    seen.add(key);
    for (const move of Object.keys(DIRECTIONS)) {
      const result = advance(stage,state,move);
      if (!result.reason) queue.push([result.state,moves+move]);
    }
  }
  return null;
}

const scenarios = [
  parse('Entry Shed', 1, ['#######','#OBT..#','#.....#','#######']),
  parse('Turning Bay', 4, ['#######','#O....#','#..B.T#','#.....#','#######']),
  parse('Pillar Ring', 6, ['#######','#O....#','#.#B.T#','#.....#','#.....#','#######']),
  parse('Double Intake', 6, ['########','#O.....#','#.B..T.#','#.#....#','#..B.T.#','#......#','########']),
  parse('Return Freight', 8, ['#########','#O......#','#.#B.T..#','#.......#','#.##B.T.#','#.......#','#########']),
];
const roomCodes = ['entry-shed', 'turning-bay', 'pillar-ring', 'double-intake', 'return-freight'];

function decodeReplay(input, selected) {
  const candidate = input.trim();
  if (!candidate.includes(':')) return {index:selected, moves:candidate.toUpperCase()};
  const match = /^TD1:([a-z-]+):([URDL]*)$/i.exec(candidate);
  if (!match) throw Error('Invalid Tether Depot replay code.');
  const index = roomCodes.indexOf(match[1].toLowerCase());
  if (index < 0) throw Error('Unknown loading bay in replay code.');
  return {index, moves:match[2].toUpperCase()};
}

function encodeReplay(index, moves) {
  return 'TD1:'+roomCodes[index]+':'+moves;
}

const Tether = {parse, initial, advance, trace, replay, solve, scenarios, MOVE_LIMIT, decodeReplay, encodeReplay};
if (typeof module !== 'undefined') module.exports = Tether;
