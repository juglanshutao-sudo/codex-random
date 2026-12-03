'use strict';
const $=id=>document.getElementById(id);
const T=Typesetter, clone=structuredClone, ns='http://www.w3.org/2000/svg';
const style=document.createElement('style');
const face="@font-face{font-family:'Vessel Serif';src:url("+vesselFont+") format('woff');font-display:swap}";
style.textContent=face;document.head.append(style);
const key='inside-the-letter/1', back=[], forward=[];
let returnY=null;
let doc=clone(Works[0]), editing=false, draft=null, pick=[0,0], drag=null, result, lastGroup=null, timer;
try {const old=localStorage.getItem(key); if(old) doc=T.validate(JSON.parse(old));} catch(e){}
function notice(msg){$('notice').textContent=msg;clearTimeout(timer);timer=setTimeout(()=>$('notice').textContent='',4600);}
function saveLocal(){try{localStorage.setItem(key,JSON.stringify(doc));}catch(e){notice('本机未保存。可在工程文件中下载备份。');}}
function change(next,group=null) {
  try{next=T.validate(next);}catch(e){notice(e.message);return false;}
  if(JSON.stringify(doc)===JSON.stringify(next))return true;
  if(!group||lastGroup!==group){back.push(clone(doc));if(back.length>80)back.shift();}
  lastGroup=group;forward.length=0;doc=next;saveLocal();render();return true;
}
function history(source,target){
  if(!source.length)return;target.push(clone(doc));doc=source.pop();lastGroup=null;draft=null;pick=[0,0];saveLocal();render();
}
function svg(tag,attrs={},label){
  const el=document.createElementNS(ns,tag);
  Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));if(label!==undefined)el.textContent=label;return el;
}
const path=polys=>polys.map(p=>p.map(([x,y],i)=>(i?'L':'M')+x+' '+y).join(' ')+'Z').join(' ');
const serif="'Vessel Serif','Noto Serif CJK SC','Songti SC',SimSun,serif";
function letter(g,x,y,str,attrs={}){g.append(svg('text',{x,y,...attrs},str));}
const measure=document.createElement('canvas').getContext('2d');
function boundedText(str,px,family,max,spacing=0,weight=400){
  measure.font=weight+' '+px+'px '+family;
  const width=measure.measureText(str).width+spacing*T.units(str).length;
  return width>max?{textLength:max,lengthAdjust:'spacingAndGlyphs'}:{};
}
function printable(value,paragraph){
  // PDF page feeds become deliberate paragraph boundaries. Replace other non-XML
  // scalars visibly before they can diverge from the stored and printed text.
  return value.replace(/\r\n?|\f/g,paragraph?'\n':' ').replace(/[\u0000-\u0008\u000b\u000e-\u001f\ufffe\uffff]|[\ud800-\udfff]/gu,'�');
}
function illustration(target,live) {
  target.replaceChildren();
  const g=svg('g',{'font-family':serif,fill:'#183f36'});
  target.append(svg('title',{},doc.title),svg('desc',{},doc.text),g);
  g.append(svg('rect',{width:600,height:530,fill:'#faf8e9'}));
  // All marks belong to the print. Only the red vertex overlay is an editor layer.
  g.append(svg('path',{d:'M32 33h536M32 483h536',stroke:'#738977','stroke-width':.8,fill:'none'}));
  letter(g,34,62,doc.subtitle,{'font-family':'Arial,sans-serif','font-size':12,'letter-spacing':2.1,'font-weight':600,...boundedText(doc.subtitle,12,'Arial,sans-serif',416,2.1,600)});
  letter(g,32,112,doc.title,{'font-size':43,...boundedText(doc.title,43,serif,440)});
  letter(g,566,62,'器 形 诗 谱',{'text-anchor':'end','font-size':14,fill:'#934328'});
  g.append(svg('rect',{x:530,y:82,width:35,height:35,rx:1,fill:'#a64b32'}));
  letter(g,547.5,107,'器',{'text-anchor':'middle','font-size':23,fill:'#fff7e5'});
  const art=svg('g',{transform:'translate(63 130) scale(0.97)'});if(live)art.id='art';g.append(art);
  art.append(svg('path',{d:path(doc.polys),'fill-rule':'evenodd',fill:'#e5e9d6',stroke:'#8d9c7e','stroke-width':.8}));
  const textGroup=svg('g',{'aria-label':'已排诗文','font-size':doc.size*.88,'text-anchor':'middle','xml:space':'preserve'});
  for(const r of result.runs){
    const row=svg('text',{y:r.top+doc.size*.82});
    r.part.forEach((ch,j)=>row.append(svg('tspan',{x:r.x+(j+.5)*doc.size},ch)));
    textGroup.append(row);
  }
  art.append(textGroup);
  letter(g,34,508,'字 中 的 器 物',{'font-size':12});
  letter(g,566,507,'INSIDE THE LETTER',{'text-anchor':'end','font-family':'Arial,sans-serif','letter-spacing':1.6,'font-size':10});
  if(!live||!editing)return;
  art.append(svg('rect',{x:0,y:0,width:480,height:360,fill:'transparent',stroke:'#be785f','stroke-width':.55,'stroke-dasharray':'3 5'}));
  if(draft){
    if(draft.points.length)art.append(svg('polyline',{points:draft.points.map(v=>v.join(',')).join(' '),stroke:'#a94126','stroke-width':2,fill:'none'}));
    draft.points.forEach(([cx,cy])=>art.append(svg('circle',{cx,cy,r:4,fill:'#a94126'})));
  }else{
    doc.polys.forEach((poly,k)=>poly.forEach(([cx,cy],i)=>{
      const selected=k===pick[0]&&i===pick[1];
      art.append(svg('circle',{cx,cy,r:selected?5.6:3.8,fill:selected?'#ad482d':'#fff9e8',stroke:'#a34930','stroke-width':1.4}));
      art.append(svg('circle',{cx,cy,r:8,fill:'transparent','data-node':k+','+i}));
    }));
  }
}
function value(id,v){if($(id).value!==String(v))$(id).value=v;}
function render(){
  result=T.layout(doc);illustration($('paper'),true);$('paper').classList.toggle('editing',editing);$('paper').classList.toggle('drawing',!!draft);
  $('undo').disabled=!back.length;$('redo').disabled=!forward.length;
  value('preset',Works.findIndex(p=>JSON.stringify(T.validate(p))===JSON.stringify(T.validate(doc))));
  value('subtitle',doc.subtitle);value('title',doc.title);value('poem',doc.text);value('size',doc.size);value('leading',doc.leading);value('order',doc.order);
  $('sizeval').textContent=doc.size+' u';$('leadval').textContent=doc.leading+' u';$('length').textContent=result.total+' 字素';
  $('fit-indicator').textContent=result.overflow?'有待排尾稿':doc.text?'原文已排完':'等待诗文';$('fit-indicator').className=result.overflow?'warn':'';
  $('counts').textContent=result.placed+' / '+result.total+' 字素 · '+(doc.polys.length-1)+' 孔';
  $('overflow-label').textContent='待排尾稿 · '+(result.total-result.placed)+' 字素'+(result.relaxed?' · '+result.relaxed+' 处避头尾放宽':'');
  $('tail').textContent=result.overflow||'全文已排入。';$('export').disabled=!!result.overflow||!doc.text||!!draft;
  const pending=result.total-result.placed;
  $('export-note').textContent=pending?'先排完剩余 '+pending+' 个字素，再导出印刷稿。':draft?'完成或退出绘制后可导出。':'';
  $('jump-text').textContent=(pending?'待排 '+pending+' 字素':'已排 '+result.placed+' 字素')+' · 查看校样 ↑';
  $('export').title=result.overflow?'先适配字号或扩大轮廓，使原文全部排入。':'下载带可选文字的完整印刷版';
  $('geometry').hidden=!editing;$('proof').setAttribute('aria-pressed',String(!editing));$('shape').setAttribute('aria-pressed',String(editing));
  $('finish').disabled=!draft||draft.points.length<3;$('cancel').disabled=!draft;$('hole').disabled=!!draft;$('outline').disabled=!!draft;
  $('draw-guide').textContent=draft?(draft.kind==='outer'?'新外缘会替换原轮廓与孔。':'新孔须在外缘内。')+' 在虚线框内点选顶点，至少三点后完成。已选 '+draft.points.length+' 点。':'在纸上拖动顶点，或选择顶点并用方向键微调。';
  $('coords').hidden=!draft;
  if(!doc.polys[pick[0]]?.[pick[1]])pick=[0,0];
  const menu=$('node');menu.replaceChildren();doc.polys.forEach((p,k)=>p.forEach((v,i)=>menu.add(new Option((k?'孔 '+k:'外缘')+' · '+(i+1),k+','+i))));
  menu.value=pick.join(',');menu.disabled=!!draft;
  $('del-hole').disabled=!!draft||!pick[0];$('del-node').disabled=!!draft||doc.polys[pick[0]].length<=3;$('add-node').disabled=!!draft||doc.polys[pick[0]].length>=96;
  document.querySelectorAll('[data-x]').forEach(b=>b.disabled=!!draft);
}
function setMode(v){editing=v;draft=null;lastGroup=null;render();}
$('proof').onclick=()=>setMode(false);$('shape').onclick=()=>setMode(true);
$('undo').onclick=()=>history(back,forward);$('redo').onclick=()=>history(forward,back);
$('preset').onchange=e=>{const n=Number(e.target.value);if(n<0)return;draft=null;pick=[0,0];change(clone(Works[n]));};
for(const [id,k] of [['subtitle','subtitle'],['title','title'],['poem','text'],['size','size'],['leading','leading'],['order','order']]){
  const el=$(id);el.oninput=e=>{
    if(e.isComposing)return;
    if(k==='title'&&!el.value.trim()) return;
    const isText=['text','title','subtitle'].includes(k),original=el.value;
    const v=isText?printable(original,k==='text'):['size','leading'].includes(k)?Number(original):original;
    if(isText&&v!==original)el.value=v;
    if(!change({...doc,[k]:v},id))render();
    if(isText&&v!==original)notice('已将分页转为换行或空格，其他无效控制符显示为替代字符。');
  };
  el.oncompositionend=()=>el.oninput({});el.onblur=()=>{lastGroup=null;if(k==='title'&&!el.value.trim()){el.value=doc.title;notice('题名不能为空，已恢复题名。');}};
}
$('fit').onclick=()=>{
  let n=26;while(n>6&&T.layout({...doc,size:n}).overflow)n--;change({...doc,size:n});
  notice(result.overflow?'最小字号仍有尾稿，请扩大外缘或调整行间距。':'全文已排入，字号 '+n+' u。');
};
function begin(kind){draft={kind,points:[]};render();}
$('outline').onclick=()=>begin('outer');$('hole').onclick=()=>begin('hole');$('cancel').onclick=()=>{draft=null;render();};
function append(v){if(!draft||!v.every(Number.isFinite)||v[0]<0||v[0]>480||v[1]<0||v[1]>360)return notice('请在 480 × 360 的虚线框内选点。');if(draft.points.length>=96)return notice('已到 96 点上限。');draft.points.push(v);render();}
$('add-coordinate').onclick=()=>append([$('cx').valueAsNumber,$('cy').valueAsNumber]);
$('finish').onclick=()=>{const p=clone(doc);p.polys=draft.kind==='outer'?[draft.points]:[...p.polys,draft.points];if(change(p)){draft=null;pick=[p.polys.length-1,0];render();}};
$('node').onchange=e=>{pick=e.target.value.split(',').map(Number);render();};
function updatePoly(edit){const p=clone(doc);edit(p.polys,p.polys[pick[0]],pick[1]);change(p);}
$('del-hole').onclick=()=>updatePoly(polys=>polys.splice(pick[0],1));
$('del-node').onclick=()=>updatePoly((_,poly,i)=>poly.splice(i,1));
$('add-node').onclick=()=>updatePoly((_,poly,i)=>{const a=poly[i],b=poly[(i+1)%poly.length];poly.splice(i+1,0,[(a[0]+b[0])/2,(a[1]+b[1])/2]);});
function nudge(x,y){if(editing&&!draft)updatePoly((_,p,i)=>p[i]=[p[i][0]+x,p[i][1]+y]);}
document.querySelectorAll('[data-x]').forEach(b=>b.onclick=()=>nudge(+b.dataset.x,+b.dataset.y));
function position(e){const m=$('art').getScreenCTM().inverse(),pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(m);return [Math.round(pt.x),Math.round(pt.y)];}
$('paper').onpointerdown=e=>{
  if(!editing||e.button!==0)return;
  if(draft){append(position(e));return;}
  const node=e.target.dataset.node;if(!node)return;
  pick=node.split(',').map(Number);drag={original:clone(doc),id:e.pointerId,invalid:false};
  $('paper').setPointerCapture(e.pointerId);render();
};
$('paper').onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return;const p=clone(doc);p.polys[pick[0]][pick[1]]=position(e);
  try{T.validateShapes(p.polys);doc=p;drag.invalid=false;render();}catch(err){drag.invalid=true;}
};
function endDrag(cancel){
  if(!drag)return;const d=drag;drag=null;
  const final=doc;doc=d.original;if(!cancel&&!d.invalid)change(final);else if(d.invalid)notice('越界或交叉，已恢复原顶点。');render();
}
$('paper').onpointerup=()=>endDrag(false);$('paper').onpointercancel=()=>endDrag(true);
document.addEventListener('keydown',e=>{
  if(e.isComposing||$('file-dialog').open)return;
  const typing=['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName);
  if(!typing&&(e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='z'){e.preventDefault();e.shiftKey?history(forward,back):history(back,forward);}
  if(editing&&draft&&e.key==='Escape'){draft=null;render();}
  if(editing&&!draft&&!typing&&['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const dirs={ArrowUp:[0,-2],ArrowDown:[0,2],ArrowLeft:[-2,0],ArrowRight:[2,0]};nudge(...dirs[e.key]);}
});
function download(name,mime,content){
  const u=URL.createObjectURL(new Blob([content],{type:mime})),a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),10000);
}
$('files').onclick=()=>$('file-dialog').showModal();
$('save').onclick=()=>download(doc.title+'.json','application/json',JSON.stringify(doc,null,2));
$('read').onclick=()=>download(doc.title+'.txt','text/plain;charset=utf-8',doc.text);
$('open').onclick=()=>$('file-input').click();
$('file-input').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>1000000)throw Error('工程文件超过 1 MB。');const raw=JSON.parse(await f.text());
  let normalized=false;
  for(const k of ['text','title','subtitle'])if(typeof raw?.[k]==='string'){
    const updated=printable(raw[k],k==='text');normalized=normalized||updated!==raw[k];raw[k]=updated;
  }
  const p=T.validate(raw);draft=null;pick=[0,0];change(p);$('file-dialog').close();notice(normalized?'已打开工程，分页与控制符已规范化。':'已打开工程。');}catch(err){$('file-dialog').close();notice('打开失败：'+err.message);}
  e.target.value='';
};
$('export').onclick=()=>{
  if(result.overflow||!doc.text||draft)return;
  const target=svg('svg',{xmlns:ns,viewBox:'0 0 600 530',width:'180mm',height:'159mm',role:'img','xml:lang':'zh-CN'});
  illustration(target,false);target.append(svg('metadata',{},vesselFontLicense));target.insertBefore(svg('style',{},face),target.firstChild);
  download(doc.title+'.svg','image/svg+xml',new XMLSerializer().serializeToString(target));notice('已导出完整印刷 SVG。');
};
$('jump-paper').onclick=()=>{
  returnY=window.scrollY;$('jump-back').hidden=false;
  document.querySelector('.canvas-heading').scrollIntoView({block:'start'});
};
$('jump-back').onclick=()=>{$('jump-back').hidden=true;if(returnY!==null)window.scrollTo(0,returnY);returnY=null;};
new IntersectionObserver(([entry])=>{
  $('jump-paper').hidden=entry.isIntersecting||entry.boundingClientRect.bottom>0;
}).observe($('paper'));
document.fonts.ready.then(()=>{illustration($('paper'),true);});
render();
