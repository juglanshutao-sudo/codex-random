/* A turn reads one immutable position. The browser and certificate checker share these rules. */
const Statutes = (() => {
  const directions = {U:[0,-1], D:[0,1], L:[-1,0], R:[1,0]};
  function compile(spec) {
    const width=spec.map[0].length, height=spec.map.length, tiles=spec.map.join("");
    if (spec.map.some(row=>row.length!==width)) throw Error("地图宽度不一");
    if (tiles.split("@").length!==2 || tiles.split(">").length!==2) throw Error("地图需要一位印官和一个出口");
    const eyes=[...tiles].flatMap((tile,i)=>tile==="*" ? [i] : []);
    return {...spec,width,height,tiles,eyes,exit:tiles.indexOf(">")};
  }
  function initial(b) {
    return {actor:b.tiles.indexOf("@"), bars:b.laws.map(l=>l.at[0]+b.width*l.at[1]), sealed:0};
  }
  function shift(b,p,dx,dy) {
    const x=p%b.width+dx,y=Math.floor(p/b.width)+dy;
    return x<0 || y<0 || x>=b.width || y>=b.height ? -1 : y*b.width+x;
  }
  function cells(b,s,i) {
    if(s.bars[i]<0) return [];
    const vertical=b.laws[i].vertical;
    return [0,1,2].map(n=>shift(b,s.bars[i],vertical?0:n,vertical?n:0));
  }
  const sealed=(s,i)=>!!(s.sealed & (1<<i));
  function owner(b,s,p) { return s.bars.findIndex((_,i)=>cells(b,s,i).includes(p)); }
  function rubble(b,s,p) { const i=owner(b,s,p); return i>=0 && sealed(s,i); }
  function coord(b,p) {return String.fromCharCode(65+p%b.width)+(Math.floor(p/b.width)+1);}
  function eyeCount(b,s) {return b.eyes.filter(p=>rubble(b,s,p)).length;}
  function won(b,s) {return s.actor===b.exit && eyeCount(b,s)===b.eyes.length;}
  function gateClosed(b,s,p) {
    const i="ab".indexOf(b.tiles[p]); return i>=0 && !sealed(s,i);
  }
  function preview(b,s,i) {
    if (!b.laws[i] || sealed(s,i)) return "此法已归档";
    const footprint=cells(b,s,i);
    if (!Object.values(directions).some(([dx,dy])=>{
      const p=shift(b,s.actor,dx,dy);
      return p>=0 && footprint.includes(p);
    })) return "请先走到法条的相邻格";
    if (cells(b,s,i).some(p=>b.tiles[p]==="+")) return "法条覆住护碑，须先移开";
    return "";
  }
  function turn(b,s,action,deposit=true) {
    const fail=reason=>({state:s,reason});
    if(won(b,s)) return fail("本局已通关");
    if (/^S[0-1]$/.test(action)) {
      const i=Number(action.slice(1)),reason=preview(b,s,i);
      if (reason) return fail(reason);
      const bars=s.bars.slice(); if(!deposit) bars[i]=-1;
      return {state:{actor:s.actor,bars,sealed:s.sealed | (1<<i)},reason:""};
    }
    if (!directions[action]) return fail("未知动作");
    const [dx,dy]=directions[action], next=shift(b,s.actor,dx,dy);
    if (next<0 || b.tiles[next]==="#") return fail("前方是界石");
    if (gateClosed(b,s,next)) return fail("门禁生效，先废止对应法条");
    const bar=owner(b,s,next);
    let bars=s.bars;
    if (bar!==-1) {
      if(sealed(s,bar)) return fail("这是已凝成的墙");
      const after=cells(b,s,bar).map(p=>shift(b,p,dx,dy));
      if (after.some(p=>p<0 || "#ab>".includes(b.tiles[p]) || (owner(b,s,p)>=0 && owner(b,s,p)!==bar))) return fail("法条须整条平移，前方空间不足");
      bars=bars.slice(); bars[bar]=after[0];
    }
    if(next===b.exit && eyeCount(b,s)<b.eyes.length) return fail("尚有镇眼未承墙");
    return {state:{actor:next,bars,sealed:s.sealed},reason:""};
  }
  function solve(b,start=initial(b),deposit=true) {
    const actions=[...Object.keys(directions),...b.laws.map((_,i)=>"S"+i)];
    const queue=[{s:start,parent:-1,a:""}],key=s=>[s.actor,...s.bars,s.sealed].join(",");
    const seen=new Set([key(start)]);
    for(let j=0;j<queue.length;j++){
      const rec=queue[j];
      if(won(b,rec.s)){
        const path=[];for(let t=j;queue[t].parent>=0;t=queue[t].parent) path.push(queue[t].a);
        return {path:path.reverse(),visited:j+1};
      }
      for(const a of actions){
        const result=turn(b,rec.s,a,deposit);
        if(result.reason) continue;
        const k=key(result.state);
        if(!seen.has(k)){seen.add(k);queue.push({s:result.state,parent:j,a});}
      }
    }
    return {path:null,visited:queue.length};
  }
  return {compile,initial,shift,cells,owner,rubble,sealed,coord,eyeCount,won,gateClosed,preview,turn,solve};
})();
if(typeof module!=="undefined") module.exports=Statutes;
