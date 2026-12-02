/* Dockshift's discrete state machine. One occupant can hand off a gate to another. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Dock = factory();
})(globalThis, function () {
  'use strict';
  const dirs = ['U','R','D','L'];
  function parse(rows) {
    if (!Array.isArray(rows) || rows.length < 3) throw Error('Missing yard');
    const width = rows[0].length, height = rows.length;
    const floor = [], goals = [], gates = [], boxes = [], letters = [];
    const gateBit = new Int32Array(width * height);
    let player = -1;
    for (const [y,row] of rows.entries()) {
      if (row.length !== width) throw Error('Jagged yard');
      for (let x = 0; x < width; x++) {
        const i = y * width + x, c = row[x];
        if (!'#.@!ABCabc'.includes(c)) throw Error('Unknown cell');
        if (c !== '#' && (!y || !x || y===height-1 || x===width-1)) throw Error('Open perimeter');
        floor[i] = c !== '#';
        if (c==='@') {
          if (player!==-1) throw Error('Multiple drivers');
          player=i;
        }
        if (c==='!') {
          if (gates.length>=16) throw Error('Too many gates');
          gateBit[i]=1<<gates.length; gates.push(i);
        }
        if (/[ABC]/.test(c)) {
          if (letters.includes(c)) throw Error('Duplicate cargo');
          letters.push(c); boxes.push(i);
        }
        if (/[abc]/.test(c)) {
          if (goals[c]!==undefined) throw Error('Duplicate berth');
          goals[c]=i;
        }
      }
    }
    if (player===-1 || !boxes.length || Object.keys(goals).length!==boxes.length || letters.some(c=>goals[c.toLowerCase()]===undefined)) throw Error('Unpaired manifest');
    return {width,height,floor,gates,gateBit,goals:letters.map(l=>goals[l.toLowerCase()]),letters,
      start:{player,boxes,closed:0},delta:{U:-width,R:1,D:width,L:-1}};
  }
  const key = s => [s.player,s.closed,...s.boxes].join(',');
  const won = (b,s) => s.boxes.every((p,i)=>p===b.goals[i]);
  function move(b,s,d) {
    const v=b.delta[d];
    if (v===undefined) return null;
    const cur=s.player, dest=cur+v;
    const free = p => b.floor[p] && !(s.closed & b.gateBit[p]);
    if (!free(dest)) return null;
    const i=s.boxes.indexOf(dest);
    let boxes=s.boxes;
    if (i!==-1) {
      if (!free(dest+v) || boxes.includes(dest+v)) return null;
      boxes=boxes.slice(); boxes[i]=dest+v;
    }
    return {state:{player:dest,boxes,closed:s.closed|b.gateBit[cur]},push:i!==-1};
  }
  function replay(b,route,from=b.start) {
    if (typeof route!=='string' || !/^[URDL]*$/.test(route)) throw Error('Route accepts U R D L');
    let state=from, pushes=0;
    for (const [i,d] of [...route].entries()) {
      if (won(b,state)) throw Error('Move after clearance at '+(i+1));
      const next=move(b,state,d);
      if (!next) throw Error('Blocked at move '+(i+1));
      state=next.state; pushes+=Number(next.push);
    }
    return {state,steps:route.length,pushes,won:won(b,state)};
  }
  // Reverse pulls on an empty static yard are a safe, typed lower bound.
  // A closed gate and other cargo only remove real push opportunities.
  function pushDistances(b,closed) {
    const available = p => b.floor[p] && !(b.gateBit[p] & closed);
    return b.goals.map(goal=>{
      const dist=Array(b.floor.length).fill(Infinity),q=[goal]; dist[goal]=0;
      for (let head=0;head<q.length;head++) for (const v of Object.values(b.delta)) {
        const p=q[head]-v;
        if (available(p) && available(p-v) && dist[p]===Infinity) {
          dist[p]=dist[q[head]]+1; q.push(p);
        }
      }
      return dist;
    });
  }
  class Heap {
    constructor(){this.a=[];}
    earlier(a,b){return a.f<b.f || a.f===b.f && (a.steps<b.steps || a.steps===b.steps && a.seq<b.seq);}
    add(n) {
      let i=this.a.length; this.a.push(n);
      while (i) {
        const p=(i-1)>>1;
        if (!this.earlier(n,this.a[p])) break;
        this.a[i]=this.a[p]; i=p;
      }
      this.a[i]=n;
    }
    pop() {
      const a=this.a, top=a[0], last=a.pop();
      if (!a.length) return top;
      let i=0;
      while (2*i+1<a.length) {
        let k=2*i+1;
        if (k+1<a.length && this.earlier(a[k+1],a[k])) k++;
        if (!this.earlier(a[k],last)) break;
        a[i]=a[k]; i=k;
      }
      a[i]=last; return top;
    }
  }
  function solve(b,start=b.start,limit=180000) {
    const masks=new Map();
    function h(s) {
      if (!masks.has(s.closed)) masks.set(s.closed,pushDistances(b,s.closed));
      const distances=masks.get(s.closed);
      return s.boxes.reduce((n,p,i)=>n+distances[i][p],0);
    }
    const heap=new Heap(), seen=new Map();
    let seq=0, explored=0;
    function add(s,pushes,steps,parent,dir) {
      const f=pushes+h(s);
      if (!Number.isFinite(f)) return;
      const id=key(s), prior=seen.get(id);
      if (prior && (prior.pushes<pushes || prior.pushes===pushes && prior.steps<=steps)) return;
      const node={s,pushes,steps,f,parent,dir,seq:seq++};
      seen.set(id,node); heap.add(node);
    }
    add(start,0,0,null,'');
    while (heap.a.length) {
      const n=heap.pop();
      if (n!==seen.get(key(n.s))) continue;
      if (won(b,n.s)) {
        const path=[]; for (let at=n;at.parent;at=at.parent) path.push(at.dir);
        return {status:'solved',route:path.reverse().join(''),pushes:n.pushes,steps:n.steps,explored};
      }
      if (explored>=limit) return {status:'limit',explored};
      explored++;
      for (const dir of dirs) {
        const r=move(b,n.s,dir);
        if (r) add(r.state,n.pushes+Number(r.push),n.steps+1,n,dir);
      }
    }
    return {status:'deadlock',explored};
  }
  return {parse,move,key,won,solve,replay,dirs};
});
