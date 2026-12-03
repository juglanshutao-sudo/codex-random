/* Shared, deterministic rules for the browser and Node verification. */
(function (root) {
  'use strict';
  const N = 6, BUDGET = 7;
  const names = ['Trilobite', 'Ammonite', 'Fern frond'];
  const coord = i => 'ABCDEF'[i % N] + (1 + Math.floor(i / N));
  const whole = () => ({x:0, y:0, w:N, h:N});
  const inside = (p, i) => i % N >= p.x && i % N < p.x + p.w &&
    Math.floor(i / N) >= p.y && Math.floor(i / N) < p.y + p.h;
  function rng(seed) {
    let s = 2166136261;
    for (const c of seed) s = Math.imul(s ^ c.charCodeAt(0), 16777619);
    return () => {
      s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }
  function cutParts(rect, mode, edge) {
    const {x,y,w,h} = rect;
    if (mode === 'vertical' && edge > x && edge < x+w)
      return [{x,y,w:edge-x,h}, {x:edge,y,w:x+w-edge,h}];
    if (mode === 'horizontal' && edge > y && edge < y+h)
      return [{x,y,w,h:edge-y}, {x,y:edge,w,h:y+h-edge}];
    return null;
  }
  function solution(groups, rect = whole()) {
    if (groups.length < 2) return [];
    for (const mode of ['vertical','horizontal']) {
      for (let edge=1; edge<N; edge++) {
        const parts = cutParts(rect,mode,edge);
        if (!parts) continue;
        const pair = parts.map(part => groups.filter(g => g.every(i => inside(part,i))));
        if (pair.some(p => !p.length) || pair[0].length+pair[1].length !== groups.length) continue;
        const rest = pair.map((g,j) => solution(g,parts[j]));
        if (rest.every(Boolean)) {
          const cell = mode === 'vertical' ? rect.y*N+edge-1 : (edge-1)*N+rect.x;
          return [{mode,cell},...rest.flat()];
        }
      }
    }
    return null;
  }
  const fixed = {
    'MARL-01': [[7,8,14], [10,9,16], [26,20,27]]
  };
  function layout(seed) {
    if (fixed[seed]) return fixed[seed].map(g => g.slice());
    const rand = rng(seed);
    const shapes = [
      [[0,0],[1,0],[2,0]], [[0,0],[0,1],[0,2]],
      [[0,0],[1,0],[1,1]], [[0,0],[0,1],[1,1]],
      [[1,0],[0,1],[1,1]], [[0,0],[1,0],[0,1]]
    ];
    for (let t=0;t<2000;t++) {
      const groups = [];
      for (let k=0;k<3;k++) {
        const shape = shapes[Math.floor(rand()*shapes.length)];
        const x = Math.floor(rand()*(N-Math.max(...shape.map(([dx])=>dx))));
        const y = Math.floor(rand()*(N-Math.max(...shape.map(([,dy])=>dy))));
        const cells = shape.map(([dx,dy])=>(y+dy)*N+x+dx);
        const pivot = Math.floor(rand()*3);
        groups.push([...cells.slice(pivot),...cells.slice(0,pivot)]);
      }
      const distinct = new Set(groups.flat()).size === 9;
      const spaced = groups.every((g,j) => groups.slice(j+1).every(h =>
        Math.abs(g[0]%N-h[0]%N) + Math.abs(Math.floor(g[0]/N)-Math.floor(h[0]/N)) >= 3));
      if (distinct && spaced && solution(groups)) return groups;
    }
    return layout('MARL-01');
  }
  function create(input='MARL-01') {
    const seed = String(input).trim().toUpperCase();
    if (!/^[A-Z0-9-]{1,24}$/.test(seed)) throw new Error('Use 1–24 letters, numbers or hyphens.');
    const groups = layout(seed);
    return {seed, groups, status:names.map(()=> 'buried'), parts:[whole()],
      seen:groups.map(g=>g[0]), budget:BUDGET, moves:[], seams:[], ending:null, log:[]};
  }
  const owner = (s,i) => s.groups.findIndex(g=>g.includes(i));
  function evidenceForSection(s, rect) {
    const map=Array(N*N).fill(-2);
    for (const i of s.seen) map[i]=owner(s,i);
    const activeIds=s.status.flatMap((status,id) =>
      status==='buried' && s.seen.some(i => map[i]===id && inside(rect,i)) ? [id] : []);
    return {map,activeIds};
  }
  function preview(s,mode,cell) {
    if (s.ending) return {error:'This survey is closed.'};
    if (!Number.isInteger(cell) || cell<0 || cell>=N*N) return {error:'Choose a square on the slab.'};
    const rect = s.parts.find(p=>inside(p,cell));
    if (!rect) return {error:'This section has already been lifted.'};
    if (mode === 'probe') {
      const area = [];
      for (let i=0;i<N*N;i++)
        if (inside(rect,i) && Math.abs(i%N-cell%N)<=1 &&
          Math.abs(Math.floor(i/N)-Math.floor(cell/N))<=1 && !s.seen.includes(i)) area.push(i);
      return area.length ? {cost:1,area,rect} : {error:'This window is fully mapped. Choose another square.'};
    }
    if (!['vertical','horizontal'].includes(mode)) return {error:'Select a tool.'};
    const vertical = mode === 'vertical';
    const edge = vertical ? cell%N+1 : Math.floor(cell/N)+1;
    const pair = cutParts(rect,mode,edge);
    if (!pair) return {error:'That edge is outside this section. Move the guide inward.'};
    const across = [];
    for (let n=vertical?rect.y:rect.x; n<(vertical?rect.y+rect.h:rect.x+rect.w); n++) {
      const b = vertical?n*N+edge:edge*N+n;
      across.push([b-(vertical?1:N),b]);
    }
    const risk = new Set();
    let unknown = 0;
    for (const [a,b] of across) {
      const ka = s.seen.includes(a), kb = s.seen.includes(b);
      const oa = ka ? owner(s,a) : -2, ob = kb ? owner(s,b) : -2;
      if (ka && kb && oa >= 0 && oa===ob && s.status[oa]==='buried') risk.add(names[oa]);
      else if (oa!==-1 && ob!==-1 && (!ka || !kb)) unknown++;
    }
    const label = vertical ? 'ABCDEF'[edge-1]+' / '+'ABCDEF'[edge] : edge+' / '+(edge+1);
    return {cost:2,rect,pair,risk:[...risk],unknown,across,edge,label};
  }
  function apply(s,mode,cell) {
    const p = preview(s,mode,cell);
    if (p.error) return p.error;
    if (s.budget<p.cost) return 'Insufficient shifts.';
    let note;
    if (mode==='probe') {
      s.seen.push(...p.area);
      const traces = p.area.filter(i=>owner(s,i)>=0);
      note = 'Probed '+coord(cell)+' · '+p.area.length+' cells mapped, '+traces.length+' fossil traces.';
    } else {
      const broken=[], lifted=[];
      s.seams.push({mode,edge:p.edge,rect:{...p.rect}});
      s.parts=s.parts.filter(r=>r!==p.rect);
      for (let j=0;j<3;j++) {
        const g=s.groups[j];
        if (s.status[j]==='buried' && p.pair.every(part=>g.some(i=>inside(part,i)))) {
          s.status[j]='broken'; broken.push(names[j]); s.seen.push(...g);
        }
      }
      for (const part of p.pair) {
        const ids=[0,1,2].filter(j=>s.status[j]==='buried' && s.groups[j].every(i=>inside(part,i)));
        if (ids.length===1) {
          const j=ids[0]; s.status[j]='lifted'; lifted.push(names[j]); s.seen.push(...s.groups[j]);
        } else if (ids.length>1) s.parts.push(part);
      }
      note = 'Cut '+p.label+' · '+[broken.length?'fractured '+broken.join(' + '):'',lifted.length?'lifted '+lifted.join(' + '):''].filter(Boolean).join(', ');
      if (!broken.length && !lifted.length) note += 'trimmed bare matrix';
      note+='.';
    }
    s.seen=[...new Set(s.seen)];
    s.moves.push({mode,cell}); s.log.push(note); s.budget-=p.cost;
    if (s.status.every(a=>a==='lifted')) s.ending='complete';
    else if (s.parts.length===0 || s.budget<2) s.ending='closed';
    return null;
  }
  const save = s => JSON.stringify({v:1,seed:s.seed,moves:s.moves});
  function restore(raw) {
    const data=JSON.parse(raw);
    if (!data || data.v!==1 || typeof data.seed!=='string' || !Array.isArray(data.moves) || data.moves.length>BUDGET) throw new Error('Invalid journal.');
    const s=create(data.seed);
    for (const a of data.moves)
      if (!a || apply(s,a.mode,a.cell)) throw new Error('Invalid survey move.');
    return s;
  }
  const engine={N,BUDGET,names,coord,inside,layout,solution,create,owner,evidenceForSection,preview,apply,save,restore,rng};
  if (typeof module==='object') module.exports=engine;
  else root.Bedding=engine;
})(globalThis);
