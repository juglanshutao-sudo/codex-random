/* Chart directions, clockwise in the drawn rectangle: east, south, west, north. */
(function (root) {
  const delta = [[1,0], [0,1], [-1,0], [0,-1]];
  const actions = ['F','L','R'];
  const at = (p,x,y) => p.x === x && p.y === y;
  const accepts = (p,s) => (p.face === undefined || p.face === s.face) && (p.dir === undefined || p.dir === s.dir);
  const start = l => ({...l.start, face:0, stamp:0});
  const won = (l,s) => s.stamp === l.stamps.length && at(l.goal,s.x,s.y);
  const key = s => [s.x,s.y,s.dir,s.face,s.stamp].join(',');
  function step(l,s,action,twist=true) {
    if (won(l,s)) return {state:s,error:'done'};
    if (action === 'L' || action === 'R') {
      const turn = (action === 'R' ? 1 : -1) * (s.face ? -1 : 1);
      return {state:{...s,dir:(s.dir+turn+4)%4}};
    }
    if (action !== 'F') return {state:s,error:'action'};
    const w=l.map[0].length, h=l.map.length, [dx,dy]=delta[s.dir];
    let x=s.x+dx, y=s.y+dy, face=s.face;
    const seam=x<0 || x>=w;
    if (seam) {
      x=(x+w)%w;
      if (twist) { y=h-1-y; face=1-face; }
    }
    if (y<0 || y>=h || l.map[y][x]==='#') return {state:s,error:'wall'};
    const next={...s,x,y,face};
    const gate=l.gates.find(g=>at(g,x,y));
    if (gate && !accepts(gate,next)) return {state:s,error:'gate',gate};
    const target=l.stamps[s.stamp];
    let event='';
    if (target && at(target,x,y)) {
      if (accepts(target,next)) { next.stamp++; event='stamp'; }
      else event='wrongFace';
    } else if (l.stamps.slice(s.stamp+1).some(t=>at(t,x,y))) event='order';
    if (at(l.goal,x,y) && next.stamp<l.stamps.length) event='early';
    return {state:next,seam,event};
  }
  function solve(l,initial=start(l),twist=true) {
    const queue=[{s:initial,path:''}], seen=new Set([key(initial)]);
    for (let i=0;i<queue.length;i++) {
      const {s,path}=queue[i];
      if (won(l,s)) return path;
      for (const action of actions) {
        const r=step(l,s,action,twist), k=key(r.state);
        if (r.error || seen.has(k)) continue;
        seen.add(k); queue.push({s:r.state,path:path+action});
      }
    }
    return null;
  }
  const api={start,step,won,solve,key,actions,at,accepts};
  if (typeof module === 'object' && module.exports) module.exports=api;
  else root.Courier=api;
})(globalThis);
