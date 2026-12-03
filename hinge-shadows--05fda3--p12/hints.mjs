import {stops} from './playbill.mjs';
import {turn} from './geometry.mjs';

// Reverse BFS from the unique verified solution. Check each predecessor's
// forward motion, so a hint is certified in the direction the player turns.
const atlas=new WeakMap();
export function hintMap(act){
  if(atlas.has(act))return atlas.get(act);
  const map=new Map([[String(act.target),{remaining:0}]]);
  const queue=[act.target];
  for(let n=0;n<queue.length;n++){
    const to=queue[n],remaining=map.get(String(to)).remaining+1;
    for(let joint=0;joint<to.length;joint++)for(const old of stops){
      if(old===to[joint])continue;
      const from=to.slice();from[joint]=old;
      const key=String(from);
      if(map.has(key))continue;
      // The reverse endpoint is checked by this turn as well.
      if(!turn(act.panels,to,joint,old).next || !turn(act.panels,from,joint,to[joint]).next)continue;
      map.set(key,{joint,value:to[joint],remaining});
      queue.push(from);
    }
  }
  atlas.set(act,map);return map;
}
