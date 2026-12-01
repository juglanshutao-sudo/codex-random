/* Current Etch v1. Coordinates are in plate units, independent of display size. */
(function (root) {
  "use strict";
  const W = 680, H = 340;
  const fields = {confluence:"合流", gyre:"回旋", shear:"剪流"};
  const inks = {pine:["松烟", "#193e37", "#bd502f"], indigo:["靛青", "#203d65", "#a86526"], soot:["炭黑", "#292825", "#777365"]};
  const initial = {version:1, seed:42, field:"confluence", spacing:5, ink:"pine"};
  function edition(raw) {
    if (!raw || raw.version !== 1 || !Number.isInteger(raw.seed) || raw.seed < 0 || raw.seed > 999999 ||
        typeof raw.field!=="string" || typeof raw.ink!=="string" || !Object.hasOwn(fields,raw.field) || !Object.hasOwn(inks,raw.ink) ||
        !Number.isInteger(raw.spacing) || raw.spacing < 3 || raw.spacing > 10) throw new Error("印版参数无效。版号须为 0 至 999999，线距须为 3 至 10。");
    return {version:1, seed:raw.seed,field:raw.field,spacing:raw.spacing,ink:raw.ink};
  }
  function random(seed) {
    let state = seed >>> 0;
    return () => {state = (Math.imul(state,1664525) + 1013904223) >>> 0; return state/4294967296;};
  }
  function makeField(seed, type) {
    const rng = random(seed ^ 0xa0d59c71);
    const phase = rng()*5, tilt = (rng()-.5)*.16;
    const nodes = [[W*(.28+.13*rng()), H*(.52+.18*rng()), 86+35*rng()],
                   [W*(.62+.10*rng()), H*(.40+.18*rng()), -(66+35*rng())]];
    return (x,y) => {
      let vx = type === "gyre" ? .14 : 1, vy = tilt+.26*Math.cos(x/95+phase);
      if (type === "shear") return [1+.13*Math.cos(y/70),.6*Math.sin(x/77+phase)+.52*Math.cos(x/110-y/58)];
      for (const [cx,cy,strength] of nodes) {
        const dx=x-cx, dy=y-cy, f=strength/(dx*dx+dy*dy+24);
        vx -= f*dy;
        vy += f*dx;
      }
      return [vx,vy];
    };
  }
  function inside(x,y) {
    const u=(x-W/2)/(W*.49);
    if (Math.abs(u)>=1) return false;
    const axis=H*(.55+.08*Math.sin(u*3.7)-.095*u);
    const radius=H*(.41+.073*Math.cos(4.7*u+.8))*Math.pow(1-u*u,.74);
    return Math.abs(y-axis)<radius;
  }
  function tangent(f,x,y) {
    const [vx,vy]=f(x,y), n=Math.hypot(vx,vy);
    return n>1e-8 && Number.isFinite(n) ? [vx/n,vy/n] : null;
  }
  // Midpoint integration on the unit tangent, so speed never sets ink density.
  function step(f,p,h) {
    const a=tangent(f,...p);
    if (!a) return null;
    const b=tangent(f,p[0]+a[0]*h/2,p[1]+a[1]*h/2);
    return b ? [p[0]+b[0]*h,p[1]+b[1]*h] : null;
  }
  class Grid {
    constructor(size) {this.size=size; this.cells=new Map();}
    key(i,j) {return i+":"+j;}
    add(p,tag) {
      const key=this.key(Math.floor(p[0]/this.size),Math.floor(p[1]/this.size));
      if (!this.cells.has(key)) this.cells.set(key,[]);
      this.cells.get(key).push([p,tag]);
    }
    near(p,r,skip) {
      const i=Math.floor(p[0]/this.size), j=Math.floor(p[1]/this.size), n=Math.ceil(r/this.size);
      for(let x=i-n;x<=i+n;x++) for(let y=j-n;y<=j+n;y++) {
        const bin=this.cells.get(this.key(x,y));
        if(bin) for(const [q,tag] of bin)
          if((!skip || !skip(tag)) && (q[0]-p[0])**2+(q[1]-p[1])**2<r*r) return true;
      }
      return false;
    }
  }
  function trace(f,origin,spacing,global,domain) {
    const local=new Grid(spacing);
    const h=spacing*.49, gap=spacing*.80;
    local.add(origin,0);
    function run(sign) {
      const chain=[];
      let p=origin;
      for(let i=1;i<=1700;i++){
        const next=step(f,p,sign*h), serial=sign*i;
        if(!next || !domain(...next) || global.near(next,gap) ||
          local.near(next,gap,k=>Math.abs(k-serial)<=4)) break;
        chain.push(next); local.add(next,serial); p=next;
      }
      return chain;
    }
    const forward=run(1), back=run(-1);
    return back.reverse().concat([origin],forward);
  }
  function generate(raw) {
    const s=edition(raw), rng=random(s.seed^0x6a09e667), f=makeField(s.seed,s.field);
    const global=new Grid(s.spacing), paths=[], candidates=[];
    // Permuted, jittered lattice avoids always privileging one side of the plate.
    for(let y=0;y<H;y+=s.spacing) for(let x=0;x<W;x+=s.spacing) {
      const p=[x+rng()*s.spacing,y+rng()*s.spacing];
      if(inside(...p)) candidates.push(p);
    }
    for(let i=candidates.length-1;i>0;i--) {
      const j=Math.floor(rng()*(i+1)); [candidates[i],candidates[j]]=[candidates[j],candidates[i]];
    }
    for(const p of candidates) {
      if(global.near(p,s.spacing*1.07)) continue;
      const points=trace(f,p,s.spacing,global,inside);
      if(points.length<8) continue;
      for(const q of points) global.add(q,0);
      const warm=p[0] > W*.58 && p[1] < H*(.39+.09*Math.sin(p[0]/70)) && rng()>.18;
      paths.push({points, warm, width: .72+1.55*(rng()**1.7)});
    }
    return paths;
  }
  const api={initial,edition,fields,inks,makeField,inside,step,Grid,trace,generate,W,H};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Etch=api;
})(globalThis);
