"use strict";
const QuiltEngine = (() => {
  const edgeNames = ["Meadow", "Water", "Track"];
  const motifs = ["reed", "grove", "croft", "field"];
  const names = ["Reed bed", "Alder grove", "Field station", "East bend", "South bend", "West bend", "North bend", "Crosscurrent", "Long reach", "Forked rill", "Cart track", "Footbridge"];
  const codes = ["0000","0000","0000","1100","0110","0011","1001","0101","1010","1101","0202","1212"];
  const landscapes = ["reed","grove","croft","grove","field","reed","croft","field","reed","grove","field","croft"];
  function sample() {
    return {format:"edge-quilt",version:1,title:"Fenland study",width:9,height:6,seed:"fen-1847",
      tiles:names.map((name,i)=>({id:"t"+(i+1),name,edges:[...codes[i]].map(Number),motif:landscapes[i]})),pins:{}};
  }
  function validate(p) {
    const fail = msg => { throw new Error(msg); };
    if (!p || p.format!=="edge-quilt" || p.version!==1) fail("Choose an Edge Quilt version 1 project.");
    if (typeof p.title!=="string" || !p.title.trim() || p.title.length>64) fail("A map title must be 1–64 characters.");
    if (typeof p.seed!=="string" || !p.seed.length || p.seed.length>64) fail("The seed must be 1–64 characters.");
    if (![p.width,p.height].every(x=>Number.isInteger(x) && x>=2 && x<=18)) fail("Grid dimensions must be 2–18.");
    if (!Array.isArray(p.tiles) || !p.tiles.length || p.tiles.length>24) fail("Use 1–24 tile entries.");
    const ids = new Set();
    for (const t of p.tiles) {
      if (!t || typeof t.id!=="string" || !/^[A-Za-z0-9_-]{1,32}$/.test(t.id) || ids.has(t.id)) fail("Tile IDs must be distinct identifiers.");
      ids.add(t.id);
      if (typeof t.name!=="string" || !t.name.trim() || t.name.length>40) fail("Tile names must be 1–40 characters.");
      if (!motifs.includes(t.motif) || !Array.isArray(t.edges) || t.edges.length!==4 || !t.edges.every(e=>Number.isInteger(e)&& e>=0 && e<edgeNames.length)) fail("A tile needs four valid edges and a known illustration.");
    }
    if (!p.pins || typeof p.pins!=="object" || Array.isArray(p.pins)) fail("The pin list is missing.");
    for (const [k,id] of Object.entries(p.pins)) {
      if (!/^(0|[1-9][0-9]*)$/.test(k) || Number(k)>=p.width*p.height || !ids.has(id)) fail("A pin points outside the sheet or to an unknown tile.");
    }
    return {format:"edge-quilt",version:1,title:p.title,width:p.width,height:p.height,seed:p.seed,tiles:p.tiles.map(t=>({id:t.id,name:t.name,edges:[...t.edges],motif:t.motif})),pins:{...p.pins}};
  }
  // This function is self-contained so the same exact engine runs in a local-file Web Worker and in Node.
  function solve(p,limit=30000) {
    const {tiles,width,height,seed,pins}=p;
    const total=width*height, all=(1<<tiles.length)-1;
    const domains=new Uint32Array(total).fill(all);
    const stats={decisions:0,backtracks:0,reductions:0};
    let hash=2166136261;
    for (let i=0;i<seed.length;i++) hash=Math.imul(hash^seed.charCodeAt(i),16777619);
    function random() {
      hash=(hash+0x6d2b79f5)>>>0;
      let x=Math.imul(hash^(hash>>>15),hash|1);
      x^=x+Math.imul(x^(x>>>7),x|61);
      return ((x^(x>>>14))>>>0)/4294967296;
    }
    const bitIndex=b=>31-Math.clz32(b);
    function bits(mask) {
      const out=[];
      while(mask){const bit=mask&-mask;out.push(bit);mask^=bit;}
      return out;
    }
    const support=tiles.map(t=>t.edges.map((code,d)=>tiles.reduce((mask,c,i)=>
      c.edges[(d+2)%4]===code ? mask|(1<<i) : mask,0)));
    const adjacent=Array.from({length:total},(_,i)=>[
      i>=width?i-width:-1,(i+1)%width?i+1:-1,i+width<total?i+width:-1,i%width?i-1:-1]);
    for(const [index,id] of Object.entries(pins)) domains[index]=1<<tiles.findIndex(t=>t.id===id);
    const trail=[];
    let witness=null, limited=false;
    function set(i,value){trail.push([i,domains[i]]);domains[i]=value;}
    function restore(mark){while(trail.length>mark){const [i,m]=trail.pop();domains[i]=m;}}
    function propagate(queue){
      const present=new Set(queue);
      for(let head=0;head<queue.length;head++){
        const cell=queue[head];present.delete(cell);
        const options=bits(domains[cell]);
        for(let d=0;d<4;d++){
          const n=adjacent[cell][d];
          if(n<0)continue;
          let allowed=0;
          for(const bit of options) allowed|=support[bitIndex(bit)][d];
          const narrowed=domains[n]&allowed;
          if(narrowed===domains[n])continue;
          if(!narrowed){
            const labels=(opts,dir)=>[...new Set(opts.map(b=>tiles[bitIndex(b)].edges[dir]))];
            witness={from:cell,to:n,direction:d,fromEdges:labels(options,d),toEdges:labels(bits(domains[n]),(d+2)%4)};
            return false;
          }
          set(n,narrowed);stats.reductions++;
          if(!present.has(n)){present.add(n);queue.push(n);}
        }
      }
      return true;
    }
    function search(){
      let min=Infinity,cell=-1,ties=0;
      for(let i=0;i<total;i++){
        if(!(domains[i]&(domains[i]-1)))continue;
        const count=bits(domains[i]).length;
        if(count<min){cell=i;min=count;ties=1;}
        else if(count===min && random()<1/++ties)cell=i;
      }
      if(cell<0)return true;
      const choices=bits(domains[cell]);
      for(let i=choices.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[choices[i],choices[j]]=[choices[j],choices[i]];}
      for(const choice of choices){
        if(stats.decisions>=limit){limited=true;return false;}
        stats.decisions++;
        const mark=trail.length;set(cell,choice);
        if(propagate([cell]) && search())return true;
        restore(mark);
        if(limited)return false;
        stats.backtracks++;
      }
      return false;
    }
    const valid=propagate(Array.from({length:total},(_,i)=>i)) && search();
    return {status:valid?"solved":limited?"limit":"conflict",map:valid?Array.from(domains,b=>tiles[bitIndex(b)].id):null,witness:valid||limited?null:witness,stats};
  }
  function placementAt(p,cell) {
    const {width,height,tiles,pins}=p, x=cell%width, y=Math.floor(cell/width);
    const neighbors=[y>0?cell-width:-1,x<width-1?cell+1:-1,y<height-1?cell+width:-1,x>0?cell-1:-1];
    const seams=[];
    neighbors.forEach((neighbor,direction)=>{
      const fixed=tiles.find(t=>t.id===pins[neighbor]);
      if(fixed)seams.push({direction,neighbor,edge:fixed.edges[(direction+2)%4]});
    });
    const choices=tiles.filter(t=>seams.every(s=>t.edges[s.direction]===s.edge)).map(t=>t.id);
    return {seams,choices};
  }
  return {edgeNames,motifs,sample,validate,solve,placementAt};
})();
if(typeof module!=="undefined")module.exports=QuiltEngine;
