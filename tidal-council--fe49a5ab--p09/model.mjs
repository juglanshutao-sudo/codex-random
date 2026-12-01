export const WATCHES = 8;
export const GATES = ['Drain', 'Balance', 'Retain'];
export const TIDES = ['Ebb', 'Slack', 'Flood'];
export const HABITATS = [
  { name: 'Mudflat', flock: 'Sandpipers' },
  { name: 'Reed edge', flock: 'Stilts' },
  { name: 'Open pool', flock: 'Teal' },
];
const CAPACITY = [[12,4,2], [10,8,3], [7,10,5], [4,8,9], [2,4,12]];
export const sum = values => values.reduce((a,b) => a+b, 0);
export function season(seed) {
  if (!Number.isInteger(seed) || seed < 0 || seed > 999999) throw Error('Seed must be 0–999999');
  let state = seed + 0x9e3779b9;
  const roll = n => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return Math.floor(state / 4294967296 * n);
  };
  return Array.from({length: WATCHES}, () => {
    const tide = roll(3);
    const focus = roll(3);
    const arrivals = HABITATS.map((_,i) => (i === focus ? 8 : 3) + roll(i === focus ? 5 : 4));
    return {tide, arrivals};
  });
}
export function begin(seed) {
  season(seed);
  return {seed, gate:1, crew:4, log:[]};
}
export function preview(game, gate) {
  if (!Number.isInteger(gate) || gate < 0 || gate > 2 || game.log.length >= WATCHES) return null;
  const cost = Math.abs(game.gate - gate);
  if (cost > game.crew) return null;
  const {tide, arrivals} = season(game.seed)[game.log.length];
  const capacities = CAPACITY[tide + gate].slice();
  const sheltered = arrivals.map((a,i) => Math.min(a, capacities[i]));
  return {gate, tide, cost, arrivals, capacities, sheltered};
}
export function commit(game, gate) {
  const row = preview(game, gate);
  if (!row) throw Error('Unavailable gate or finished season');
  return {...game, gate, crew:game.crew-row.cost, log:[...game.log,row]};
}
export function restore(data) {
  if (data?.version !== 1 || !Array.isArray(data.choices) || data.choices.length > WATCHES) throw Error('Invalid save');
  return data.choices.reduce(commit, begin(data.seed));
}
export function encode(game) {
  return {version:1, seed:game.seed, choices:game.log.map(row=>row.gate)};
}
export function tally(game) {
  return game.log.reduce((v,row)=>({saved:v.saved+sum(row.sheltered),total:v.total+sum(row.arrivals)}),{saved:0,total:0});
}
