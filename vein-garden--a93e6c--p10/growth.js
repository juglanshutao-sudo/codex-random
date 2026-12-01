(function (root) {
  'use strict';
  const forms = {
    lobata: { name: 'Lobata', zh: '裂缘叶', plate: '01', width: 142 },
    lancea: { name: 'Lancea', zh: '披针叶', plate: '02', width: 82 },
    undula: { name: 'Undula', zh: '波缘叶', plate: '03', width: 155 }
  };
  const initial = { format: 'vein-garden/1', seed: 1847, form: 'lobata', density: 1300, reach: 38, frame: 55, field: false, events: [] };
  const clamp = (n, a, b) => Math.max(a, Math.min(b, n));
  function rng(seed) {
    let s = seed >>> 0;
    return function () {
      s = (s + 0x6d2b79f5) >>> 0;
      let t = Math.imul(s ^ s >>> 15, s | 1);
      t ^= t + Math.imul(t ^ t >>> 7, t | 61);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function geometry(recipe) {
    const random = rng(recipe.seed);
    const bend = 22 + random() * 28;
    const phase = random() * Math.PI;
    const mode = recipe.form;
    function axis(t) {
      return { x: 248 + 375*t + bend*Math.sin(Math.PI*t), y: 457 - 396*t + 22*Math.sin(Math.PI*t) };
    }
    function width(t, side) {
      if (t <= 0 || t >= 1) return 0;
      const envelope = forms[mode].width * Math.pow(Math.sin(Math.PI*t), mode === 'lancea' ? 0.87 : 0.68);
      const shifted = t + side * 0.015;
      const lobe = mode === 'lobata' ? 0.79 + 0.21*Math.sin(shifted*11*Math.PI+phase) :
        mode === 'undula' ? 0.93 + 0.07*Math.sin(shifted*7*Math.PI+phase) : 1;
      const teeth = 0.985 + 0.015*Math.sin(t*165*Math.PI);
      return envelope * lobe * teeth * (1+side*0.06*Math.sin(t*4*Math.PI));
    }
    function point(t, u) {
      const a = axis(t);
      const phaseSlope = Math.PI * Math.cos(Math.PI*t);
      const dx = 375 + bend * phaseSlope, dy = -396 + 22 * phaseSlope;
      const length = Math.hypot(dx, dy);
      const d = u * width(t, Math.sign(u));
      return { x: a.x - dy * d / length, y: a.y + dx * d / length };
    }
    return { axis, point, width };
  }
  function endFrame(recipe) {
    return Math.max(96, ...recipe.events.map(e => Math.min(240, e.at + 32)));
  }
  function validate(d) {
    const integer = (n,a,b) => Number.isInteger(n) && n >= a && n <= b;
    if (!d || d.format !== initial.format || typeof d.form !== 'string' || !Object.hasOwn(forms,d.form) ||
        !integer(d.seed,0,999999) || !integer(d.density,500,2200) || !integer(d.reach,20,70) ||
        !Array.isArray(d.events) || d.events.length > 48) throw Error('档案格式或生长参数无效');
    for (const e of d.events) {
      if (!e || !['add','erase'].includes(e.tool) || !integer(e.at,0,239) ||
          !integer(e.x,0,800) || !integer(e.y,0,560)) throw Error('干预记录无效');
    }
    if (d.field !== undefined && typeof d.field !== 'boolean') throw Error('养分显示设置无效');
    if (d.view !== undefined && !['specimen','difference'].includes(d.view)) throw Error('印版视图无效');
    if (!integer(d.frame,0,endFrame(d))) throw Error('生长帧超出范围');
    return { format:initial.format, seed:d.seed, form:d.form, density:d.density, reach:d.reach,
      frame:d.frame, field:d.field === true, view:d.view || 'specimen', events:d.events.map(({at,tool,x,y})=>({at,tool,x,y})) };
  }
  const dist2 = (a,b) => (a.x-b.x)**2 + (a.y-b.y)**2;
  function nearest(point, nodes, start = 0, best = -1, d2 = Infinity) {
    for (let i=start; i<nodes.length; i++) {
      const d = dist2(point,nodes[i]);
      if (d < d2) { best = i; d2 = d; }
    }
    return { best, d2 };
  }
  function addSource(state, p, ink = false) {
    const metric = nearest(p, state.nodes);
    state.sources.push({ ...p, ...metric, ink });
  }
  function intervene(state, event, index) {
    const p = {x:event.x,y:event.y};
    if (event.tool === 'erase') {
      state.sources = state.sources.filter(s => dist2(p,s) > 44**2);
      return;
    }
    const random = rng((state.recipe.seed + 37) ^ Math.imul(index+1, 2654435761) ^ event.x*43 ^ event.y);
    const anchor = state.nodes[nearest(p,state.nodes).best];
    const distance = Math.sqrt(dist2(p,anchor));
    const count = Math.ceil(distance / 10);
    for (let i=1;i<count;i++) {
      const f = i/count;
      addSource(state,{x: anchor.x+(p.x-anchor.x)*f + (random()-0.5)*12,
        y:anchor.y+(p.y-anchor.y)*f + (random()-0.5)*12}, true);
    }
    for (let i=0;i<66;i++) {
      const rad = Math.sqrt(random())*34, theta=random()*2*Math.PI;
      addSource(state,{x:clamp(p.x+rad*Math.cos(theta),2,798), y:clamp(p.y+rad*Math.sin(theta),2,558)},true);
    }
  }
  function applyFrame(state) {
    state.recipe.events.forEach((e,i) => {if(e.at === state.frame) intervene(state,e,i);});
  }
  function start(recipe) {
    const geo = geometry(recipe), random=rng(recipe.seed ^ 0x9248);
    const root = geo.axis(0);
    const state = {recipe,geo,frame:0, nodes:[{...root,p:-1}],sources:[],guide:0};
    for(let i=0;i<recipe.density;i++){
      let t,u;
      do {
        t=random(); u=random()*2-1;
      } while(random()*forms[recipe.form].width*1.08 > geo.width(t,Math.sign(u)));
      addSource(state,geo.point(t,u));
    }
    applyFrame(state);
    return state;
  }
  function step(state) {
    const {nodes, sources, recipe} = state;
    const original = nodes.length;
    const pulls = new Map();
    for (const s of sources) {
      if (s.d2 <= 36 || s.d2 > recipe.reach**2) continue;
      const v = nodes[s.best], d = Math.sqrt(s.d2);
      const pull = pulls.get(s.best) || {x:0, y:0};
      pull.x += (s.x-v.x)/d;
      pull.y += (s.y-v.y)/d;
      pulls.set(s.best,pull);
    }
    if (state.frame < 57) {
      const end=state.geo.axis((state.frame+1)/57);
      nodes.push({...end,p:state.guide});
      state.guide=nodes.length-1;
    }
    for(const [parent,pull] of pulls){
      const v=nodes[parent], mag=Math.hypot(pull.x,pull.y);
      if (mag < 1e-8) continue;
      const q={x:v.x+5.9*pull.x/mag,y:v.y+5.9*pull.y/mag,p:parent};
      if (v.children?.some(i => dist2(nodes[i],q)<5.7)) continue;
      if (v.children) v.children.push(nodes.length); else v.children=[nodes.length];
      nodes.push(q);
    }
    state.sources = sources.filter(s=>{
      const m = nearest(s, nodes, original,s.best,s.d2);
      s.best=m.best; s.d2=m.d2;
      return s.d2>36;
    });
    state.frame++;
    applyFrame(state);
    return state;
  }
  function at(recipe, frame = recipe.frame) {
    const state=start(recipe);
    while(state.frame < frame) step(state);
    return state;
  }
  // Compare the directed segments at the same 0.1-unit precision as the SVG print.
  function compare(treated, baseline) {
    function printEdges(nodes) {
      const edges = new Map();
      for (const end of nodes.slice(1)) {
        const start = nodes[end.p];
        const key = [start.x,start.y,end.x,end.y].map(n=>n.toFixed(1)).join(' ');
        edges.set(key,[start,end]);
      }
      return edges;
    }
    const current = printEdges(treated.nodes);
    const control = printEdges(baseline.nodes);
    const only = (a,b) => Array.from(a,([k,v]) => b.has(k) ? null : v).filter(Boolean);
    return { added:only(current,control), absent:only(control,current) };
  }
  const api={forms,initial,clamp,rng,geometry,endFrame,validate,nearest,start,step,at,intervene,compare};
  root.VeinGarden=api;
  if(typeof module !== 'undefined') module.exports=api;
})(globalThis);
