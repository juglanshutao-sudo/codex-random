export const SIZE = 5;
export const CARGO = ['Glacier', 'Brine', 'Rose'];
export const BUYERS = ['Northlight Hotel', 'Sound Fisheries', 'Rosebank Café'];
export const FORMAT = 'icehouse-draft/1';
export const DEFAULT_SEED = 'NORTH-17';

function generator(seed) {
  let h = 2166136261;
  for (const char of seed) h = Math.imul(h ^ char.charCodeAt(0), 16777619);
  return () => {
    h = (h + 0x6D2B79F5) | 0;
    let t = Math.imul(h ^ (h >>> 15), h | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(arr, rand) {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}
export function create(seed = DEFAULT_SEED) {
  if (typeof seed !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9 _-]{0,31}$/.test(seed)) {
    throw Error('Use 1–32 letters, digits, spaces, underscores or hyphens. Start with a letter or digit.');
  }
  const rand = generator(seed);
  const types = shuffle(Array.from({length:25}, (_,i) => i % 3), rand);
  const values = shuffle(Array.from({length:25}, (_,i) => [2,3,3,4,2][i%5]), rand);
  const orders = shuffle([0,1,2], rand);
  return {seed, board:types.map((type,i) => ({type, value:values[i]})),
    players:orders.slice(0,2).map(order=>({order, stock:[0,0,0], base:0, ships:0})), turn:0, log:[]};
}
export const coordinate = i => 'ABCDE'[i%SIZE] + (Math.floor(i/SIZE)+1);
export const score = p => p.base + p.ships * 6;
export const recipe = order => [order,order,(order+1)%3];
export function neighbors(i) {
  const near = [];
  if (i >= SIZE) near.push(i-SIZE);
  if (i < SIZE*(SIZE-1)) near.push(i+SIZE);
  if (i%SIZE > 0) near.push(i-1);
  if (i%SIZE < SIZE-1) near.push(i+1);
  return near;
}
export function pairs(board) {
  const out = [];
  board.forEach((cell,i) => {
    if (!cell) return;
    for (const j of neighbors(i)) if (j > i && board[j]) out.push([i,j]);
  });
  return out;
}
export function preview(state, pair) {
  if (!Array.isArray(pair) || pair.length !== 2 || !pair.every(i => Number.isInteger(i) && i>=0 && i<25 && state.board[i]) || !neighbors(pair[0]).includes(pair[1])) throw Error('Choose two ice blocks that share an edge.');
  const warmed = [...new Set(pair.flatMap(neighbors))].filter(i=>!pair.includes(i) && state.board[i]);
  const p = state.players[state.turn];
  const stock = [...p.stock];
  const base = pair.reduce((sum,i)=>{const b = state.board[i]; stock[b.type]++; return sum+b.value;},0);
  let ships = 0;
  while (stock[p.order]>=2 && stock[(p.order+1)%3]>=1) {
    stock[p.order]-=2; stock[(p.order+1)%3]--; ships++;
  }
  return {warmed, melted:warmed.filter(i=>state.board[i].value===1), base, ships, stock};
}
export function step(state, pair) {
  const {warmed,melted,base,ships,stock} = preview(state,pair);
  const board = [...state.board];
  for (const i of pair) board[i] = null;
  for (const i of warmed) board[i] = board[i].value===1 ? null : {...board[i],value:board[i].value-1};
  const players = [...state.players];
  const p = players[state.turn];
  players[state.turn] = {...p, stock, base:p.base+base, ships:p.ships+ships};
  const move = {actor:state.turn,pair:[...pair],base,ships,warmed,melted};
  return {...state,board,players,turn:1-state.turn,log:[...state.log,move]};
}
function rating(state, pair) {
  const p = state.players[state.turn];
  const {base,ships,stock} = preview(state,pair);
  const progress = s => Math.min(2,s[p.order]) + Math.min(1,s[(p.order+1)%3]);
  return base + ships*6 + 1.25*(progress(stock)-progress(p.stock)+ships*3);
}
export function rival(state) {
  let best = null, high = -Infinity;
  for (const pair of pairs(state.board)) {
    const next = step(state,pair);
    const replies = pairs(next.board);
    const threat = replies.reduce((max,p)=>Math.max(max,rating(next,p)),0);
    const r = rating(state,pair)-0.52*threat;
    if (r > high) { high = r; best = pair; }
  }
  return best;
}
export function round(state, pair) {
  if (state.turn!==0) throw Error('The rival has the next pick.');
  const next = step(state,pair);
  const answer = rival(next);
  return answer ? step(next,answer) : next;
}
export function record(state) {
  return {format:FORMAT, seed:state.seed,picks:state.log.filter(m=>!m.actor).map(m=>m.pair)};
}
export function restore(data) {
  if (!data || data.format!==FORMAT || !Array.isArray(data.picks) || data.picks.length>7) throw Error('This is not an Icehouse Draft v1 match.');
  return data.picks.reduce(round,create(data.seed ?? ''));
}
