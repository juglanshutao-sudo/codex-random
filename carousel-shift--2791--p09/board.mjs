import {gateAt} from "./engine.mjs";
export const number = n => String(n).padStart(2,"0");
export const station = slot => number(slot+1);
export const letter = i => String.fromCharCode(65+i);
const xy=(angle,r)=>[280+Math.sin(angle)*r,185-Math.cos(angle)*r];
const pos=(slot,r)=>xy(slot*Math.PI/3,r);
const line=(a,b,style)=>`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" ${style}/>`;
const circ=(r,fill,stroke,width=1)=>`<circle cx="280" cy="185" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
export function draw(level,state,prefix="board"){
  const g=gateAt(level,state.tick);
  const text=(x,y,s,size,color,weight=600)=>`<text x="${x}" y="${y}" fill="${color}" text-anchor="middle" dominant-baseline="central" font-family="monospace,sans-serif" font-size="${size}" font-weight="${weight}">${s}</text>`;
  const parts=[`<title id="${prefix}Title">共轴输送盘</title><desc id="${prefix}Desc">${state.positions.map((p,i)=>letter(i)+(p<0?" 已签收":(p<6?" 外环":" 内环")+station(p%6))).join("；")}。当前${g===null?"闭桥":station(g)+"号桥开放"}。</desc><defs><pattern id="${prefix}grid" width="18" height="18" patternUnits="userSpaceOnUse"><path d="M18 0H0V18" fill="none" stroke="#90ad91" stroke-opacity=".12" stroke-width=".6"/></pattern></defs><rect width="560" height="370" fill="url(#${prefix}grid)"/>`];
  for(const [x,y] of [[18,16],[542,16],[18,354],[542,354]])parts.push(line([x-4,y],[x+4,y],'stroke="#779285"'),line([x,y-4],[x,y+4],'stroke="#779285"'));
  parts.push(circ(144,"#192f29","#607c6a"),circ(138,"#426151","#718875"),circ(112,"#213c32","#77907a"),circ(97,"#435f51","#738d78"),circ(71,"#294538","#75907b"));
  for(let i=0;i<48;i++){
    const a=(i+.5)*Math.PI/24;
    parts.push(line(xy(a,113),xy(a,137),'stroke="#294738" stroke-width="1.4"'),line(xy(a,73),xy(a,95),'stroke="#2b483a" stroke-width="1.4"'));
  }
  // The radial link is solid only for the gate that accepts transfers this tick.
  for(const gate of new Set(level.bridges.filter(x=>x!==null))) {
    const on=gate===g, a=pos(gate,88), b=pos(gate,125);
    parts.push(line(a,b,`stroke="${on?"#efd461":"#9aa597"}" stroke-width="12" ${on?"":'stroke-dasharray="3 4"'}`));
  }
  for(let slot=0;slot<6;slot++){
    for(const r of [125,84]){
      const [x,y]=pos(slot,r);
      parts.push(`<circle cx="${x}" cy="${y}" r="8" stroke="${slot===g?"#efd461":"#a2b09b"}" stroke-width="2" fill="#283f33"/>`);
    }
    const [x,y]=pos(slot,160);
    parts.push(text(x,y,station(slot),18,slot===g?"#f8df73":"#d4dcc9"));
  }
  for(const e of new Set(level.bags.map(b=>b.exit))){
    const [x,y]=pos(e,62);
    parts.push(`<g transform="translate(${x},${y}) rotate(${e*60})"><path d="M-8 -3 V4H8V-3 M0 -8v8m-3 -3 3 3 3-3" fill="none" stroke="#add8c0" stroke-width="2"/></g>`);
  }
  parts.push(circ(42,"#1c3028","#698473"),circ(34,"#314d3d","#698473"),circ(23,"#243d31","#7a8f77"),circ(12,"#97a48c","#172b20"),circ(5,"#344c3a","#657d67"));
  for(let i=0;i<6;i++){
    const [x,y]=pos(i,29);
    parts.push(`<circle cx="${x}" cy="${y}" r="2.4" fill="#9eae94"/>`);
  }
  for(const [i,p] of state.positions.entries()) {
    if(p<0)continue;
    const [x,y]=pos(p%6,p<6?125:84);
    parts.push(`<g transform="translate(${x},${y})"><path d="M-6 -10v-4h12v4" fill="none" stroke="#f4a283" stroke-width="3"/><rect x="-15" y="-11" width="30" height="24" rx="3" fill="#f4a283" stroke="#222e24" stroke-width="2"/><path d="M-10 -8V10m20 -18v18" stroke="#a65d42" stroke-width="1.5"/>${text(0,1,letter(i),19,"#243c2e",800)}</g>`);
  }
  parts.push('<g class="leaders">',text(57,38,"OUTER",11,"#aabfae"),text(57,51,"CW ↻",10,"#c1cfba"),text(501,322,"INNER",11,"#aabfae"),text(501,335,"CCW ↺",10,"#c1cfba"));
  parts.push('<path d="M72 58l28 17h34 M487 312l-28-17h-47" fill="none" stroke="#678675" stroke-width="1"/></g>');
  return parts.join("");
}
