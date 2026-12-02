// Independent reverse whole-board BFS. It never uses the production goal enumerator to identify a winning state.
import assert from 'node:assert/strict';
import {makeLevel, report, solve, goals, levels} from '../engine.mjs';
function unpack(code) {return [0,1,2,3].map(i=> (code >> (3*i)) & 7);}
function independentGoal(l, state) {
  const n=l.n;
  const grid=state.map((p,i)=>{
    let e=[...l.tiles[i]];
    if(p>=4) {e=[e[0],e[3],e[2],e[1]].map(z=>(z+2)%4);}
    for(let k=0;k<p%4;k++) e.unshift(e.pop());
    return e;
  });
  return grid.every(([north,east,south,west],i)=>{
    const y=Math.floor(i/n),x=i%n;
    return (!y || north===grid[i-n][2]) && (!x || west===grid[i-1][1]) &&
      (l.rows[y][x]===null || l.rows[y][x]===east) && (l.cols[x][y]===null || l.cols[x][y]===south);
  });
}
let boards=0, states=0, nonunique=0;
for(let seed=1;seed<=16;seed++) {
  const l=makeLevel(2,seed,'spike',[0,5,2,7],[6,2,5,3],[['row',0,0],['col',1,0]]);
  const ends=goals(l), dist=new Int16Array(4096).fill(-1), queue=[];
  for(let code=0;code<4096;code++) if(independentGoal(l,unpack(code))) {dist[code]=0;queue.push(code);}
  assert.equal(queue.length,ends.length); if(queue.length>1) nonunique++;
  for(const at of queue) {
    for(let i=0;i<4;i++) {
      const p=(at>>(3*i))&7;
      for(const rev of [(p&4)+(p+3)%4,(4-(p%4))%4+(p<4?4:0)]) {
        const next=at^((rev^p)<<(3*i));
        if(dist[next]<0){dist[next]=dist[at]+1;queue.push(next);}
      }
    }
  }
  for(let code=0;code<4096;code++) assert.equal(solve(unpack(code),ends).length,dist[code]);
  boards++;states+=4096;
}
console.log(JSON.stringify({boards,states,nonunique,allDistancesAgree:true,levels:levels.map(l=>({title:l.title,goals:goals(l).length,par:solve(l.start,goals(l)).length,startChains:report(l,l.start).chains.filter(c=>c.ok).length}))},null,2));
