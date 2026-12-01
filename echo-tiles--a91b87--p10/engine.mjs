// Floor, wall and exit geometry is public. The launch tile is hidden.
export const DIRECTIONS = ['N', 'E', 'S', 'W'];
const DELTAS = [[0,-1],[1,0],[0,1],[-1,0]];

function chart(title, subtitle, rows, energy, pulses, launches) {
  const cols = rows[0].length;
  if (rows.some(row => row.length !== cols)) throw Error('Ragged chart');
  const cells = rows.join('');
  const startIds = launches.map(([x,y]) => y*cols+x);
  if (startIds.some(id => cells[id] !== '.')) throw Error('Invalid launch');
  return {title, subtitle, rows, cols, cells, exit: cells.indexOf('X'), energy, pulses, launches:startIds};
}

export const CHARTS = [
  chart('The cistern', 'Intake chamber', [
    '###########',
    '#....#....#',
    '#.##.#.##.#',
    '#....#....#',
    '###.....#.#',
    '#...#.###.#',
    '#.#......X#',
    '###########',
  ], 17, 3, [[1,1],[6,1],[1,3],[6,3],[3,5],[3,6]]),
  chart('Switchback', 'Transfer gallery', [
    '#############',
    '#.....#.....#',
    '#.###.#.###.#',
    '#.#.........#',
    '#.#.###.###.#',
    '#.....#...#.#',
    '#####.###.#.#',
    '#....X......#',
    '#############',
  ], 21, 3, [[1,1],[7,1],[5,1],[11,1],[1,4],[11,4],[3,3],[9,5]]),
  chart('Twin vaults', 'Lower reservoir', [
    '###############',
    '#.....#.#.....#',
    '#.###.#.#.###.#',
    '#...#.....#...#',
    '###.#.###.#.###',
    '#...#..X..#...#',
    '#.###.###.###.#',
    '#.............#',
    '###############',
  ], 23, 2, [[1,1],[9,1],[5,1],[13,1],[1,3],[11,3],[3,5],[13,5],[1,7],[13,7]]),
];

export function step(chart, id, dir) {
  const [dx,dy] = DELTAS[DIRECTIONS.indexOf(dir)];
  const x = id % chart.cols + dx, y = Math.floor(id/chart.cols)+dy;
  if (x < 0 || x >= chart.cols || y < 0 || y >= chart.rows.length || chart.rows[y][x]==='#') return id;
  return y*chart.cols+x;
}
export function echo(chart, id) {
  return DIRECTIONS.map(dir => {
    let distance = 0, tile = id;
    while (step(chart,tile,dir) !== tile) { tile = step(chart,tile,dir); distance++; }
    return distance;
  });
}
export function start(chart, launch) {
  if (!chart.launches.includes(launch)) throw Error('Unknown launch');
  return {pos:launch, candidates:[...chart.launches], energy:chart.energy, pulses:chart.pulses,
    status:'active', log:[], reading:null};
}
export function act(chart, old, action) {
  if (old.status !== 'active' || ![...DIRECTIONS,'pulse'].includes(action) ||
      (action==='pulse' && old.pulses===0)) return old;
  const s={...old, energy:old.energy-1, log:[...old.log]};
  let detail;
  if (action==='pulse') {
    s.pulses--;
    s.reading={at:s.log.length+1, distances:echo(chart,s.pos)};
    s.candidates=s.candidates.filter(id=>echo(chart,id).join()===s.reading.distances.join());
    detail=s.reading.distances.join(' / ');
  } else {
    const next=step(chart,s.pos,action);
    const blocked=next===s.pos;
    const escaped=next===chart.exit;
    const possible=[];
    for (const id of s.candidates) {
      const shifted=step(chart,id,action);
      if ((shifted===id)===blocked && (shifted===chart.exit)===escaped) possible.push(shifted);
    }
    s.pos=next;
    s.candidates=[...new Set(possible)];
    detail=escaped?'Exit reached':blocked?'Wall contact':'Clear passage';
  }
  s.status=s.pos===chart.exit?'won':s.energy===0?'lost':'active';
  s.log.push({action,detail,count:s.candidates.length});
  return s;
}
export function coord(chart,id) {
  return String.fromCharCode(65+id%chart.cols)+(1+Math.floor(id/chart.cols));
}
