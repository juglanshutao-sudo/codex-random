/* Both browser and Node use metres, seconds and straight, constant-speed segments. */
const Folio = (() => {
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  function validate(book){
    function demand(ok,msg){if(!ok)throw Error(msg)}
    function label(v,scope){demand(typeof v==='string'&&v.trim().length>0&&v.length<=72,scope+'需为 1–72 字的名称')}
    function range(v,lo,hi,scope){demand(Number.isFinite(v)&&v>=lo&&v<=hi,scope+'需在 '+lo+' 至 '+hi+' 内')}
    function unique(list,scope){
      const names=new Set();
      for(const item of list){demand(item&&typeof item==='object',scope+'记录无效');label(item.name,scope);const key=item.name.trim();demand(!names.has(key),scope+'重名：'+key);names.add(key)}
    }
    demand(book&&book.format==='blocking-folio/1','文件格式应为 blocking-folio/1');label(book.title,'剧名');
    demand(Array.isArray(book.scenes)&&book.scenes.length>=1&&book.scenes.length<=20,'每册应有 1–20 场');unique(book.scenes,'场次');
    for(const s of book.scenes){
      range(s.width,2,40,'舞台宽度');range(s.depth,2,40,'舞台深度');
      demand(Array.isArray(s.actors)&&s.actors.length<=18,'每场最多 18 位演员');
      demand(Array.isArray(s.sets)&&s.sets.length<=24,'每场最多 24 件布景');unique(s.actors,'演员');unique(s.sets,'布景');
      let total=0;
      for(const a of s.actors){
        range(a.radius,.05,2,a.name+' 半径');
        demand(Array.isArray(a.marks)&&a.marks.length>=1&&a.marks.length<=128,a.name+' 应有 1–128 个定点');
        total+=a.marks.length;
        let last=-1;
        for(const k of a.marks){
          demand(k&&typeof k==='object',a.name+' 定点无效');range(k.t,0,3600,'秒数');demand(k.t>last,a.name+' 定点秒数须严格递增');last=k.t;
          range(k.x,0,s.width,'横坐标');range(k.y,0,s.depth,'纵坐标');demand(typeof k.cue==='string'&&k.cue.length<=240,'对白提示最多 240 字');
        }
      }
      demand(total<=512,'每场最多 512 个定点');
      for(const r of s.sets){
        range(r.x,0,s.width,'布景横坐标');range(r.y,0,s.depth,'布景纵坐标');
        range(r.w,.05,s.width-r.x+1e-9,'布景宽度');range(r.h,.05,s.depth-r.y+1e-9,'布景深度');
      }
    }
    return book;
  }
  function at(actor,t){
    const marks=actor.marks;
    let lo=0,hi=marks.length;
    while(lo<hi){const mid=(lo+hi)>>1;if(marks[mid].t<t)lo=mid+1;else hi=mid}
    const end=marks[Math.min(lo,marks.length-1)], start=marks[Math.max(0,lo-1)];
    const f=end.t===start.t?0:clamp((t-start.t)/(end.t-start.t),0,1);
    return {x:start.x+(end.x-start.x)*f,y:start.y+(end.y-start.y)*f};
  }
  function duration(s){return Math.max(0,...s.actors.map(a=>a.marks.at(-1).t))}
  const difference=(p,q)=>({x:p.x-q.x,y:p.y-q.y});
  const mix=(p,q,f)=>({x:p.x+(q.x-p.x)*f,y:p.y+(q.y-p.y)*f});
  function pieces(cuts,visit){
    const sorted=[...new Set(cuts)].sort((a,b)=>a-b);
    if(sorted.length===1)visit(sorted[0],sorted[0]);
    for(let i=1;i<sorted.length;i++)visit(sorted[i-1],sorted[i]);
  }
  // On one linear piece, solve |p + u(q-p)|² < r² using its closest point.
  function overlap(t0,t1,p,q,radius){
    const v=difference(q,p),speed2=v.x*v.x+v.y*v.y;
    const center=speed2?-(p.x*v.x+p.y*v.y)/speed2:0;
    const where=clamp(center,0,1),nearest=mix(p,q,where),dist=Math.hypot(nearest.x,nearest.y);
    if(dist>=radius-1e-10)return null;
    let enter=0,exit=1;
    if(speed2){
      const perp=Math.abs(p.x*v.y-p.y*v.x)/Math.sqrt(speed2);
      const half=Math.sqrt(Math.max(0,(radius-perp)*(radius+perp))/speed2);
      enter=clamp(center-half,0,1);exit=clamp(center+half,0,1);
    }
    const time=u=>t0+(t1-t0)*u;
    return {start:time(enter),end:time(exit),time:time(where),dist};
  }
  function rectResidual(p,r){
    return {x:p.x-clamp(p.x,r.x,r.x+r.w),y:p.y-clamp(p.y,r.y,r.y+r.h)};
  }
  function analyze(scene){
    const end=duration(scene),hits=[];
    function pair(actor,other,type,i,j){
      const events=[],radius=actor.radius+(type==='actor'?other.radius:0);
      function collect(t0,t1,from,to){
        const hit=overlap(t0,t1,from,to,radius);
        if(!hit)return;
        const prev=events.at(-1);
        if(prev&&hit.start<=prev.end+1e-9){
          prev.end=Math.max(prev.end,hit.end);
          if(hit.dist<prev.dist){prev.dist=hit.dist;prev.time=hit.time}
        }else events.push(hit);
      }
      const cuts=[0,end,...actor.marks.map(k=>k.t)];
      if(type==='actor')cuts.push(...other.marks.map(k=>k.t));
      pieces(cuts,(t0,t1)=>{
        const a=at(actor,t0),b=at(actor,t1);
        if(type==='actor'){
          collect(t0,t1,difference(a,at(other,t0)),difference(b,at(other,t1)));return;
        }
        const splits=[0,1];
        for(const [axis,min,max] of [['x',other.x,other.x+other.w],['y',other.y,other.y+other.h]]){
          if(b[axis]===a[axis])continue;
          for(const edge of [min,max]){const u=(edge-a[axis])/(b[axis]-a[axis]);if(u>0&&u<1)splits.push(u)}
        }
        pieces(splits,(lo,hi)=>collect(t0+(t1-t0)*lo,t0+(t1-t0)*hi,rectResidual(mix(a,b,lo),other),rectResidual(mix(a,b,hi),other)));
      });
      for(const event of events)hits.push({...event,point:at(actor,event.time),radius,type,i,j});
    }
    scene.actors.forEach((a,i)=>{
      scene.actors.slice(i+1).forEach((b,k)=>pair(a,b,'actor',i,i+1+k));
      scene.sets.forEach((r,j)=>pair(a,r,'set',i,j));
    });
    return hits.sort((a,b)=>a.start-b.start||a.time-b.time);
  }
  return {analyze,at,clamp,duration,validate};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=Folio;
