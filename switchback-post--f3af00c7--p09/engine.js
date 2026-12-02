const PostEngine = (() => {
  const moves=[];
  for(let y=-1;y<=1;y++) for(let x=-1;x<=1;x++) moves.push([x,y]);
  const compare=(a,b)=>a[0]*b[1]-b[0]*a[1];
  function roadInterval(p,q,r){
    let start=[0,1],end=[1,1];
    for(let axis=0;axis<2;axis++){
      const d=q[axis]-p[axis];
      if(d===0){
        if(p[axis]<r[axis]||p[axis]>r[axis+2])return null;
        continue;
      }
      const bounds=[r[axis],r[axis+2]].map(n=>[(n-p[axis])*Math.sign(d),Math.abs(d)]).sort(compare);
      if(compare(bounds[0],start)>0)start=bounds[0];
      if(compare(bounds[1],end)<0)end=bounds[1];
    }
    return compare(start,end)<=0?[start,end]:null;
  }
  function covered(p,q,roads){
    const spans=roads.map(r=>roadInterval(p,q,r)).filter(Boolean).sort((a,b)=>compare(a[0],b[0]));
    let reached=[0,1];
    for(const [s,e] of spans){
      if(compare(s,reached)>0)break;
      if(compare(e,reached)>0)reached=e;
    }
    return compare(reached,[1,1])===0;
  }
  function contacts(p,q,gates){
    const hits=[];
    gates.forEach((g,index)=>{
      const k=g.axis,j=1-k,d=q[k]-p[k];
      if(!d)return;
      // The supplied gates lie on half-grid lines. Scale both coordinates
      // before evaluating the signed intersection against the closed span.
      const den=Math.abs(2*d), num=(2*g.at-2*p[k])*Math.sign(d);
      if(num<=0||num>den)return;
      const cross=p[j]*den+(q[j]-p[j])*num;
      if(cross<g.lo*den||cross>g.hi*den)return;
      hits.push({index,t:[num,den],forward:Math.sign(d)===g.dir});
    });
    return hits.sort((a,b)=>compare(a.t,b.t)||a.index-b.index);
  }
  function initial(c){return {p:[...c.start],v:[0,0],gate:0,status:'running'};}
  function step(c,state,acc){
    if(state.status!=='running')throw new Error('行程已经结束');
    if(!Array.isArray(acc)||acc.length!==2||acc.some(n=>!Number.isInteger(n)||Math.abs(n)>1))throw new Error('每个加速度分量必须为 −1、0 或 1');
    const v=state.v.map((n,k)=>n+acc[k]),p=v.map((n,k)=>n+state.p[k]);
    let gate=state.gate; const events=[];
    if(!covered(state.p,p,c.roads))return {p,v,gate,status:'crash',events:['越界']};
    for(const hit of contacts(state.p,p,c.gates)){
      const n=hit.index+1;
      if(hit.index===gate&&hit.forward){gate++;events.push(gate===c.gates.length?'投递完成':'通过 '+n+' 号门');}
      else if(!hit.forward)events.push(n+' 号门逆向');
      else if(hit.index>gate)events.push(n+' 号门未到顺序');
    }
    return {p,v,gate,status:gate===c.gates.length?'won':'running',events};
  }
  function replay(c,actions){
    if(!Array.isArray(actions))throw Error('指令必须为数组');
    const frames=[initial(c)];
    for(const a of actions)frames.push(step(c,frames.at(-1),a));
    return frames;
  }
  function fromPoints(c,points){
    if(!Array.isArray(points)||!points.length||points.some(p=>!Array.isArray(p)||p.length!==2||p.some(n=>!Number.isSafeInteger(n))))throw Error('坐标必须是整数对');
    if(String(points[0])!==String(c.start))throw Error('第一行须为本站起点 '+c.start.join(','));
    let v=[0,0];
    return points.slice(1).map((p,i)=>{
      const next=p.map((n,k)=>n-points[i][k]);
      const a=next.map((n,k)=>n-v[k]);v=next;return a;
    });
  }
  function solve(c){
    const nodes=[{state:initial(c),parent:-1}],key=s=>[...s.p,...s.v,s.gate].join(',');
    const seen=new Set([key(nodes[0].state)]);
    for(let i=0;i<nodes.length;i++){
      for(const a of moves){
        const s=step(c,nodes[i].state,a);
        if(s.status==='crash')continue;
        if(s.status==='won'){
          const actions=[a];
          for(let j=i;j>0;j=nodes[j].parent)actions.push(nodes[j].a);
          return {actions:actions.reverse(),expanded:i+1};
        }
        const k=key(s);
        if(!seen.has(k)){seen.add(k);nodes.push({state:s,parent:i,a});}
      }
    }
    throw Error('此线路无解');
  }
  return {moves,covered,contacts,initial,step,replay,fromPoints,solve};
})();
if(typeof module!=='undefined')module.exports=PostEngine;
