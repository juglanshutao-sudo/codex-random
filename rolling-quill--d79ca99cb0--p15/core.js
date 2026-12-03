/* Body coordinates and lengths are in millimetres; positive y is up. */
(function (root) {
  "use strict";
  const distance = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]);
  const delta = (a,b) => [a[0]-b[0],a[1]-b[1]];
  const cross = (a,b) => a[0]*b[1]-a[1]*b[0];
  const dot = (a,b) => a[0]*b[0]+a[1]*b[1];
  const fmt = n => String(Number(n.toFixed(7)));
  const point = p => Array.isArray(p) && p.length===2 && p.every(v=>Number.isFinite(v)&&Math.abs(v)<=100);
  function validate(doc) {
    if (!doc || doc.version!==1) throw Error("无法识别稿件版本。");
    if (typeof doc.title!=="string" || !doc.title.trim() || doc.title.length>60) throw Error("稿名须为 1–60 个字符。");
    const v=doc.vertices;
    if (!Array.isArray(v)||v.length<3||v.length>16||!v.every(point)) throw Error("请给出 3–16 个顶点，坐标应在 −100 至 100 mm 以内。");
    for (let i=0;i<v.length;i++) {
      const j=(i+1)%v.length, edge=delta(v[j],v[i]);
      if (distance(v[i],v[j])<0.25) throw Error("相邻顶点至少相距 0.25 mm。");
      for (let k=0;k<v.length;k++) {
        if (k!==i && k!==j && cross(edge,delta(v[k],v[i]))<=1e-6)
          throw Error("请按逆时针顺序输入严格凸轮廓，边不可共线或交叉。");
      }
    }
    if (!Number.isInteger(doc.cycles)||doc.cycles<1||doc.cycles>6) throw Error("圈数须为 1–6 的整数。");
    if (!Array.isArray(doc.pens)||doc.pens.length<1||doc.pens.length>8) throw Error("每稿支持 1–8 支绘笔。");
    for (const p of doc.pens) {
      if (!p || !point(p.at)||typeof p.ink!=="string"||!/^#[a-f0-9]{6}$/i.test(p.ink)) throw Error("笔位超出 ±100 mm 或墨色格式错误。");
    }
    if(doc.registrationMarks!==undefined && typeof doc.registrationMarks!=="boolean")
      throw Error("四角对位线设置应为布尔值。");
    let inkOrder;
    if (doc.inkOrder!==undefined) {
      if (!Array.isArray(doc.inkOrder)||doc.inkOrder.length>8||!doc.inkOrder.every(v=>typeof v==="string"&&/^#[a-f0-9]{6}$/i.test(v)))
        throw Error("套印顺序须为至多 8 个墨色。");
      const inks=new Set(doc.pens.map(p=>p.ink.toLowerCase()));
      inkOrder=[...new Set(doc.inkOrder.map(s=>s.toLowerCase()).filter(s=>inks.has(s)))];
    }
    return {...(doc.registrationMarks!==undefined?{registrationMarks:doc.registrationMarks}:{}),...(inkOrder?{inkOrder}:{}),version:1,title:doc.title.trim(),vertices:v.map(p=>[...p]),pens:doc.pens.map(p=>({at:[...p.at],ink:p.ink})),cycles:doc.cycles};
  }
  function compile(input) {
    const doc=validate(input), v=doc.vertices, n=v.length, events=[];
    const lengths=v.map((p,i)=>distance(p,v[(i+1)%n]));
    let x=lengths[0], swept=0;
    for (let k=0;k<n*doc.cycles;k++) {
      const i=(k+1)%n, prev=v[(i+n-1)%n], curr=v[i], next=v[(i+1)%n];
      const incoming=delta(curr,prev), outgoing=delta(next,curr);
      const angle=Math.atan2(cross(incoming,outgoing),dot(incoming,outgoing));
      events.push({i,cycle:1+Math.floor(k/n),x,base:-Math.atan2(incoming[1],incoming[0]),angle,swept,origin:curr});
      swept+=angle; x+=lengths[i];
    }
    return {doc,events,total:swept,perimeter:lengths.reduce((a,b)=>a+b,0)};
  }
  function transform(e,p,t) {
    const a=e.base-e.angle*t, c=Math.cos(a), s=Math.sin(a), [dx,dy]=delta(p,e.origin);
    return [e.x+dx*c-dy*s,dx*s+dy*c];
  }
  function locate(m,fraction) {
    const phase=Math.max(0,Math.min(1,fraction))*m.total;
    const k=m.events.findIndex(e=>phase<e.swept+e.angle-1e-12);
    const index=k<0?m.events.length-1:k, e=m.events[index];
    return {index,e,t:Math.min(1,Math.max(0,(phase-e.swept)/e.angle))};
  }
  function trace(m,pen) {
    const start=transform(m.events[0],pen.at,0);
    let d='M '+fmt(start[0])+' '+fmt(-start[1]);
    const pts=[start];
    for (const e of m.events) {
      const r=distance(pen.at,e.origin), end=transform(e,pen.at,1);
      pts.push(end);
      if (r===0) continue;
      d+=' A '+fmt(r)+' '+fmt(r)+' 0 0 1 '+fmt(end[0])+' '+fmt(-end[1]);
      const offset=delta(pen.at,e.origin), a0=e.base+Math.atan2(offset[1],offset[0]);
      const q=Math.PI/2;
      for (let k=Math.ceil((a0-e.angle)/q);k<=Math.floor(a0/q);k++) pts.push([e.x+r*Math.cos(k*q),r*Math.sin(k*q)]);
    }
    return {d,pts};
  }
  function bounds(points,pad) {
    const xs=points.map(p=>p[0]), ys=points.map(p=>-p[1]);
    const x=Math.min(...xs)-pad, y=Math.min(...ys)-pad;
    return [x,y,Math.max(...xs)+pad-x,Math.max(...ys)+pad-y];
  }
  const escapeXML=s=>s.replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));
  function layout(m) {
    const lines=m.doc.pens.map(p=>trace(m,p));
    const box=bounds(lines.flatMap(l=>l.pts),3);
    const layers=lines.map((l,i)=>'<g inkscape:groupmode="layer" inkscape:label="Pen '+(i+1)+'"><path fill="none" stroke="'+m.doc.pens[i].ink+'" stroke-width="0.35" stroke-linecap="round" stroke-linejoin="round" d="'+l.d+'"/></g>');
    return {lines,box,layers,viewBox:box.map(fmt).join(' ')};
  }
  function documentSVG(title,page,contents){
    const box=page.box;
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="'+fmt(box[2])+'mm" height="'+fmt(box[3])+'mm" viewBox="'+page.viewBox+'"><title>'+escapeXML(title)+'</title>\n'+contents+'\n</svg>\n';
  }
  function svg(m) {
    const page=layout(m);
    return documentSVG(m.doc.title,page,page.layers.join('\n'));
  }
  const api={validate,compile,transform,locate,trace,bounds,layout,documentSVG,svg,fmt};
  if (typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Quill=api;
})(globalThis);
