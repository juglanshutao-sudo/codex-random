export const directions = {
  U: [0,-1], R: [1,0], D: [0,1], L: [-1,0], W: [0,0]
};
export const phases = [
  [1,0,'东','→'], [1,1,'东南','↘'], [0,1,'南','↓'], [-1,1,'西南','↙'],
  [-1,0,'西','←'], [-1,-1,'西北','↖'], [0,-1,'北','↑'], [1,-1,'东北','↗']
];
export const actions = Object.keys(directions);

export function compile(raw) {
  const {rows} = raw, width = rows[0].length, height = rows.length;
  const field = rows.join('');
  if (rows.some(r => r.length !== width) || !/^[.a#SG]+$/.test(field) ||
      [...field].filter(x=>x==='S').length !== 1 || [...field].filter(x=>x==='G').length !== 1)
    throw Error('Invalid courtyard');
  const posts = raw.posts.map(([x,y,h,movable]) => ({p:y*width+x,h,movable}));
  if (posts.some(({p,h})=>!['a','.'].includes(field[p]) || !Number.isInteger(h) || h<1) ||
      new Set(posts.map(o=>o.p)).size!==posts.length) throw Error('Invalid posts');
  return {...raw,width,height,field,start:field.indexOf('S'),goal:field.indexOf('G'),posts};
}

export function initial(level) {
  return {p:level.start, phase:level.phase, posts:level.posts.map(post=>post.p)};
}
export function neighbor(level,p,dx,dy) {
  const x = p%level.width+dx, y = Math.floor(p/level.width)+dy;
  return x<0 || x>=level.width || y<0 || y>=level.height ? -1 : y*level.width+x;
}
export function shadows(level, posts, phase) {
  const shade = new Map();
  for (let p=0;p<level.field.length;p++) {
    if ('aSG'.includes(level.field[p])) shade.set(p,['roof']);
  }
  const [dx,dy] = phases[phase];
  for (const [id,base] of posts.entries()) {
    let p=base;
    for (let n=0;n<level.posts[id].h;n++) {
      p=neighbor(level,p,dx,dy);
      if (p<0 || level.field[p]==='#' || posts.includes(p)) break;
      if (!shade.has(p)) shade.set(p,[]);
      shade.get(p).push(id);
    }
  }
  return shade;
}
export function step(level,state,action) {
  if (!Object.hasOwn(directions,action)) return {kind:'blocked',why:'action'};
  const [dx,dy] = directions[action];
  const p = neighbor(level,state.p,dx,dy);
  if (p<0 || level.field[p]==='#') return {kind:'blocked',why:'wall'};
  const id = state.posts.indexOf(p), posts=[...state.posts];
  if (id>=0) {
    if (!level.posts[id].movable) return {kind:'blocked',why:'fixed'};
    const dest=neighbor(level,p,dx,dy);
    if (dest<0 || '#G'.includes(level.field[dest]) || posts.includes(dest))
      return {kind:'blocked',why:'jam'};
    posts[id]=dest;
  }
  const next=(state.phase+1)%phases.length;
  const nowShade=shadows(level,posts,state.phase).get(p)??[];
  const nextShade=shadows(level,posts,next).get(p)??[];
  const after={p,phase:next,posts};
  const kind=!nowShade.length?'exposed-now':!nextShade.length?'exposed-next':p===level.goal?'won':'safe';
  return {kind,after,nowShade,nextShade,pushed:id,phase:state.phase,action};
}
export function solve(level,start=initial(level),options={}) {
  const queue=[{state:start,path:''}], seen=new Set();
  const key=s=>[s.p,s.phase,...s.posts].join('/');
  seen.add(key(start));
  if(start.p===level.goal) return {path:'',visited:1};
  for(let i=0;i<queue.length;i++){
    const {state,path}=queue[i];
    for(const a of actions){
      if(options.noWait && a==='W') continue;
      const r=step(level,state,a);
      if(options.noPush && r.pushed>=0) continue;
      if(r.kind==='won') return {path:path+a,visited:seen.size};
      if(r.kind!=='safe' || seen.has(key(r.after))) continue;
      seen.add(key(r.after)); queue.push({state:r.after,path:path+a});
    }
  }
  return {path:null,visited:seen.size};
}
export function replay(level,path) {
  let state=initial(level); const frames=[];
  for(const a of path){
    if(frames.length && frames.at(-1).kind!=='safe') throw Error('Action after ending');
    const r=step(level,state,a);
    if(r.kind==='blocked') throw Error('Blocked action in record');
    frames.push(r); state=r.after;
  }
  return {state,frames,kind:frames.at(-1)?.kind??'safe'};
}
