/* Shared by the browser and the offline certificate verifier. */
(function (root, factory) {
  const engine = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = engine;
  else root.Rope = engine;
})(globalThis, function () {
  'use strict';
  const cols = 9, rows = 6;
  const vertex = (x,y) => y * (cols + 1) + x;
  const xy = id => [id % (cols+1), Math.floor(id / (cols+1))];
  const edge = (a,b) => a < b ? a+'-'+b : b+'-'+a;
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  const edges = path => path.slice(1).map((b,i) => edge(path[i],b));
  function diagram(spec) {
    const target = spec.points.map(([x,y]) => vertex(x,y));
    const targetEdges = new Set(edges(target));
    const mesh = [];
    for (let y=0; y<rows; y++) for(let x=0; x<cols; x++) {
      const a=vertex(x,y), b=vertex(x+1,y), c=vertex(x,y+1), d=vertex(x+1,y+1);
      const falls = targetEdges.has(edge(a,d)) || (!targetEdges.has(edge(b,c)) && (x+y)%2 === 0);
      for (const corners of falls ? [[a,b,d],[a,d,c]] : [[a,b,c],[b,d,c]]) {
        mesh.push({id:mesh.length, corners, edges:edges([...corners,corners[0]])});
      }
    }
    const locked = spec.anchors.map(([x,y])=>vertex(x,y));
    const crossings = spec.crossings.map(({at,over}) => {
      const node=vertex(...at);
      const ports = target.flatMap((v,i)=>v===node ? [[target[i-1],target[i+1]]] : []);
      return {node,ports,over};
    });
    const level={...spec,target,mesh,locked,crossings,meshEdges:new Set(mesh.flatMap(f=>f.edges))};
    level.goal={path:target, over:crossings.map(c=>c.over)};
    validate(level,level.goal);
    return level;
  }
  function validate(level,state) {
    if (!state || !Array.isArray(state.path)) throw Error('缺少绳的有序路径');
    const {path,over}=state;
    if (path.length<4 || path[0]!==level.target[0] || path.at(-1)!==path[0]) throw Error('绳口未闭合在缝合钉');
    const line=edges(path);
    if (line.some(e=>!level.meshEdges.has(e)) || new Set(line).size!==line.length) throw Error('出现非板边或重合绳段');
    const interior=path.slice(0,-1);
    const cross=new Set(level.crossings.map(c=>c.node));
    for(const v of new Set(interior)) {
      if(interior.filter(w=>v===w).length!==(cross.has(v)?2:1)) throw Object.assign(new Error('绳股接触或相交'),{kind:cross.has(v)?'crossing':'occupied',node:v});
    }
    if (!same(path.filter(v=>level.locked.includes(v)), level.target.filter(v=>level.locked.includes(v)))) throw Error('固定钉次序变化');
    if (!same(over,level.crossings.map(c=>c.over))) throw Error('交叉上下股已改变');
    for(const c of level.crossings) {
      const visits=path.flatMap((v,i)=>v===c.node ? [[path[i-1],path[i+1]]] : []);
      if(!same(visits,c.ports)) throw Object.assign(new Error('交叉处的进出方向改变'),{kind:'crossing',node:c.node});
    }
    return true;
  }
  function move(level,state,id) {
    const no=(kind,reason,node=null,strands=[])=>({ok:false,reason,obstacle:{kind,face:id,node,strands}});
    if (!Number.isInteger(id) || !level.mesh[id]) return no('outside','没有这个三角片');
    const f=level.mesh[id], path=state.path, hits=[];
    for(let i=0;i<path.length-1;i++) if(f.edges.includes(edge(path[i],path[i+1]))) hits.push(i);
    const touching=node=>path.slice(1).flatMap((b,i)=>b===node||path[i]===node?[[path[i],b]]:[]);
    if (!hits.length) return no('empty','这片没有贴着绳段');
    const arcs=hits.map(i=>path.slice(i,i+2));
    if (level.pegs.includes(id)) return no('peg','片内有障碍钉，绳段无法扫过',null,arcs);
    const pos=hits[0];
    let old, fresh;
    if(hits.length===1) {
      old=path.slice(pos,pos+2);
      const via=f.corners.find(v=>!old.includes(v));
      if (path.includes(via)) return no('occupied','第三个角已有绳股，拨动会碰绳',via,touching(via));
      fresh=[old[0],via,old[1]];
    } else if(hits.length===2 && hits[1]===pos+1) {
      old=path.slice(pos,pos+3);
      if(level.locked.includes(old[1])) return no('anchor','这段已被固定钉压住',old[1],arcs);
      fresh=[old[0],old[2]];
    } else if(hits.length===2 && pos===0 && hits[1]===path.length-2) {
      return no('seam','首尾相接的缝合钉必须留在原处',path[0],arcs);
    } else return no('separate','片内绳段并非可替换的一段连续弧',null,arcs);
    const next={path:[...path.slice(0,pos),...fresh,...path.slice(pos+old.length)],over:state.over.slice()};
    try { validate(level,next); } catch(e) { return no(e.kind||'invariant',e.message,e.node??null,e.node===undefined?arcs:touching(e.node)); }
    return {ok:true,state:next,witness:{face:id,removed:old,added:fresh}};
  }
  function start(level) {
    let state=level.goal;
    for(const id of level.scramble) {
      const m=move(level,state,id);
      if(!m.ok) throw Error(level.id+' 打乱失败 '+id+' '+m.reason);
      state=m.state;
    }
    return state;
  }
  function cert(level,actions) {
    let state=start(level);
    const initial=state;
    const steps=actions.map(id=>{
      const r=move(level,state,id);
      if(!r.ok) throw Error(r.reason);
      state=r.state;
      return r.witness;
    });
    return {format:'rope-certificate/1',plate:level.id,initial,steps,final:state,restored:same(state,level.goal)};
  }
  function verify(level,c) {
    if(!c || c.format!=='rope-certificate/1' || c.plate!==level.id || !Array.isArray(c.steps)) throw Error('证书格式或题号不符');
    const rebuilt=cert(level,c.steps.map(s=>s.face));
    for(const key of ['initial','steps','final','restored']) if(!same(rebuilt[key],c[key])) throw Error('证书校验失败 '+key);
    return rebuilt;
  }
  return {cols,rows,vertex,xy,edge,edges,same,diagram,validate,move,start,cert,verify};
});
