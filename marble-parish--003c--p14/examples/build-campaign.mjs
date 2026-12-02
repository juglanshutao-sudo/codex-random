// Recreate the five engraved starting positions by walking backwards from the marked hole.
import {pathToFileURL} from 'node:url';
import {parseBoard,count,legal,solve} from '../engine.mjs';
export const designs = [
 ['The Gatehouse', '#...#/...../..*../...../#...#',6,3],
 ['Orchard Steps', '###.. /##... /#.... /..... /..*##'.replaceAll(' ',''),8,19],
 ['Bell Tower', '##.##/#...#/#.*.#/#...#/...../##.##',10,47],
 ['Cloister Court', '#*..#/...../..#../...../#...#',12,71],
 ['The High Altar', '##.##/#...#/...../..*../#...#/#...#',14,83]
];
export function build([name,shape,depth,seed]) {
  const b=parseBoard(shape.replace('*','@').replaceAll('/','\n'));
  let rng=seed;
  function rand() {rng=(Math.imul(rng,1664525)+1013904223)>>>0;return rng/2**32;}
  for(let trial=0; trial<20000;trial++) {
    let s=1<<b.target;
    for(let step=0; step<depth;step++) {
      const options=b.moves.filter(m=>(s&m.flip)===(1<<m.to));
      if (!options.length) break;
      s ^= options[Math.floor(rand()*options.length)].flip;
    }
    if (count(s)!==depth+1 || (s & (1<<b.target))) continue;
    const options=b.moves.filter(m=>legal(s,m));
    // Each puzzle has an actual fork. At least one initial legal move loses.
    if (options.length<2 || options.every(m=>solve(b,s^m.flip,b.target).status!=='unreachable')) continue;
    const rows=b.rows.map(r=>[...r]);
    b.holes.forEach(({x,y},i)=>{rows[y][x]=i===b.target?'*':(s&(1<<i))?'o':'.';});
    return {name,diagram:rows.map(r=>r.join('')).join('\n')};
  }
  throw Error('Could not build '+name);
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(JSON.stringify(designs.map(build),null,2));
}
