/* Field work orders and the editor consume the same electrical witnesses. */
(function(global){
 const {label}=Strip;
 const pinText=pin=>pin.id+' '+label(pin.at);
 function segments(f){
  const result=[];
  for(let i=1;i<f.path.length;i++){
   const n=f.path[i],last=result.at(-1);
   if(last&&last.via==='铜条'&&n.via==='铜条')last.end=n.at;
   else result.push({start:f.path[i-1].at,end:n.at,via:n.via});
  }
  return result;
 }
 function groups(f){return f.kind==='short'?f.pins:f.groups.map(g=>g[0]);}
 function shortLabel(f){return f.kind==='short'?'短接 '+f.nets.join(' / '):'断开 '+f.net;}
 function probe(f){return groups(f).slice(0,2).map(pinText).join(' ↔ ');}
 function detail(f){
  if(f.kind==='short')return segments(f).map(s=>label(s.start)+' — '+s.via+' — '+label(s.end)).join('  /  ');
  return f.groups.map((g,i)=>'岛 '+(i+1)+'：'+g.map(pinText).join('、')).join(' ｜ ');
 }
 function status(r){
  if(r.faults.length)return '连通检查 · '+r.faults.length+' 项冲突';
  return r.nets.length?'连通检查 · 网络相符':'连通检查 · 未标注网络';
 }
 function fingerprint(p){
  function stable(v){if(Array.isArray(v))return v.map(stable);if(v&&typeof v==='object')return Object.fromEntries(Object.keys(v).sort().map(k=>[k,stable(v[k])]));return v;}
  let h=2166136261;for(const b of new TextEncoder().encode(JSON.stringify(stable(p))))h=Math.imul(h^b,16777619);
  return (h>>>0).toString(16).padStart(8,'0').toUpperCase();
 }
 // Width budget in em: full-width CJK and narrow Latin text stay on the page.
 function wrap(s,limit){
  let line='',width=0;const lines=[];
  for(const c of s){const cw=c.codePointAt(0)>255?1:.65;
   if(width+cw>limit){lines.push(line);line='';width=0;}line+=c;width+=cw;
  }
  if(line)lines.push(line);return lines;
 }
 function records(r){
  const rows=[];
  r.faults.forEach((f,i)=>{
   const tag='F'+(i+1);
   function add(label,text){for(const v of wrap(text,40))rows.push([tag+' · '+label,v]);}
   add('网络',shortLabel(f));add('测点',probe(f));
   if(f.kind==='short'){
    add('预期','两网络应隔离，模型给出导通路径。');
    for(const s of segments(f))add('路径',label(s.start)+'  →  '+label(s.end)+'   /   '+s.via);
   }else{
    add('预期','同一网络应导通，模型分为 '+f.groups.length+' 岛。');
    f.groups.forEach((g,j)=>add('岛 '+(j+1),g.map(pinText).join('、')));
   }
   add('实测记录','□ 导通     □ 隔离     读数 __________');
  });
  return rows;
 }
 function cutCsv(p,r){
  const code=fingerprint(p),state=status(r),rows=[['类型','工程指纹','检查状态','孔号','元件面列','背面从左列','行','说明']];
  rows.push(['摘要',code,state,'','','','',r.nets.length+' 个设计网络']);
  for(const [x,y] of p.cuts)rows.push(['切口',code,state,label([x,y]),x+1,p.cols-x,String.fromCharCode(65+y),'切除整孔铜箔']);
  for(const [tag,what] of records(r))rows.push(['诊断',code,state,'','','','',tag+' '+what]);
  return '\uFEFF'+rows.map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n');
 }
 global.Field={groups,shortLabel,probe,detail,status,fingerprint,wrap,records,cutCsv};
})(globalThis);
