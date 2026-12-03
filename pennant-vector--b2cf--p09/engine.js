(function(root){
  const moves=[];
  for(let ay=-1;ay<=1;ay++) for(let ax=-1;ax<=1;ax++) moves.push([ax,ay]);
  const initial=t=>({x:t.start[0],y:t.start[1],vx:0,vy:0,stage:0,lock:"",status:"racing",turn:0});
  const key=s=>[s.x,s.y,s.vx,s.vy,s.stage,s.lock].join(",");
  const compare=(a,b)=>a.n*b.d-b.n*a.d;
  const validAction=a=>Array.isArray(a)&&a.length===2&&a.every(q=>Number.isInteger(q)&&Math.abs(q)<=1);
  function lineEvent(s,v,line,isWall) {
    const xAxis=line.axis==="x", p=xAxis?s.x:s.y, z=xAxis?s.y:s.x;
    const u=xAxis?v[0]:v[1], w=xAxis?v[1]:v[0];
    if(!u){
      if(!isWall || p!==line.at) return null;
      if(z>=line.lo && z<=line.hi) return {n:0,d:1};
      if(!w) return null;
      const edge=w>0?line.lo:line.hi, d=2*Math.abs(w), n=2*(edge-z)*Math.sign(w);
      return n>=0&&n<=d ? {n,d}:null;
    }
    let n=2*(line.at-p)*Math.sign(u), d=2*Math.abs(u);
    if(n<0||n>d||(!isWall && (!n || Math.sign(u)!==line.dir))) return null;
    const at=z*d+w*n;
    if(isWall ? at<line.lo*d||at>line.hi*d : at<=line.lo*d||at>=line.hi*d) return null;
    return {n,d};
  }
  const bindings = new WeakMap();
  function boundaries(t){
    if(!bindings.has(t)) bindings.set(t,t.polygon.map(([x,y],i)=>{
      const [x2,y2]=t.polygon[(i+1)%t.polygon.length];
      return x===x2?{axis:"x",at:x,lo:Math.min(y,y2),hi:Math.max(y,y2)}:{axis:"y",at:y,lo:Math.min(x,x2),hi:Math.max(x,x2)};
    }));
    return bindings.get(t);
  }
  function step(t,s,a) {
    if(s.status!=="racing") throw Error("本场已结束");
    if(!validAction(a)) throw Error("加速度须为 −1、0 或 1");
    if((s.lock==="X"&&a[0])||(s.lock==="Y"&&a[1])) throw Error("风旗锁住 "+s.lock+" 轴");
    const v=[s.vx+a[0],s.vy+a[1]], events=[];
    for(const w of boundaries(t)){const at=lineEvent(s,v,w,true); if(at) events.push({...at,wall:true});}
    for(let stage=s.stage;stage<t.stages.length;stage++){
      for(const g of t.stages[stage]){const at=lineEvent(s,v,g,false); if(at) events.push({...at,stage,g});}
    }
    events.sort((a,b)=>compare(a,b)||Number(!!b.wall)-Number(!!a.wall)||a.stage-b.stage);
    const next={x:s.x+v[0],y:s.y+v[1],vx:v[0],vy:v[1],lock:"",turn:s.turn+1,status:"racing",stage:s.stage};
    const gates=[]; let impact=null;
    for(const e of events){
      if(e.wall){next.status="crashed";impact=e;break;}
      if(e.stage!==next.stage) continue;
      gates.push({stage:e.stage+1,lock:e.g.lock,n:e.n,d:e.d});
      next.stage++; next.lock=e.g.lock;
      if(next.stage===t.stages.length){next.status="finished";impact=e;break;}
    }
    if(impact){next.x=s.x+v[0]*impact.n/impact.d;next.y=s.y+v[1]*impact.n/impact.d;}
    return {state:next,gates};
  }
  function replay(courses,rec){
    if(!rec || rec.format!=="pennant/1" || !Array.isArray(rec.actions) || rec.actions.length>4096) throw Error("无法识别回放格式或操作数量");
    const t=courses.find(course=>course.id===rec.course);
    if(!t) throw Error("未知赛道");
    const frames=[{state:initial(t),gates:[]}];
    for(const a of rec.actions) frames.push(step(t,frames[frames.length-1].state,a));
    return {t,frames};
  }
  function solve(t,start=initial(t)){
    if(start.status==="finished") return {actions:[],layers:[]};
    if(start.status!=="racing") return null;
    const seen=new Set([key(start)]), nodes=[{s:start,p:-1,a:null}];
    const layers=[]; let head=0;
    while(head<nodes.length){
      const end=nodes.length; layers.push(end-head);
      while(head<end){
        const parent=head++,s=nodes[parent].s;
        for(const a of moves){
          if(s.lock==="X"&&a[0]||s.lock==="Y"&&a[1]) continue;
          const n=step(t,s,a).state;
          if(n.status==="finished"){
            const actions=[a];let i=parent;
            while(nodes[i].p>=0){actions.push(nodes[i].a);i=nodes[i].p;}
            return {actions:actions.reverse(),layers};
          }
          if(n.status==="racing"&&!seen.has(key(n))){seen.add(key(n));nodes.push({s:n,p:parent,a});}
        }
      }
    }
    return null;
  }
  const api={initial,key,moves,validAction,lineEvent,step,replay,solve};
  if(typeof module!=="undefined") module.exports=api;else root.Rally=api;
})(globalThis);
