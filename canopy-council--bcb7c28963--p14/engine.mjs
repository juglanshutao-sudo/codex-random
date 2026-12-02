export const SIZE = 5;
export const SEASONS = 6;
export const NAMES = ['青杉', '赤枫'];
export const AGES = ['新苗', '幼树', '成冠', '老冠'];
export const ACTIONS = {sow:'播种', tend:'抚育', thin:'疏伐', rest:'休整'};
export const coord = i => 'ABCDE'[i % SIZE] + (1 + Math.floor(i / SIZE));
const nursery = [10, 14];
const indices = Array.from({length:25}, (_,i) => i);
export const distance = (a,b) => Math.abs(a%5 - b%5) + Math.abs(Math.floor(a/5) - Math.floor(b/5));
const neighbors = indices.map(i => indices.filter(j => distance(i,j) === 1));
const dispersal = indices.map(i => indices.filter(j => distance(i,j) > 0 && distance(i,j) <= 2));

export function shade(board, i) {
  return neighbors[i].filter(j => board[j] && board[j].age >= 2).length;
}
function mark(seeds, player, cells) {
  for (const i of cells) seeds[i] |= 1 << player;
}
export function initial() {
  const board = Array(25).fill(null);
  board[11] = {player:0, age:2};
  board[13] = {player:1, age:2};
  board[1] = {player:0, age:1};
  board[23] = {player:1, age:1};
  const seeds = Array(25).fill(0);
  mark(seeds, 0, [...dispersal[11], nursery[0]]);
  mark(seeds, 1, [...dispersal[13], nursery[1]]);
  return {board, seeds, scores:[0,0], season:1, ply:0, finished:false, lastSeason:null};
}
export const turn = s => (s.season - 1 + s.ply) % 2;

export function available(s, i) {
  if (s.finished || !Number.isInteger(i) || i < 0 || i >= 25) return [];
  const t = s.board[i], player = turn(s);
  const light = shade(s.board,i) < 2;
  if (!t) return light && (s.seeds[i] & (1 << player)) ? ['sow'] : [];
  if (t.player !== player) return [];
  const moves = ['thin'];
  if (t.age < 2 && light) moves.unshift('tend');
  return moves;
}
export function moves(s) {
  if (s.finished) return [];
  return [...indices.flatMap(i => available(s,i).map(type => ({type,i}))), {type:'rest'}];
}

// Each crown reads the same pre-transition board, even when an earlier tree falls.
export function settle(s) {
  const seeds = Array(25).fill(0);
  const gain = [0,0], drops = [0,0];
  const changes = [];
  const board = s.board.map((t,i) => {
    if (!t) return null;
    const shadows = shade(s.board,i);
    const fruit = t.age >= 2 ? Math.max(0, 2 - shadows) : 0;
    if (fruit) {
      gain[t.player] += fruit;
      drops[t.player]++;
      mark(seeds,t.player,dispersal[i]);
    }
    let age = t.age;
    if (age >= 2 || shadows < 2) age++;
    const next = age > 3 ? null : {player:t.player,age};
    changes.push({i,player:t.player,age:t.age,nextAge:next?.age ?? null,shadows,fruit});
    return next;
  });
  nursery.forEach((i,p) => mark(seeds,p,[i]));
  return {...s, board, seeds, scores:s.scores.map((v,p) => v+gain[p]),
    lastSeason:{season:s.season,gain,drops,changes}};
}

export function step(s, move) {
  if (!move || typeof move !== 'object' || s.finished) throw Error('棋谱在有效对局以外含有行动。');
  const {type,i} = move;
  if (type === 'rest') {
    if (Object.hasOwn(move,'i')) throw Error('休整不应指定林格。');
  } else if (!available(s,i).includes(type)) throw Error('棋谱包含非法行动。');
  const board = s.board.slice();
  switch(type) {
    case 'sow': board[i] = {player:turn(s),age:0}; break;
    case 'tend': board[i] = {...board[i],age:board[i].age+1}; break;
    case 'thin': board[i] = null; break;
    case 'rest': break;
  }
  const after = {...s,board,ply:s.ply+1};
  if (after.ply < 4) return after;
  const closed = settle(after);
  return {...closed, season: Math.min(SEASONS,s.season+1), ply:0, finished:s.season===SEASONS};
}
export function readRecord(record) {
  if (!record || record.game !== 'canopy-council' || record.version !== 1 ||
      !Array.isArray(record.moves) || record.moves.length > 24 || !['duo','solo'].includes(record.mode))
    throw Error('需要版本 1 的林冠议会 JSON 棋谱，最多 24 手。');
  const states = [initial()], canonical = [];
  for (const move of record.moves) {
    const next = step(states.at(-1),move);
    canonical.push(move.type === 'rest' ? {type:'rest'} : {type:move.type,i:move.i});
    states.push(next);
  }
  return {record:{game:'canopy-council',version:1,mode:record.mode,moves:canonical},states};
}
export const outcome = s => s.scores[0] === s.scores[1] ? '双方平局' : NAMES[s.scores[0]>s.scores[1]?0:1]+'获胜';
