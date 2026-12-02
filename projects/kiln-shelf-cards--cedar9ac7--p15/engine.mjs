export const marks = ['Sun', 'Leaf', 'Wave', 'Seed'];
export const moves = ['turn', 'flip'];
export const cellName = (index, width = 3) => String.fromCharCode(65 + index % width) + (1 + Math.floor(index / width));

export function change(pose, action) {
  const angle = pose % 4, back = pose >= 4;
  if (action === 'turn') return (back ? 4 : 0) + (angle + 1) % 4;
  if (action === 'flip') return (back ? 0 : 4) + (4 - angle) % 4;
  throw new Error('Unknown move');
}
export function edges(front, pose) {
  const face = pose >= 4 ? [front[0],front[3],front[2],front[1]].map(v => (v + 2) % 4) : front;
  return [0,1,2,3].map(side => face[(side - pose % 4 + 4) % 4]);
}
const routes = Array.from({length:8}, (_, start) => {
  const table = Array(8).fill(null), queue = [start];
  table[start] = [];
  for (const at of queue) for (const op of moves) {
    const next = change(at, op);
    if (table[next] === null) {
      table[next] = [...table[at], op];
      queue.push(next);
    }
  }
  return table;
});
export function report(level, state) {
  const {n, tiles, rows, cols} = level;
  const visible = tiles.map((tile, i) => edges(tile, state[i]));
  const chains = [], seams = [];
  for (const axis of ['row','col']) for (let j=0; j<n; j++) {
    const indices = Array.from({length:n}, (_, k) => axis==='row' ? j*n+k : k*n+j);
    const target = axis==='row' ? rows[j] : cols[j], side = axis==='row' ? 1 : 2;
    const reading = indices.map(i => visible[i][side]);
    const breaks = [];
    for(let k=1;k<n;k++) if(reading[k-1]!==visible[indices[k]][(side+2)%4]) {
      breaks.push(k);
      seams.push({i:indices[k],axis});
    }
    const match = reading.every((v,k) => target[k]===null || v===target[k]);
    chains.push({axis, number:j, indices, reading, target, breaks, ok:match && !breaks.length});
  }
  return {visible,chains,seams,won:chains.every(c=>c.ok)};
}
// Enumerate all complete legal orientations. Check each already-placed neighbour exactly once.
export function goals(level) {
  const {n, tiles, rows, cols} = level, result=[], state=[], visible=[];
  function place(i) {
    if(i === tiles.length) { result.push([...state]); return; }
    const x=i%n, y=Math.floor(i/n);
    for(let p=0;p<8;p++) {
      const e=edges(tiles[i],p);
      if(rows[y][x]!==null && e[1]!==rows[y][x]) continue;
      if(cols[x][y]!==null && e[2]!==cols[x][y]) continue;
      if((x && visible[i-1][1]!==e[3]) || (y && visible[i-n][2]!==e[0])) continue;
      state[i]=p; visible[i]=e;
      place(i+1);
    }
  }
  place(0);
  return result;
}
export function solve(state, terminals) {
  let best=null;
  for(const goal of terminals) {
    const path=[];
    goal.forEach((p,i) => routes[state[i]][p].forEach(action => path.push({i,action})));
    if(!best || path.length<best.length) best=path;
  }
  return best;
}
function random(seed) {
  return () => {seed=(Math.imul(seed,1664525)+1013904223)>>>0; return seed >>> 30;};
}
export function makeLevel(n, seed, title, target, start, holes=[]) {
  const draw=random(seed), east=[], south=[], tiles=[];
  for(let i=0;i<n*n;i++) {
    const x=i%n,y=Math.floor(i/n);
    const visible=[y?south[i-n]:draw(), draw(), draw(), x?east[i-1]:draw()];
    east.push(visible[1]); south.push(visible[2]);
    const pose=target[i];
    const unturned=edges(visible, (4-pose%4)%4);
    tiles.push(pose>=4 ? edges(unturned,4) : unturned);
  }
  const rows=Array.from({length:n},(_,y)=>east.slice(y*n,y*n+n));
  const cols=Array.from({length:n},(_,x)=>south.filter((_,i)=>i%n===x));
  for (const [axis,line,k] of holes) (axis==='row'?rows:cols)[line][k]=null;
  return {n,seed,title,tiles,rows,cols,start};
}
export const levels = [
  makeLevel(3,122,'Ochre Garden',[0,6,0,2,0,4,1,4,2],[3,6,0,2,4,4,1,0,2]),
  makeLevel(3,283,'Reed Water',[6,2,1,0,3,4,2,5,1],[5,2,6,0,3,0,1,5,1]),
  makeLevel(3,804,'Seed Vessel',[0,2,4,7,1,6,3,5,0],[6,1,4,7,5,5,3,5,3],[['row',1,1],['col',2,0]]),
  makeLevel(3,4543,'Tidal Glaze',[7,1,3,0,4,0,2,4,6],[1,7,2,4,3,0,2,3,6],[['row',0,0],['col',1,2],['row',2,0]]),
  makeLevel(3,2345,'Night Orchard',[1,3,2,5,0,2,6,0,7],[0,7,1,4,4,1,6,4,2],[['row',0,2],['row',2,0],['col',0,1],['col',2,1]]),
  makeLevel(3,987,'Cinder Crown',[0,7,3,4,6,2,5,1,0],[6,1,1,3,2,6,7,0,4],[['row',0,1],['row',1,0],['row',2,2],['col',0,0],['col',1,1],['col',2,2]])
];
export function stars(count,par) { return count<=par?3:count<=par+3?2:1; }
