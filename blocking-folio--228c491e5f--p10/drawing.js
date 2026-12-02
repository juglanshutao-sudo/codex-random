const Drawing=(()=>{
  const palette=['#266560','#a04d39','#625881','#866515','#385b8a','#8a476b'];
  const color=i=>palette[i%palette.length],code=i=>String.fromCharCode(65+i);
  const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt=v=>String(Number(v.toFixed(2)));
  const short=v=>Array.from(v).slice(0,10).join('')+(Array.from(v).length>10?'…':'');
  function layout(s){const unit=Math.min(580/s.width,305/s.depth);return {unit,ox:(680-s.width*unit)/2,oy:(365-s.depth*unit)/2+12}}
  function stage(s,t,opts={}){
    const {unit,ox,oy}=layout(s),x=v=>ox+unit*v,y=v=>oy+unit*v;
    const label=(px,py,txt,size=13,fill='#44554d',anchor='middle')=>'<text x="'+px+'" y="'+py+'" text-anchor="'+anchor+'" fill="'+fill+'" font-size="'+size+'">'+esc(txt)+'</text>';
    let content='<svg role="img" aria-label="舞台平面图，后场在上，观众席在下" viewBox="0 0 680 428" xmlns="http://www.w3.org/2000/svg" font-family="Arial, Noto Sans CJK SC, sans-serif"><title>舞台平面图 · '+esc(s.name)+'</title><defs><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M-1 1L1 -1M0 7L7 0M6 8L8 6" fill="none" stroke="#b8bbab" stroke-width="1.5"/></pattern></defs>';
    content+=label(340,19,'后场   /   UPSTAGE',13);
    content+='<rect x="'+ox+'" y="'+oy+'" width="'+unit*s.width+'" height="'+unit*s.depth+'" fill="#f8f7ed" stroke="#475a50" stroke-width="3"/>';
    const gridStep=Math.max(1,Math.ceil(13/unit));
    for(let n=gridStep;n<s.width;n+=gridStep)content+='<path d="M'+x(n)+' '+oy+'V'+y(s.depth)+'" stroke="#d6d9ca"/>';
    for(let n=gridStep;n<s.depth;n+=gridStep)content+='<path d="M'+ox+' '+y(n)+'H'+x(s.width)+'" stroke="#d6d9ca"/>';
    content+='<path d="M'+x(s.width/2)+' '+oy+'V'+y(s.depth)+'" stroke="#9ca89c" stroke-dasharray="5 5"/>';
    for(let n=0;n<=s.width;n+=gridStep*2)content+=label(x(n),y(s.depth)+20,n,opts.compact?19:11);
    for(let n=0;n<=s.depth;n+=gridStep*2)content+=label(ox-10,y(n)+5,n,opts.compact?19:11,'#44554d','end');
    for(const r of s.sets){
      content+='<rect x="'+x(r.x)+'" y="'+y(r.y)+'" width="'+unit*r.w+'" height="'+unit*r.h+'" fill="url(#hatch)" stroke="#777d6b" stroke-width="1.6"/>';
      content+=label(x(r.x+r.w/2),y(r.y+r.h/2)+4,short(r.name),opts.compact?18:12,'#303d31');
    }
    s.actors.forEach((a,i)=>{
      if(opts.solo!==undefined&&i!==opts.solo)return;
      const c=color(i);
      a.marks.forEach((k,j)=>{
        if(j===0)return;
        const p=a.marks[j-1],dx=x(k.x)-x(p.x),dy=y(k.y)-y(p.y),length=Math.hypot(dx,dy);
        if(!length)return;
        const midX=x(p.x)+dx*.64,midY=y(p.y)+dy*.64;
        content+='<line x1="'+x(p.x)+'" y1="'+y(p.y)+'" x2="'+x(k.x)+'" y2="'+y(k.y)+'" stroke="'+c+'" stroke-width="2.5" stroke-dasharray="7 5"/>';
        content+='<path d="M-7 -4L0 0L-7 4" transform="translate('+midX+' '+midY+') rotate('+Math.atan2(dy,dx)*180/Math.PI+')" fill="none" stroke="'+c+'" stroke-width="2.4"/>';
      });
      for(const [j,k] of a.marks.entries()){
        const last=j===a.marks.length-1&&j>0;
        content+=last?'<rect x="'+(x(k.x)-5)+'" y="'+(y(k.y)-5)+'" width="10" height="10" fill="#f8f7ed" stroke="'+c+'" stroke-width="2"/>':'<circle cx="'+x(k.x)+'" cy="'+y(k.y)+'" r="4.5" fill="#f8f7ed" stroke="'+c+'" stroke-width="2"/>';
      }
    });
    if(opts.hit){const p=opts.hit.point;content+='<circle cx="'+x(p.x)+'" cy="'+y(p.y)+'" r="23" fill="none" stroke="#a13c28" stroke-width="2.5" stroke-dasharray="4 3"/>'}
    // Offset the callouts of nearby performers while leaving their footprints at true coordinates.
    const people=s.actors.map((a,i)=>{const p=Folio.at(a,t);return {a,i,px:x(p.x),py:y(p.y)}})
      .filter(p=>opts.solo===undefined||p.i===opts.solo);
    for(const person of people){
      const {a,i,px,py}=person,c=color(i),foot=unit*a.radius;
      const neighbors=people.filter(q=>Math.hypot(q.px-px,q.py-py)<36);
      const separation=neighbors.length>1,rank=neighbors.indexOf(person);
      const angle=Math.PI+2*Math.PI*rank/neighbors.length;
      const radius=separation?(opts.compact?35:Math.max(14,Math.min(26,foot+8))):0;
      const bx=px+(separation?Math.cos(angle)*radius:0),by=py+(separation?Math.sin(angle)*radius:0);
      const symbol=opts.compact?13:11, r=Math.max(symbol,Math.min(25,foot));
      const left=separation?Math.cos(angle)<-.1:bx>530;
      const labelX=bx+(left?-1:1)*(r+7),labelY=by-4;
      content+='<g data-actor="'+i+'"><title>'+esc(a.name+' · '+fmt((px-ox)/unit)+', '+fmt((py-oy)/unit)+' m')+'</title>';
      if(separation)content+='<circle cx="'+px+'" cy="'+py+'" r="'+foot+'" fill="none" stroke="'+c+'" stroke-width="1.4"/><path d="M'+px+' '+py+'L'+bx+' '+by+'" stroke="'+c+'" stroke-width="2"/>';
      content+='<circle cx="'+bx+'" cy="'+by+'" r="'+Math.max(18,r+3)+'" fill="transparent"/><circle cx="'+bx+'" cy="'+by+'" r="'+r+'" fill="'+c+'" stroke="#fffdf1" stroke-width="2"/>'+label(bx,by+5,code(i),opts.compact?17:13,'white')+'</g>';
      content+=label(labelX,labelY,short(a.name),opts.compact?20:14,c,left?'end':'start');
    }
    const scale=unit<18?5:1;
    content+='<path d="M48 397v7h'+unit*scale+'v-7" fill="none" stroke="#40554a" stroke-width="2"/>'+label(48,420,scale+' m',opts.compact?18:12,'#40554a','start')+label(340,410,'▼   观 众 席   /   AUDIENCE',opts.compact?19:14);
    return content+'</svg>';
  }
  function pageRoute(s,a,i,start){
    // Keep the preceding mark as a handover when a role continues onto a new sheet.
    const first=Math.max(0,start-1),marks=a.marks.slice(first,start+4);
    const actors=s.actors.slice();actors[i]={...a,marks};
    let drawing=stage({...s,actors},marks[0].t,{solo:i});
    const {ox,oy,unit}=layout(s),places=new Map();
    marks.forEach((k,n)=>{
      const key=k.x+','+k.y;
      if(!places.has(key))places.set(key,{x:k.x,y:k.y,numbers:[]});
      places.get(key).numbers.push(first+n+1);
    });
    const labels=[...places.values()].map(p=>{
      const px=ox+unit*p.x,py=oy+unit*p.y;
      return '<text x="'+px+'" y="'+(py+(py<65?24:-18))+'" text-anchor="middle" font-size="15" font-weight="bold" stroke="#fffdf4" stroke-width="4" paint-order="stroke" fill="'+color(i)+'">'+p.numbers.join(' / ')+'</text>';
    }).join('');
    return drawing.replace('</svg>',labels+'</svg>');
  }
  function printable(book){
    const sheets=[];
    book.scenes.forEach((s,si)=>{
      const hits=Folio.analyze(s);
      const title='<div class="mast">走台册　 BLOCKING FOLIO</div><h1>'+esc(book.title)+'</h1><h2>第 '+(si+1)+' 场 · '+esc(s.name)+'</h2>';
      const dims='<p>舞台 '+fmt(s.width)+' × '+fmt(s.depth)+' m　·　坐标原点为图上左后角，X 向右，Y 向观众。</p>';
      const warning=hits.length?'<ol>'+hits.map(h=>'<li>'+esc(s.actors[h.i].name)+' × '+esc((h.type==='actor'?s.actors:s.sets)[h.j].name)+'　'+fmt(h.start)+'–'+fmt(h.end)+' s　最近 '+fmt(h.time)+' s，间距 '+fmt(h.dist)+' m</li>').join('')+'</ol>':'<p>本场未检出重叠。</p>';
      sheets.push('<section>'+title+dims+stage(s,0)+'<p>图中字母对应演员，圆点为定点，空心方块为终点，箭头指走向。</p><p>'+s.actors.map((a,i)=>code(i)+'　'+esc(a.name)).join('　/　')+'</p><h3>布景记录</h3><p>'+ (s.sets.map(r=>esc(r.name)+'　('+fmt(r.x)+', '+fmt(r.y)+') m · '+fmt(r.w)+' × '+fmt(r.h)+' m').join('　/　')||'无布景')+'</p><h3>走位复核</h3>'+warning+'</section>');
      s.actors.forEach((a,i)=>{
        for(let k=0;k<a.marks.length;k+=4){
          const rows=a.marks.slice(k,k+4).map((m,n)=>'<tr><td>'+ (k+n+1)+'</td><td>'+fmt(m.t)+'</td><td>'+fmt(m.x)+', '+fmt(m.y)+'</td><td>'+esc(m.cue||'—')+'</td></tr>').join('');
          sheets.push('<section>'+title+'<h3>'+code(i)+'　'+esc(a.name)+'　·　定点 '+(k+1)+'–'+Math.min(k+4,a.marks.length)+'</h3>'+dims+pageRoute(s,a,i,k)+'<p>图上数字对应定点顺序，斜线分隔同址定点。实心字母为本段起点，方块为本段终点。身位半径 '+fmt(a.radius)+' m。</p><table><thead><tr><th>点</th><th>秒</th><th>坐标 / m</th><th>对白提示</th></tr></thead><tbody>'+rows+'</tbody></table></section>');
        }
      });
    });
    return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(book.title)+' · 走台册打印图册</title><style>@page{size:A4;margin:14mm}*{box-sizing:border-box}body{margin:auto;max-width:190mm;font:14px/1.5 Arial,"Noto Sans CJK SC",sans-serif;color:#233c36}section{padding:5mm;break-before:page}section:first-of-type{break-before:auto}h1,h2,h3,p{margin:.3em 0;overflow-wrap:anywhere}h1{font-size:29px}h2{font-size:19px}.mast{font:bold 12px monospace;letter-spacing:.1em;border-bottom:2px solid #245447;padding-bottom:6px}svg{display:block;width:100%;max-height:95mm;background:#eff0e7}table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #aaa;padding:4px;overflow-wrap:anywhere}td:last-child{width:56%}tr{break-inside:avoid}button{margin:1em;padding:8px 16px}@media print{button{display:none}section{padding:0}}</style><button onclick="window.print()">打印 / 另存为 PDF</button>'+sheets.join('')+'</html>';
  }
  return {stage,layout,printable,esc,fmt,code,color};
})();
