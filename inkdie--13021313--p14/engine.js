/* Physical face IDs stay with the wood block. Orientation lists the face at
   top, bottom, north, south, east and west, respectively. */
'use strict';
const Ink = (() => {
  const initialPose = [1, 6, 2, 5, 3, 4];
  const turns = {N:[3,2,0,1,4,5], S:[2,3,1,0,4,5], E:[5,4,2,3,0,1], W:[4,5,2,3,1,0]};
  const delta = {N:[0,-1], S:[0,1], E:[1,0], W:[-1,0]};
  const colors = {r:'Vermilion', b:'Cobalt', y:'Ochre'};
  function rotate(pose, d) { return turns[d].map(i => pose[i]); }
  function initial(level) { return {x:level.start[0], y:level.start[1], pose:initialPose.slice(), ink:'......', printed:0}; }
  function step(level, state, d) {
    if (!Object.hasOwn(delta,d)) return null;
    const [dx,dy] = delta[d], x=state.x+dx, y=state.y+dy;
    const cell=level.map[y]?.[x];
    if (!cell || cell==='#') return null;
    const pose=rotate(state.pose,d), face=pose[1], goal=level.goals[state.printed];
    let ink=state.ink, printed=state.printed;
    if (Object.hasOwn(colors,cell)) ink=ink.slice(0,face-1)+cell+ink.slice(face);
    if (goal && x===goal.x && y===goal.y && face===goal.face && ink[face-1]===goal.color) printed++;
    return {x,y,pose,ink,printed};
  }
  function walk(level,path) {
    let s=initial(level);
    if(typeof path!=='string'||path.length>level.limit) throw Error('Route exceeds roll limit.');
    for(const d of path){
      if(s.printed===level.goals.length) throw Error('Plate already complete.');
      s=step(level,s,d); if(!s) throw Error('Route leaves the plate.');
    }
    return s;
  }
  function key(s){return [s.x,s.y,s.pose.join(''),s.ink,s.printed].join('/');}
  // A FIFO traversal explores every shallower layer before accepting a witness.
  function* search(level,start,limit){
    const nodes=[{s:start,prev:-1,via:'',depth:0}], seen=new Set([key(start)]), widths=[];
    for(let i=0;i<nodes.length;i++){
      if(i && i%512===0)yield i;
      const node=nodes[i], depth=node.depth; widths[depth]=(widths[depth]||0)+1;
      if(node.s.printed===level.goals.length){
        let path='', n=node; while(n.prev>=0){path=n.via+path;n=nodes[n.prev];}
        return {path,length:depth,expanded:i+1,completeLayers:widths.slice(0,depth)};
      }
      if(depth===limit)continue;
      for(const d of ['N','E','S','W']){
        const s=step(level,node.s,d);if(!s)continue;
        const id=key(s);if(seen.has(id))continue;seen.add(id);
        nodes.push({s,prev:i,via:d,depth:depth+1});
      }
    }
    return null;
  }
  function solve(level,limit=level.limit){
    const searcher=search(level,initial(level),limit);
    let result;
    do {result=searcher.next();} while(!result.done);
    return result.value;
  }
  return {initialPose,colors,rotate,initial,step,walk,key,solve,search};
})();
if(typeof module!=='undefined')module.exports=Ink;
