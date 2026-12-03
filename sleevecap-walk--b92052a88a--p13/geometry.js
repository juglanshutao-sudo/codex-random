'use strict';
const Seams = (() => {
  const fail = message => { throw Error(message); };
  const finite = x => typeof x === 'number' && Number.isFinite(x);
  function point(p) {
    if (!Array.isArray(p) || p.length !== 2 || !p.every(x => finite(x) && Math.abs(x)<=10000))
      fail('Coordinates must be finite [x,y] in mm, within ±10000.');
    return p;
  }
  const dist=(p,q)=>Math.hypot(q[0]-p[0],q[1]-p[1]);
  const lerp=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
  function split(c,t) {
    const a=lerp(c[0],c[1],t), b=lerp(c[1],c[2],t), e=lerp(c[2],c[3],t);
    const f=lerp(a,b,t), g=lerp(b,e,t), m=lerp(f,g,t);
    return [[c[0],a,f,m],[m,g,e,c[3]]];
  }
  function cubicLength(c,tolerance=0.001,depth=0) {
    const lower=dist(c[0],c[3]), upper=dist(c[0],c[1])+dist(c[1],c[2])+dist(c[2],c[3]);
    if (upper-lower<=2*tolerance || depth>=24) return (lower+upper)/2;
    const halves=split(c,0.5);
    return cubicLength(halves[0],tolerance/2,depth+1)+cubicLength(halves[1],tolerance/2,depth+1);
  }
  function arc(a,v,b) {
    const x=v[0]-a[0], y=v[1]-a[1], u=b[0]-a[0], w=b[1]-a[1], det=2*(x*w-y*u);
    if (Math.abs(det)<=1e-9*Math.max(1,dist(a,v)*dist(a,b))) fail('Circular arc needs three distinct, non-collinear points.');
    const s=x*x+y*y,h=u*u+w*w;
    const center=[a[0]+(w*s-y*h)/det,a[1]+(x*h-u*s)/det];
    const theta=p=>Math.atan2(p[1]-center[1],p[0]-center[0]);
    const tau=2*Math.PI,wrap=t=>(t+tau)%tau;
    const first=theta(a), end=wrap(theta(b)-first), through=wrap(theta(v)-first);
    const sweep=through<end?end:end-tau,r=dist(a,center);
    if (r>100000) fail('Arc radius exceeds 100000 mm. Use a line for nearly straight edges.');
    return {center,r,first,sweep};
  }
  function edge(a,e) {
    if (!e || typeof e!=='object') fail('Each edge needs an endpoint.');
    const b=point(e.to);
    let len, at, cut, cmd, bounds;
    if (e.c !== undefined && e.via !== undefined) fail('Choose cubic controls or an arc via point.');
    if (e.c !== undefined) {
      if (!Array.isArray(e.c)||e.c.length!==2) fail('A cubic needs two control points.');
      const c=[a,point(e.c[0]),point(e.c[1]),b];
      len=cubicLength(c); bounds=c; cmd='C '+c.slice(1).join(' ');
      const atParameter=f=>{
        let lo=0,hi=1;
        for(let i=0;i<40;i++){
          const t=(lo+hi)/2;
          if(cubicLength(split(c,t)[0])<f*len)lo=t;else hi=t;
        }
        return (lo+hi)/2;
      };
      at=f=>f<=0?a:f>=1?b:split(c,atParameter(f))[0][3];
      cut=f=>split(c,atParameter(f)).map(half=>({c:half.slice(1,3),to:half[3]}));
    } else if(e.via !== undefined) {
      const {center,r,first,sweep}=arc(a,point(e.via),b);
      len=r*Math.abs(sweep);
      at=f=>[center[0]+r*Math.cos(first+sweep*f),center[1]+r*Math.sin(first+sweep*f)];
      cut=f=>[{via:at(f/2),to:at(f)},{via:at((1+f)/2),to:b}];
      cmd='A '+[r,r,0,Math.abs(sweep)>Math.PI?1:0,sweep>0?1:0,b].join(' ');
      bounds=[a,b];
      for(let i=0;i<4;i++){
        const t=i*Math.PI/2;
        const delta=sweep>0?(t-first+4*Math.PI)%(2*Math.PI):(first-t+4*Math.PI)%(2*Math.PI);
        if(delta<=Math.abs(sweep))bounds.push([center[0]+r*Math.cos(t),center[1]+r*Math.sin(t)]);
      }
    } else {len=dist(a,b);at=f=>lerp(a,b,f);cmd='L '+b;bounds=[a,b];cut=f=>[{to:at(f)},{to:b}];}
    if (!(len>0.000001)) fail('A seam edge must have positive length.');
    return {len,at,cut,cmd,bounds};
  }
  function prepare(s,n) {
    if(!s || !Array.isArray(s.edges)||s.edges.length<1||s.edges.length>128) fail('A seam needs 1–128 edges.');
    const vertices=[point(s.start)], edges=s.edges.map(e=>{
      const made=edge(vertices.at(-1),e);vertices.push(e.to);return made;
    });
    const m=s.marks;
    if(!Array.isArray(m)||m.length!==n||!m.every(Number.isInteger))fail('Provide one integer vertex index per station.');
    const step=m.at(-1)>m[0]?1:-1;
    if((step===1 && (m[0]!==0||m.at(-1)!==edges.length))||
       (step===-1 && (m.at(-1)!==0||m[0]!==edges.length))||
       m.slice(1).some((v,i)=>(v-m[i])*step<=0))fail('Station marks must traverse both ends in strict order.');
    const parts=m.slice(1).map((v,i)=>{
      const lo=Math.min(v,m[i]),hi=Math.max(v,m[i]);
      const ordered=edges.slice(lo,hi);if(step<0)ordered.reverse();
      const len=ordered.reduce((k,e)=>k+e.len,0);
      const at=f=>{
        let remain=Math.min(1,Math.max(0,f))*len;
        for(const e of ordered){
          if(remain<=e.len||e===ordered.at(-1)){
            const u=Math.min(1,Math.max(0,remain/e.len));return e.at(step>0?u:1-u);
          }
          remain-=e.len;
        }
      };
      return {len,at};
    });
    const all=edges.flatMap(e=>e.bounds);
    const extent=[Math.min(...all.map(p=>p[0])),Math.min(...all.map(p=>p[1])),Math.max(...all.map(p=>p[0])),Math.max(...all.map(p=>p[1]))];
    return {edges,vertices,marks:m,parts,extent,d:'M '+vertices[0]+' '+edges.map(e=>e.cmd).join(' ')};
  }
  function analyze(p) {
    if(!p || p.units!=='mm')fail('Set units to mm; supply stitching lines.');
    if(typeof p.name!=='string'||p.name.trim().length===0||p.name.length>100)fail('A pattern needs a name of 1–100 characters.');
    const names=p.stations;
    if(!Array.isArray(names)||names.length<2||names.length>33||names.some(s=>typeof s!=='string'||!s.trim()||s.length>40)||new Set(names).size!==names.length)fail('Use 2–33 distinct station names (1–40 characters).');
    if(!Array.isArray(p.targets)||p.targets.length!==names.length-1)fail('Provide one ease range per interval.');
    const cap=prepare(p.cap,names.length),arm=prepare(p.arm,names.length);
    const rows=p.targets.map((range,i)=>{
      if(!Array.isArray(range)||range.length!==2||!range.every(finite)||range[0]>range[1])fail('Ease ranges require [lower,upper] in increasing order.');
      const capLength=cap.parts[i].len,armLength=arm.parts[i].len,ease=capLength-armLength;
      const miss=ease<range[0]?ease-range[0]:ease>range[1]?ease-range[1]:0;
      return {from:names[i],to:names[i+1],capLength,armLength,ease,range,miss,status:Math.abs(miss)<1e-6?'within':miss<0?'short':'over'};
    });
    return {cap,arm,rows,total:rows.reduce((n,r)=>n+r.ease,0),outside:rows.filter(r=>r.status!=='within').length};
  }
  function walk(report,i,f){
    if(!Number.isInteger(i)||!report.rows[i]||!finite(f)||f<0||f>1)fail('Invalid walking position.');
    return {cap:report.cap.parts[i].at(f),arm:report.arm.parts[i].at(f)};
  }
  function markAtDistance(raw,seam,section,distance) {
    const first=raw.marks[section],last=raw.marks[section+1];
    const direction=last>first?1:-1;
    let remaining=distance;
    for(let vertex=first;vertex!==last;vertex+=direction){
      const next=vertex+direction,index=Math.min(vertex,next),part=seam.edges[index];
      if(Math.abs(remaining-part.len)<=1e-7){
        raw.marks.splice(section+1,0,next);
        return;
      }
      if(remaining<part.len){
        const f=direction===1?remaining/part.len:1-remaining/part.len;
        raw.edges.splice(index,1,...part.cut(f));
        raw.marks=raw.marks.map(i=>i>index?i+1:i);
        raw.marks.splice(section+1,0,index+1);
        return;
      }
      remaining-=part.len;
    }
    fail('The new notch must lie inside the selected section.');
  }
  function insertNotch(pattern,section,name,armDistance,easeBefore){
    const report=analyze(pattern),row=report.rows[section];
    if(!row||!Number.isInteger(section))fail('Choose an existing section.');
    const capDistance=armDistance+easeBefore;
    if(!finite(armDistance)||!finite(easeBefore)||armDistance<=0.001||armDistance>=row.armLength-0.001||
      capDistance<=0.001||capDistance>=row.capLength-0.001)fail('Place both notches at least 0.001 mm inside the section.');
    if(typeof name!=='string'||!name.trim()||name.length>40||pattern.stations.includes(name.trim()))fail('Enter a new station name of 1–40 characters.');
    const next=structuredClone(pattern);
    markAtDistance(next.arm,report.arm,section,armDistance);
    markAtDistance(next.cap,report.cap,section,capDistance);
    next.stations.splice(section+1,0,name.trim());
    next.targets.splice(section,1,[easeBefore,easeBefore],row.range.map(bound=>bound-easeBefore));
    analyze(next);
    return next;
  }
  return {analyze,walk,insertNotch};
})();
if(typeof module!=='undefined')module.exports=Seams;
