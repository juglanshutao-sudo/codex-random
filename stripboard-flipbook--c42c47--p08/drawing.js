(function(global){
 const {key,label}=Strip;
 const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
 const X0=43,Y0=43,step=30;
 const width=p=>2*X0+(p.cols-1)*step,height=p=>2*Y0+(p.rows-1)*step;
 const xy=(p,back,[x,y])=>[X0+step*(back?p.cols-1-x:x),Y0+step*y];
 const line=(a,b,attrs)=>'<line x1="'+a[0]+'" y1="'+a[1]+'" x2="'+b[0]+'" y2="'+b[1]+'" '+attrs+'/>';
 function board(p,back,{paper=false,fault=null,mark=null}={}){
  const W=width(p),H=height(p),at=a=>xy(p,back,a);
  const copper=paper?'#a9a49a':back?'#cb9560':'#679185', substrate=paper?'#fff':back?'#614533':'#1c584c',ink=paper?'#182e27':'#e5f2d5';
  let out='<rect x="16" y="16" width="'+(W-32)+'" height="'+(H-32)+'" rx="10" fill="'+substrate+'" stroke="'+(paper?'#777':'#28483c')+'" stroke-width="1.6"/>';
  const circle=(q,r,attrs)=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="'+r+'" '+attrs+'/>';
  const txt=(q,s,attrs)=>'<text x="'+q[0]+'" y="'+q[1]+'" '+attrs+'>'+esc(s)+'</text>';
  const font='font-family="Arial,Noto Sans CJK SC,sans-serif"';
  for(let x=0;x<p.cols;x++){
   const x1=at([x,0])[0];out+=txt([x1,13],x+1,'text-anchor="middle" fill="#3e5149" font-size="11" '+font);
  }
  for(let y=0;y<p.rows;y++)out+=txt([7,at([0,y])[1]+4],String.fromCharCode(65+y),'text-anchor="middle" fill="#3e5149" font-size="12" '+font);
  for(const [y,a,b] of p.strips)out+=line(at([a,y]),at([b,y]),'stroke="'+copper+'" stroke-width="'+(back?15:1.4)+'" stroke-linecap="round"');
  for(const [a,b] of p.traces)out+=line(at(a),at(b),'stroke="'+copper+'" stroke-width="5"');
  for(const [y,a,b] of p.strips)for(let x=a;x<=b;x++){
   const q=at([x,y]);out+=circle(q,4.4,'fill="'+(paper?'white':'#122c25')+'" stroke="'+(paper?'#535852':back?'#e6b67c':'#b1bf99')+'" stroke-width="1.7" data-pad="'+key([x,y])+'"');
  }
  const usedWires=new Set((fault?.path||[]).map(n=>n.via));
  for(const w of p.wires){
   if(back)continue;
   const a=at(w.a),b=at(w.b),color=paper?'#384f86':'#b3c8f0';
   out+=line(a,b,'stroke="'+(paper?'#fff':'#123a2d')+'" stroke-width="7"')+line(a,b,'stroke="'+color+'" stroke-width="4" stroke-linecap="round"');
   for(const q of [a,b])out+=circle(q,4.2,'fill="'+color+'" stroke="#354455" stroke-width="1.5"');
   if(!paper)out+=txt([(a[0]+b[0])/2+6,(a[1]+b[1])/2-5],w.id,font+' font-size="10" font-weight="bold" fill="'+(usedWires.has(w.id)?'#ffe38b':'#dee7ff')+'"');
  }
  if(!back)for(const c of p.parts){
   const pts=c.pins.map(pin=>at(pin.at)),a=pts[0],b=pts[1];
   if(b){
    for(let i=1;i<pts.length;i++)out+=line(pts[i-1],pts[i],'stroke="'+(paper?'#222':'#d7d6bd')+'" stroke-width="3"');
    const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy),body=Math.min(39,len*.66),rot=Math.atan2(dy,dx)*180/Math.PI;
    out+='<g transform="translate('+((a[0]+b[0])/2)+' '+((a[1]+b[1])/2)+') rotate('+rot+')"><rect x="'+(-body/2)+'" y="-6.5" width="'+body+'" height="13" rx="3" fill="'+(paper?'white':'#e8d1a1')+'" stroke="#594e39" stroke-width="1.4"/>';
    for(const [f,col] of [[-.28,'#8c593a'],[-.11,'#44382c'],[.16,'#c08239']])out+=line([body*f,-5.5],[body*f,5.5],'stroke="'+col+'" stroke-width="3.2"');
    out+='</g>'+txt([(a[0]+b[0])/2+10,(a[1]+b[1])/2+4],c.id,font+' fill="'+ink+'" font-size="12" font-weight="bold"');
   }else{
    out+=circle(a,8,'fill="'+(paper?'white':'#c4d7ab')+'" stroke="'+(paper?'black':'#152e26')+'" stroke-width="2"');
    out+=txt([a[0],a[1]-10],c.id,font+' text-anchor="middle" font-size="11" font-weight="bold" fill="'+ink+'"');
   }
   for(const q of pts)out+=circle(q,3,'fill="'+(paper?'white':'#d2c7a6')+'" stroke="#323b2e" stroke-width="1.1"');
  }
  for(const c of p.cuts){
   const [x,y]=at(c);out+=circle([x,y],8,'fill="'+(paper?'white':'#642b24')+'" stroke="'+(paper?'#9d2424':'#ffb28d')+'" stroke-width="1.2"');
   out+=line([x-4,y-4],[x+4,y+4],'stroke="'+(paper?'#741719':'#ffe3c6')+'" stroke-width="2"')+line([x-4,y+4],[x+4,y-4],'stroke="'+(paper?'#741719':'#ffe3c6')+'" stroke-width="2"');
  }
  for(const [i,pos] of p.refs.entries()){
   const [x,y]=at(pos),col=paper?'#222':'#efda82';
   out+=circle([x,y],9,'fill="none" stroke="'+col+'" stroke-width="1.8"');
   if(i)out+=circle([x,y],12,'fill="none" stroke="'+col+'" stroke-width="1.3"');
   else for(const n of [-1,1])out+=line([x+7*n,y],[x+12*n,y],'stroke="'+col+'" stroke-width="1.6"');
  }
  if(fault?.kind==='short'){
   const pts=fault.path.map(n=>at(n.at));out+='<polyline points="'+pts.map(q=>q.join(',')).join(' ')+'" fill="none" stroke="#ffcf54" stroke-width="5" stroke-linejoin="round" stroke-dasharray="7 3"/>';
   for(const q of [pts[0],pts.at(-1)])out+=circle(q,9,'fill="none" stroke="#ffcf54" stroke-width="2"');
  }
  if(fault?.kind==='open')fault.groups.forEach((group,i)=>group.forEach(pin=>{
    const q=at(pin.at);out+=circle(q,10,'fill="none" stroke="#ffcf54" stroke-width="2"')+txt([q[0]+9,q[1]-7],i+1,font+' font-size="12" fill="#ffe991"');
  }));
  if(mark)out+=circle(at(mark),12,'fill="none" stroke="#fff" stroke-width="2.5" stroke-dasharray="3 2"');
  return out;
 }
 function schedule(p,back){
  return back?p.cuts.map(c=>[label(c),'切除整孔铜箔']):[
   ...p.parts.map(c=>[c.id+'  '+c.value,c.pins.map((pin,i)=>(i+1)+' '+label(pin.at)+' '+pin.net).join('  /  ')]),
   ...p.wires.map(w=>[w.id+'  绝缘跨线',label(w.a)+' → '+label(w.b)])];
 }
 function sheets(p){
  const all=[],r=Strip.analyze(p),stamp=Field.fingerprint(p),faultRows=Field.records(r);
  const t=(x,y,s,size=3.3,attrs='')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" '+attrs+'>'+esc(s)+'</text>';
  const root=body=>'<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="Arial, Noto Sans CJK SC, sans-serif" fill="#1d3129">'+body+'</svg>';
  function band(){
   const sample=r.faults.slice(0,3),h=sample.length*5+10,col=sample.length?'#783220':'#234e3e';
   let body='<rect x="17" y="47" width="176" height="'+h+'" fill="'+(sample.length?'#faecdc':'#eaf2e6')+'"/>';
   body+=t(20,53,Field.status(r),3.8,'font-weight="bold" fill="'+col+'"')+
     t(190,53,'工程 '+stamp+(sample.length?'  /  见故障复测页':''),3,'text-anchor="end"');
   sample.forEach((f,i)=>{
    const s='F'+(i+1)+'  '+Field.shortLabel(f)+'    '+Field.probe(f);
    body+=t(20,59+i*5,s,3.1,Field.wrap(s,52).length>1?'textLength="168" lengthAdjust="spacingAndGlyphs"':'');
   });
   return {body,bottom:47+h};
  }
  const head=band();
  for(const back of [false,true]){
   const rows=schedule(p,back), chunks=[rows.slice(0,12)];for(let i=12;i<rows.length;i+=29)chunks.push(rows.slice(i,i+29));
   chunks.forEach((items,page)=>{
    const name=back?'背面切铜':'正面放件',title=page?name+' · 续表':name;
    let body='<rect width="210" height="297" fill="white"/>';
    body+=t(17,18,'STRIPBOOK   /   施工工单',3.6)+t(193,18,(back?'B':'A')+'   /   '+(page+1)+'–'+chunks.length,3.6,'text-anchor="end"')+line([17,22],[193,22],'stroke="#243f34" stroke-width=".55"');
    body+=t(17,35,title,8,'font-weight="bold"')+t(17,44,p.name+'   ·   '+p.cols+' × '+p.rows+'   ·   '+p.pitch+' mm',4);
    body+=head.body;
    const ty=head.bottom+12;
    if(!page){
     const scale=p.pitch/step, tx=(210-width(p)*scale)/2;
     body+=t(17,ty-4,back?'沿垂直轴翻面。列号从右向左，× 为切孔。':'元件面朝上。列号从左向右，跨线只在两端焊接。');
     body+='<g transform="translate('+tx+' '+ty+') scale('+scale+')">'+board(p,back,{paper:true})+'</g>';
     const base=ty+height(p)*scale+7;
     body+=t(17,base,'共用基准  ① '+label(p.refs[0])+' 单环    ② '+label(p.refs[1])+' 双环',3.2)+t(17,base+7,'孔号始终按元件面命名。两页叠合前请先翻面。',3.1);
    }
    const start=page?head.bottom+9:Math.max(132,ty+height(p)*p.pitch/step+24);
    body+=t(17,start,back?'切口清单  /  '+p.cuts.length:'装配清单  /  '+rows.length,4.8,'font-weight="bold"');
    const rowStep=Math.min(7,(262-start-6)/Math.max(items.length,1));
    items.forEach(([a,b],i)=>{
     const y=start+7+i*rowStep;
     body+=line([17,y+1.8],[193,y+1.8],'stroke="#c9c9c0" stroke-width=".2"');
     const textA=a.length>22?'textLength="48" lengthAdjust="spacingAndGlyphs"':'';
     const textB=b.length>59?'textLength="117" lengthAdjust="spacingAndGlyphs"':'';
     body+=t(17,y,a,3.1,textA)+t(70,y,b,3.1,textB);
    });
    if(!items.length)body+=t(17,start+8,'无');
    body+=line([17,278],[67,278],'stroke="#111" stroke-width=".35"');
    for(let i=0;i<=50;i+=5)body+=line([17+i,278],[17+i,278-(i%10===0?3:1.6)],'stroke="#111" stroke-width=".28"');
    body+=t(17,284,'0',3)+t(67,284,'50 mm',3,'text-anchor="end"')+t(193,281,'A4   ·   100% 实际大小   ·   禁用适应页面',3.2,'text-anchor="end"');
    all.push({back,page,title,svg:root(body)});
   });
  }
  const perPage=23,total=Math.ceil(faultRows.length/perPage);
  for(let page=0;page<total;page++){
   let body='<rect width="210" height="297" fill="white"/>';
   body+=t(17,18,'STRIPBOOK   /   故障复测单',3.6)+t(193,18,'D   /   '+(page+1)+'–'+total,3.6,'text-anchor="end"')+
    line([17,22],[193,22],'stroke="#243f34" stroke-width=".55"')+t(17,35,'故障复测',8,'font-weight="bold"')+t(17,44,p.name,4)+head.body;
   let y=head.bottom+9;
   body+=t(17,y,'按元件面孔号定位。断电后，在仅有铜条、跨线的阶段比较两测点。',3.2);
   body+=t(17,y+6,'表中预期来自设计网络。将通断表读数另行记录，再修复和重新导出。',3.2);
   y+=17;
   for(const [tag,value] of faultRows.slice(page*perPage,(page+1)*perPage)){
    body+=t(17,y,tag,3.2,'font-weight="bold"')+t(57,y,value,3.2)+line([17,y+2],[193,y+2],'stroke="#c9c9c0" stroke-width=".2"');y+=6.9;
   }
   body+=t(17,284,'工程 '+stamp+'   ·   测点孔名始终按元件面命名',3.1);
   all.push({diagnostic:true,page,title:'故障复测 '+(page+1),svg:root(body)});
  }
  return all;
 }
 global.Drawing={width,height,xy,board,esc,sheets,schedule};
})(globalThis);
