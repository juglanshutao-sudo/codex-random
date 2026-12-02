import {transfer} from '../engine.mjs';
export function explore(level) {
  const paths = new Map([[level.start.join(','),[]]]);
  const queue = [level.start];
  for(let i=0;i<queue.length;i++){
    const water=queue[i], path=paths.get(water.join(','));
    level.gates.forEach((_,g)=>{
      const next=transfer(level,water,g);
      if(!next || paths.has(next.join(','))) return;
      queue.push(next);
      paths.set(next.join(','),[...path,g]);
    });
  }
  return paths;
}
