/* All electrical coordinates are face-up, zero-based [column,row]. */
(function (global) {
  const key = p => p.join(',');
  const label = ([x,y]) => String.fromCharCode(65+y) + String(x+1).padStart(2,'0');
  const pair = p => Array.isArray(p) && p.length===2 && p.every(Number.isInteger);
  const shortText = s => typeof s==='string' && s.trim().length>0 && s.length<=48;
  function validate(p) {
    function require(ok, why) { if (!ok) throw Error(why); }
    require(p && p.format==='stripbook/1' && shortText(p.name),'工程版本或名称无效');
    require(Number.isInteger(p.cols)&&p.cols>=3&&p.cols<=40&&Number.isInteger(p.rows)&&p.rows>=3&&p.rows<=24,'板面应为 3–40 列、3–24 行');
    require(Number.isFinite(p.pitch)&&p.pitch>=1.27&&p.pitch<=3.81,'孔距应为 1.27–3.81 mm');
    const inside = a => pair(a)&&a[0]>=0&&a[0]<p.cols&&a[1]>=0&&a[1]<p.rows;
    for(const k of ['strips','traces','cuts','parts','wires','refs']) require(Array.isArray(p[k]),'缺少字段 '+k);
    require(p.strips.length<=960&&p.traces.length<=960&&p.parts.length<=960&&p.wires.length<=960,'工程超过板面容量');
    const pads=new Set();
    for(const s of p.strips){
      require(Array.isArray(s)&&s.length===3&&inside([s[1],s[0]])&&inside([s[2],s[0]])&&s[1]<=s[2],'铜区坐标无效');
      for(let x=s[1];x<=s[2];x++){const h=key([x,s[0]]);require(!pads.has(h),'铜区重叠');pads.add(h);}
    }
    const available=a=>inside(a)&&pads.has(key(a));
    require(p.refs.length===2&&p.refs.every(available)&&key(p.refs[0])!==key(p.refs[1]),'两处基准必须位于不同铜孔');
    const cut=new Set();
    for(const c of p.cuts){require(available(c)&&!cut.has(key(c)),'切口重复或没有焊盘'); cut.add(key(c));}
    const ids=new Set(), occupied=new Set();
    function id(i){require(shortText(i)&&!ids.has(i),'位号为空、过长或重名');ids.add(i);}
    function terminal(a){require(available(a)&&!cut.has(key(a)),'端点必须落在未切铜的焊盘');require(!occupied.has(key(a)),'引脚或跨线端点已占用此孔');occupied.add(key(a));}
    for(const t of p.traces){require(Array.isArray(t)&&t.length===2&&t.every(available)&&key(t[0])!==key(t[1]),'原板走铜端点无效');}
    for(const part of p.parts){
      id(part.id);require(shortText(part.value)&&Array.isArray(part.pins)&&part.pins.length>=1&&part.pins.length<=16,'封装或标称值无效');
      for(const pin of part.pins){require(pin&&shortText(pin.net),'网络名无效');terminal(pin.at);}
    }
    for(const w of p.wires){id(w.id);terminal(w.a);terminal(w.b);}
    return p;
  }
  function analyze(p){
    validate(p);
    const cut=new Set(p.cuts.map(key)),nodes=new Map(), parents=[], adjacency=new Map(),links=[];
    function root(i){while(parents[i]!==i){parents[i]=parents[parents[i]];i=parents[i];}return i;}
    function join(i,j){parents[root(i)]=root(j);}
    function edge(a,b,via){const x=key(a),y=key(b);adjacency.get(x).push([y,via]);adjacency.get(y).push([x,via]);}
    for(const [row,start,end] of p.strips){
      let segment=null;
      for(let x=start;x<=end;x++){
        const at=[x,row],k=key(at);
        if(cut.has(k)){segment=null;continue;}
        if(segment===null){segment=parents.length;parents.push(segment);}
        else edgeLater([x-1,row],at);
        nodes.set(k,segment);adjacency.set(k,[]);
      }
    }
    function edgeLater(a,b){links.push([a,b,'铜条']);}
    for(const [a,b,via] of links)edge(a,b,via);
    const jump=(a,b,via)=>{if(nodes.has(key(a))&&nodes.has(key(b))){join(nodes.get(key(a)),nodes.get(key(b)));edge(a,b,via);}};
    p.traces.forEach(([a,b])=>jump(a,b,'原板走铜'));
    p.wires.forEach(w=>jump(w.a,w.b,w.id));
    const islands=Object.create(null),byRoot=new Map(),byNet=new Map();
    for(const [k,s] of nodes)islands[k]=root(s);
    for(const part of p.parts)part.pins.forEach((pin,i)=>{
      const ref={...pin,id:part.id+'.'+(i+1)},r=islands[key(pin.at)];
      if(!byRoot.has(r))byRoot.set(r,new Map());
      if(!byNet.has(pin.net))byNet.set(pin.net,new Map());
      const record=(map,k)=>{if(!map.has(k))map.set(k,[]);map.get(k).push(ref);};
      record(byRoot.get(r),pin.net);record(byNet.get(pin.net),r);
    });
    function path(start,end){
      const first=key(start),last=key(end),q=[first],parent=new Map([[first,null]]);
      for(let i=0;i<q.length&&!parent.has(last);i++)for(const [next,via] of adjacency.get(q[i])){
        if(!parent.has(next)){parent.set(next,[q[i],via]);q.push(next);}
      }
      const result=[];for(let k=last;k!==null;){const prev=parent.get(k);result.push({at:k.split(',').map(Number),via:prev?prev[1]:null});k=prev?prev[0]:null;}
      return result.reverse();
    }
    const faults=[];
    for(const nets of byRoot.values()){
      const entries=[...nets.entries()];
      for(let j=1;j<entries.length;j++){
        const from=entries[0][1][0],to=entries[j][1][0];
        faults.push({kind:'short',nets:[from.net,to.net],pins:[from,to],path:path(from.at,to.at)});
      }
    }
    for(const [net,groups] of byNet)if(groups.size>1)faults.push({kind:'open',net,groups:[...groups.values()]});
    return {islands,faults,nets:[...byNet.keys()],conductors:new Set(Object.values(islands)).size};
  }
  const api={key,label,analyze,validate,mirror:(x,cols)=>cols-1-x};
  if(typeof module!=='undefined')module.exports=api;else global.Strip=api;
})(globalThis);
