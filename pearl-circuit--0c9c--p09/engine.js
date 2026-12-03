/* Each cell mask uses N/E/S/W = 1/2/4/8. A domain is a set of masks. */
(function (root) {
  'use strict';
  const dirs=[1,2,4,8], opposite=[4,8,1,2], straight=[5,10], corners=[3,6,9,12];
  const shapes=[0,...straight,...corners];
  const sets=Array.from({length:16},(_,i)=>1<<i);
  const withSide=dirs.map(d=>shapes.reduce((s,m)=>m&d?s|sets[m]:s,0));
  const withCorner=corners.reduce((s,m)=>s|sets[m],0);
  function model(n,clues){
    const count=n*n, neighbors=[], edges=[], patterns=[];
    const base=Array.from({length:count},(_,v)=>{
      const r=Math.floor(v/n), c=v%n;
      const ns=[r?v-n:-1,c<n-1?v+1:-1,r<n-1?v+n:-1,c?v-1:-1];
      neighbors.push(ns);
      if(ns[1]>=0) edges.push([v,ns[1],1]);
      if(ns[2]>=0) edges.push([v,ns[2],2]);
      const border=dirs.reduce((a,d,i)=>ns[i]<0?a|d:a,0);
      let pool=clues[v]==='B'?corners:clues[v]==='W'?straight:shapes;
      return pool.reduce((s,m)=>m&border?s:s|sets[m],0);
    });
    for(let v=0;v<count;v++){
      if(!clues[v]||clues[v]==='.') continue;
      const type=clues[v], options=[], involved=[v,...neighbors[v].filter(x=>x>=0)];
      for(const m of type==='B'?corners:straight){
        const sides=dirs.map((d,i)=>m&d?i:-1).filter(i=>i>=0);
        if(sides.some(i=>neighbors[v][i]<0)) continue;
        const make=(restrictions)=>options.push(involved.map(node=>restrictions.get(node)??65535));
        if(type==='B'){
          const map=new Map([[v,sets[m]]]);
          for(const i of sides) map.set(neighbors[v][i],sets[i%2?10:5]);
          make(map);
        } else for(const i of sides) make(new Map([[v,sets[m]],[neighbors[v][i],withCorner]]));
      }
      patterns.push({involved,options});
    }
    return {n,count,clues,neighbors,edges,patterns,base};
  }
  function propagate(g,domains){
    for(let changed=true;changed;){
      changed=false;
      for(const [a,b,i] of g.edges){
        const am=withSide[i], bm=withSide[(i+2)%4], A=domains[a],B=domains[b];
        const na=A&((B&bm?am:0)|(B&~bm?~am:0));
        const nb=B&((A&am?bm:0)|(A&~am?~bm:0));
        if(!na||!nb) return false;
        if(na!==A||nb!==B){domains[a]=na;domains[b]=nb;changed=true;}
      }
      for(const {involved,options} of g.patterns){
        const valid=options.filter(o=>o.every((s,i)=>s&domains[involved[i]]));
        if(!valid.length)return false;
        for(let k=0;k<involved.length;k++){
          const v=involved[k], before=domains[v];
          domains[v]&=valid.reduce((s,o)=>s|o[k],0);
          if(!domains[v])return false;
          if(domains[v]!==before)changed=true;
        }
      }
    }
    return true;
  }
  function connected(g,masks){
    const start=masks.findIndex(m=>m);
    if(start<0)return false;
    const seen=new Set([start]), stack=[start];
    while(stack.length){
      const a=stack.pop();
      g.neighbors[a].forEach((b,i)=>{
        if(masks[a]&dirs[i]&&!seen.has(b)){seen.add(b);stack.push(b);}
      });
    }
    return seen.size===masks.filter(Boolean).length;
  }
  function solve(g,limit=2){
    const solutions=[];let branches=0;
    function visit(domain){
      if(!propagate(g,domain))return;
      let cell=-1,smallest=8;
      for(let v=0;v<domain.length;v++){
        const size=shapes.filter(m=>sets[m]&domain[v]).length;
        if(size>1&&size<smallest){smallest=size;cell=v;}
      }
      if(cell<0){
        const m=domain.map(d=>Math.log2(d));
        if(connected(g,m))solutions.push(m);
        return;
      }
      branches++;
      for(const m of shapes)if(sets[m]&domain[cell]){
        const copy=domain.slice();copy[cell]=sets[m];visit(copy);
        if(solutions.length>=limit)return;
      }
    }
    visit(g.base.slice());
    return {solutions,branches};
  }
  function masksFor(g,marks){
    const m=Array(g.count).fill(0);
    g.edges.forEach(([a,b,i],k)=>{if(marks[k]===1){m[a]|=dirs[i];m[b]|=opposite[i];}});
    return m;
  }
  function sealedPart(g,masks){
    const active=masks.filter(Boolean).length,seen=new Set();
    for(let start=0;start<g.count;start++){
      if(!masks[start]||seen.has(start))continue;
      const members=[], stack=[start];seen.add(start);
      while(stack.length){
        const a=stack.pop();members.push(a);
        g.neighbors[a].forEach((b,i)=>{
          if(masks[a]&dirs[i]&&!seen.has(b)){seen.add(b);stack.push(b);}
        });
      }
      if(!members.every(a=>shapes.includes(masks[a])))continue;
      const pearls=members.filter(a=>g.clues[a]!=='.').length;
      if(members.length<active||pearls<g.patterns.length)return start;
    }
    return -1;
  }
  // The coach reasons about marks and neighboring rules without searching for a solution.
  function coach(g,marks,state,previous=-1){
    const d=g.base.slice();
    g.edges.forEach(([a,b,i],k)=>{
      if(!marks[k])return;
      for(const [v,side] of [[a,i],[b,(i+2)%4]]){
        d[v]&=marks[k]===1?withSide[side]:~withSide[side];
      }
    });
    const empty=d.indexOf(0);
    if(empty>=0)return {v:empty,text:'These lines and X marks leave no legal shape here. Recheck its incident edges.'};
    const candidates=[];
    for(const {involved,options} of g.patterns){
      const v=involved[0];
      if(state.pearls.includes(v))continue;
      const possible=new Set();
      for(const option of options){
        const center=Math.log2(option[0]);
        const works=involved.every((u,k)=>{
          if(k===0)return !!(d[u]&option[k]);
          const direction=g.neighbors[v].indexOf(u);
          const matchingPort=withSide[(direction+2)%4];
          return !!(d[u]&option[k]&(center&dirs[direction]?matchingPort:~matchingPort));
        });
        if(works)possible.add(center);
      }
      if(!possible.size)return {v,text:'No route through this pearl fits its neighbors. Recheck the nearby lines and X marks.'};
      const count=possible.size;
      const text=g.clues[v]==='B'?
        count===1?'Only one bend leaves both arms room to extend through the next dot. Which is it?':'Try each possible bend. Can both arms keep going for a second edge?':
        count===1?'Only one straight axis still fits. Which adjacent dot can turn?':'Compare the two straight axes. Each needs a turn just before or after the pearl.';
      candidates.push({v,count,text});
    }
    candidates.sort((a,b)=>a.count-b.count||a.v-b.v);
    if(!candidates.length)return {v:-1,text:'Trace the open ends. Which pair can meet without sealing off another path?'};
    const next=(candidates.findIndex(c=>c.v===previous)+1)%candidates.length;
    return candidates[next];
  }
  function inspect(g,marks){
    const m=masksFor(g,marks), problems=[], pearls=[];
    for(let v=0;v<g.count;v++){
      const sides=dirs.map((d,i)=>m[v]&d?i:-1).filter(i=>i>=0);
      const n=sides.map(i=>m[g.neighbors[v][i]]);
      const type=g.clues[v];
      if(sides.length>2){problems.push([v,'branch']);continue;}
      if(type==='.'||!type)continue;
      if(sides.length!==2)continue;
      if(type==='B'&&!corners.includes(m[v]) || type==='W'&&!straight.includes(m[v])){
        problems.push([v,type==='B'?'black-turn':'white-straight']);continue;
      }
      if(type==='B'){
        if(n.some(x=>corners.includes(x))){problems.push([v,'black-neighbors']);continue;}
        if(n.every(x=>straight.includes(x)))pearls.push(v);
      }else{
        if(n.every(x=>straight.includes(x))){problems.push([v,'white-neighbors']);continue;}
        if(n.some(x=>corners.includes(x)))pearls.push(v);
      }
    }
    const closed=m.some(Boolean)&&m.every(x=>shapes.includes(x));
    const total=g.patterns.length;
    const solved=!problems.length&&pearls.length===total&&closed&&connected(g,m);
    return {m,pearls,problems,closed,solved,total,sealed:solved?-1:sealedPart(g,m)};
  }
  const API={model,propagate,solve,connected,masksFor,inspect,coach,dirs,opposite,shapes,withSide};
  if(typeof module!=='undefined')module.exports=API;
  else root.PearlEngine=API;
})(globalThis);
