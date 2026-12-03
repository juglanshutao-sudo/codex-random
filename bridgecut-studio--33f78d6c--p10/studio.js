'use strict';
const G=BridgeGeometry, {W,H,SCALE}=G, $=id=>document.getElementById(id);
const art=$('art'), ctx=art.getContext('2d',{willReadFrequently:true});
const KEY='bridgecut.sheet.v1', NS='http://www.w3.org/2000/svg';
let design, mask, audit, span, selected=-1, mode='inspect', view='draft', width=2.5;
let pending=null, replacement=-1, stroke=null, cursor=null, keyboard=false;
let history=[], future=[], protectedDraft=null, probe=null;
const MAX_DESIGN_BYTES=3_000_000;
const hints={
  inspect:'浅橙区域会在切割后脱落。圈中标出建议桥位，局部图显示两端。',
  bridge:'点两处纸面，跨过镂空搭桥。按 Esc 取消起点。',
  cut:'拖动刻除纸面，保留 2.5 mm 外框。方向键移动，空格落笔。',
  paper:'拖动填回纸面。方向键移动，空格落笔。'
};
function notify(msg=''){ $('notice').textContent=msg; }
function fileData(sheet,bridges,brushWidth){
  return {format:'bridgecut/1',w:W,h:H,cellMM:SCALE,id:sheet.id,name:sheet.name,latin:sheet.latin,
    rows:Array.from({length:H},(_,y)=>sheet.base.subarray(y*W,(y+1)*W).join('')),bridges,width:brushWidth};
}
function pack(){return fileData(design,structuredClone(design.bridges),width);}
function serialize(sheet=design,bridges=sheet.bridges,brushWidth=width){
  return JSON.stringify(fileData(sheet,bridges,brushWidth));
}
function withinLimit(text){return new Blob([text]).size<=MAX_DESIGN_BYTES;}
function canEdit(bridges,brushWidth=width){
  if(withinLimit(serialize(design,bridges,brushWidth)))return true;
  notify('本次更改会使工程超过 3 MB，已保留原设计。可先保存副本，再减少桥位或分次搭桥。');
  return false;
}
function decode(raw){
  if(raw?.format!=='bridgecut/1'||raw.w!==W||raw.h!==H||raw.cellMM!==SCALE
    || typeof raw.name!=='string'||!raw.name.trim()||raw.name.length>100
    || typeof raw.latin!=='string'||raw.latin.length>120
    ||!Array.isArray(raw.rows)||raw.rows.length!==H||raw.rows.some(r=>typeof r!=='string'||r.length!==W||/[^01]/.test(r))
    ||!Array.isArray(raw.bridges)) throw Error('文件格式或画板尺寸不符。');
  const base=Uint8Array.from(raw.rows.join(''),Number);
  if(base.some((v,i)=>v&&!G.inside(i%W,Math.floor(i/W))))throw Error('设计包含穿出外框的切口。');
  const pt=p=>p&&Number.isInteger(p.x)&&Number.isInteger(p.y)&&p.x>=0&&p.x<W&&p.y>=0&&p.y<H;
  const validWidth=v=>typeof v==='number'&&v>=1&&v<=6&&Number.isInteger(v*2);
  if(!validWidth(raw.width)||raw.bridges.some(b=>!b||!pt(b.a)||!pt(b.b)||!validWidth(b.width)))throw Error('桥位或宽度无效。');
  return {id:Specimens.some(s=>s.id===raw.id)||raw.id==='blank'?raw.id:'custom',
    name:raw.name,latin:raw.latin,base,bridges:raw.bridges.map(b=>({a:{x:b.a.x,y:b.a.y},b:{x:b.b.x,y:b.b.y},width:b.width}))};
}
function storageStatus(message){
  $('storageMessage').textContent=message;$('storageStatus').hidden=!message;
  $('recoverDraft').hidden=$('replaceDraft').hidden=protectedDraft===null;
}
function autosave(){
  if(protectedDraft!==null)return;
  try{localStorage.setItem(KEY,serialize());storageStatus('');}
  catch{storageStatus('未能自动保存此次更改。请用「保存设计」下载当前工程；已有草稿保留。');}
}
function remember(){history.push(pack());if(history.length>24)history.shift();future=[];}
function unset(){selected=-1;replacement=-1;pending=null;stroke=null;cursor=null;keyboard=false;}
function loadSpec(id){
  const s=Specimens.find(s=>s.id===id);
  design={id:s?.id||'blank',name:s?.name||'空白纸',latin:s?.latin||'Blank sheet',base:s?fromSpecimen(s):new Uint8Array(W*H),bridges:[]};
  SheetWindow.reset();probe=null;unset();mode='inspect';view='draft';
}
function refresh(save=false){
  mask=G.compose(design.base,design.bridges);audit=G.analyze(mask);span=G.suggestion(audit);
  $('name').textContent=design.name;$('latin').textContent=design.latin;
  const prev=$('presets').querySelector('option[value=custom]');if(prev) prev.remove();
  if(design.id==='custom') $('presets').add(new Option('导入图稿','custom'));
  $('presets').value=design.id;
  $('count').textContent=String(audit.islands).padStart(2,'0');
  $('status').textContent=audit.islands?'待连孤岛':'纸面已连通';
  const opening=mask.reduce((n,v)=>n+v,0);
  $('area').textContent='镂空占纸面 '+(opening*100/mask.length).toFixed(1)+'%';
  $('apply').disabled=!span;$('all').disabled=!span;$('export').disabled=!!audit.islands||!opening;
  $('export').title=audit.islands?'先连接所有孤岛':!opening?'请先刻出图案':'导出封闭镂空轮廓';
  $('undo').disabled=!history.length;$('redo').disabled=!future.length;
  $('widthLabel').textContent=selected>=0?'修改第 '+(selected+1)+' 桥宽':mode==='cut'||mode==='paper'?'笔触宽度':'新桥宽度';
  const w=design.bridges[selected]?.width??width;
  $('width').value=w;$('widthOut').textContent=w.toFixed(1)+' mm';
  $('bridgeCount').textContent=design.bridges.length;
  $('bridges').replaceChildren();
  if(!design.bridges.length) $('bridges').textContent='暂无纸桥';
  design.bridges.forEach((b,i)=>{
    const el=document.createElement('button');
    el.textContent=String(i+1).padStart(2,'0')+' · '+b.width.toFixed(1)+' mm';
    el.setAttribute('aria-pressed',i===selected);
    el.onclick=()=>{unset();selected=i;mode='inspect';view='draft';
      if(SheetWindow.scale>1)SheetWindow.focus(midpoint(b));refresh();};
    $('bridges').append(el);
  });
  $('editing').hidden=selected<0;
  $('cutKey').hidden=view==='print';$('printKey').hidden=view!=='print';
  $('suggestion').hidden=!span||view==='print';
  if(span && view==='draft'){
    const length=Math.hypot(span.a.x-span.b.x,span.a.y-span.b.y)*SCALE;
    $('spanInfo').textContent='两端相距 '+length.toFixed(1)+' mm';
  }
  $('draft').setAttribute('aria-pressed',view==='draft');$('print').setAttribute('aria-pressed',view==='print');
  $('modeLabel').textContent=view==='draft'?'CUTTING PROOF':'INK PROOF';
  document.querySelectorAll('[data-tool]').forEach(b=>b.setAttribute('aria-pressed',view==='draft'&&b.dataset.tool===mode));
  $('hint').textContent=view==='print'?'印样显示油墨穿过镂空后留下的图案。':pending?'起点已定，再点另一处纸面完成搭桥。':replacement>=0?'重画第 '+(replacement+1)+' 桥，两次点击设定新端点。':hints[mode];
  paint();if(save)autosave();
}
const colors={paper:[250,242,224],cut:[41,53,46],island:[237,177,134],ink:[143,60,43],ground:[249,238,213]};
function paint(){
  const img=ctx.createImageData(W,H);
  for(let i=0;i<mask.length;i++){
    const c=view==='print'?(mask[i]?colors.ink:colors.ground):mask[i]?colors.cut:audit.groups[i]>0?colors.island:colors.paper;
    img.data[i*4]=c[0];img.data[i*4+1]=c[1];img.data[i*4+2]=c[2];img.data[i*4+3]=255;
  }
  ctx.putImageData(img,0,0);SheetWindow.render();
  const overlay=$('overlay');overlay.replaceChildren();
  const target=$('target');
  target.hidden=!(span && view==='draft' && mode==='inspect' && selected<0);
  if(view==='print')return;
  if(span){
    const mx=(span.a.x+span.b.x+1)/2, my=(span.a.y+span.b.y+1)/2;
    const at=SheetWindow.screen({x:mx,y:my});
    target.hidden=target.hidden||at.x<0||at.x>1||at.y<0||at.y>1;
    target.style.left=(at.x*100)+'%'; target.style.top=(at.y*100)+'%';
    target.classList.toggle('reverse',at.x>.58);target.classList.toggle('low',at.y<.12);
    const lens=$('detailArt').getContext('2d'), cw=lens.canvas.width, ch=lens.canvas.height;
    const scale=Math.min(10,(cw-22)/(Math.abs(span.a.x-span.b.x)||1),(ch-18)/(Math.abs(span.a.y-span.b.y)||1));
    lens.fillStyle='#faf2e0';lens.fillRect(0,0,cw,ch);
    lens.save();lens.imageSmoothingEnabled=false;
    lens.translate(cw/2-mx*scale,ch/2-my*scale);lens.scale(scale,scale);lens.drawImage(art,0,0);
    lens.restore();
    const loc=p=>[cw/2+(p.x+.5-mx)*scale,ch/2+(p.y+.5-my)*scale];
    const a=loc(span.a),b=loc(span.b);
    lens.strokeStyle='#a33a24';lens.lineWidth=2;lens.setLineDash([3,2]);lens.beginPath();lens.moveTo(...a);lens.lineTo(...b);lens.stroke();lens.setLineDash([]);
    for(const [point,fill] of [[a,'#fff9e9'],[b,'#9b3923']]){
      lens.beginPath();lens.arc(...point,4,0,2*Math.PI);lens.fillStyle=fill;lens.fill();lens.stroke();
    }
  }
  function svgEl(tag,props){
    const el=document.createElementNS(NS,tag);
    Object.entries(props).forEach(([k,v])=>el.setAttribute(k,v)); overlay.append(el);
  }
  function showBridge(a,b,color,dash){
    const zoom=SheetWindow.scale;
    const radius=Math.min(1.5/zoom,Math.max(.4,Math.hypot(a.x-b.x,a.y-b.y)*.3));
    svgEl('line',{x1:a.x+.5,y1:a.y+.5,x2:b.x+.5,y2:b.y+.5,stroke:'#fffaf0','stroke-width':2.1/zoom});
    svgEl('line',{x1:a.x+.5,y1:a.y+.5,x2:b.x+.5,y2:b.y+.5,stroke:color,'stroke-width':1/zoom,'stroke-dasharray':dash});
    for(const [p,fill] of [[a,'#fff9e9'],[b,color]])svgEl('circle',{cx:p.x+.5,cy:p.y+.5,r:radius,fill,stroke:color,'stroke-width':.42/zoom});
  }
  if(selected>=0){const b=design.bridges[selected];showBridge(b.a,b.b,'#006e6b','none');}
  else if(span&&mode==='inspect')showBridge(span.a,span.b,'#ad432b','2 1.4');
  if(pending)showBridge(pending,cursor||pending,'#006e6b','2 1');
  if(cursor&&(keyboard||pending)) svgEl('circle',{cx:cursor.x+.5,cy:cursor.y+.5,r:2.7,fill:'none',stroke:'#006d74','stroke-width':1});
}
function midpoint(bridge){return {x:(bridge.a.x+bridge.b.x+1)/2,y:(bridge.a.y+bridge.b.y+1)/2};}
$('zoom').onclick=()=>{
  if(SheetWindow.scale>1)SheetWindow.reset();
  else {
    const bridge=design.bridges[selected]||span;
    SheetWindow.focus(selected>=0?midpoint(bridge):probe||(bridge?midpoint(bridge):SheetWindow.centre()),3);
  }
  paint();
};
for(const [button,dx,dy] of [['panLeft',-1,0],['panRight',1,0],['panUp',0,-1],['panDown',0,1]]){
  $(button).onclick=()=>{SheetWindow.pan(dx,dy);paint();};
}
function trackSuggestion(){if(SheetWindow.scale>1&&span){SheetWindow.focus(midpoint(span));paint();}}
function tool(which){unset();mode=which;view='draft';refresh();}
function applySuggestion(){
  if(!span)return;
  const next=design.bridges.concat({a:span.a,b:span.b,width});
  if(!canEdit(next))return;
  remember();unset();design.bridges=next;refresh(true);probe=null;trackSuggestion();notify('已采用建议，剩余 '+audit.islands+' 个孤岛。');
}
$('apply').onclick=applySuggestion;
$('all').onclick=()=>{
  if(!span)return;
  const before=audit.islands, preview=mask.slice(), next=design.bridges.slice();
  let remaining=before, candidate=span;
  // Stage the whole batch so a rejected edit also preserves the undo history.
  for(let i=0;i<64 && candidate;i++){
    next.push({a:candidate.a,b:candidate.b,width});
    G.stroke(preview,candidate.a,candidate.b,width,0);
    const check=G.analyze(preview);
    if(check.islands>=remaining)break;
    remaining=check.islands;candidate=G.suggestion(check);
  }
  if(!canEdit(next))return;
  remember();unset();design.bridges=next;
  refresh(true);probe=null;trackSuggestion();notify('已连接 '+(before-audit.islands)+' 个孤岛。'+(audit.islands?'再次点击可继续批量接桥。':'可切换印样或导出 SVG。'));
};
$('width').oninput=()=>{$('widthOut').textContent=Number($('width').value).toFixed(1)+' mm';};
$('width').onchange=()=>{
  const v=Number($('width').value), next=design.bridges.slice();
  if(selected>=0)next[selected]={...next[selected],width:v};
  const newWidth=selected>=0?width:v;
  if(!canEdit(next,newWidth)){refresh();return;}
  remember();design.bridges=next;width=newWidth;refresh(true);
};
$('move').onclick=()=>{replacement=selected;mode='bridge';pending=null;refresh();};
$('remove').onclick=()=>{if(selected<0)return;remember();design.bridges.splice(selected,1);unset();refresh(true);};
$('draft').onclick=()=>{view='draft';refresh();};
$('print').onclick=()=>{unset();view='print';refresh();};
document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>tool(b.dataset.tool));
function navigate(from,to){
  if(!from.length)return;
  const p=from.at(-1),next=decode(p);to.push(pack());from.pop();if(p.name!==design.name||p.id!==design.id)SheetWindow.reset();probe=null;design=next;width=p.width;unset();refresh(true);notify('已恢复设计状态。');
}
$('undo').onclick=()=>navigate(history,future);$('redo').onclick=()=>navigate(future,history);
$('presets').onchange=e=>{if(e.target.value==='custom')return;remember();loadSpec(e.target.value);refresh(true);notify('已载入原稿，撤销可回到上一设计。');};
function bridgePoint(p){
  const originalMask=replacement>=0?G.compose(design.base,design.bridges.filter((_,i)=>i!==replacement)):mask;
  if(originalMask[p.y*W+p.x]){notify('把端点放在浅色纸面或橙色孤岛上。');return;}
  if(!pending){pending=p;cursor=p;refresh();return;}
  const v=replacement>=0?design.bridges[replacement].width:width;
  if(!G.stroke(originalMask.slice(),pending,p,v,0)){notify('两点之间没有镂空，请换个终点。');return;}
  const b={a:pending,b:p,width:v},next=design.bridges.slice();
  if(replacement>=0)next[replacement]=b;else next.push(b);
  if(!canEdit(next))return;
  remember();design.bridges=next;
  const index=replacement>=0?replacement:design.bridges.length-1;
  unset();selected=index;mode='inspect';refresh(true);notify('桥位已更新。');
}
function pos(e){const r=art.getBoundingClientRect();return {x:Math.max(0,Math.min(W-1,Math.floor((e.clientX-r.left)*W/r.width))),y:Math.max(0,Math.min(H-1,Math.floor((e.clientY-r.top)*H/r.height)))};}
function dab(a,b){
  G.stroke(design.base,a,b,width,mode==='cut'?1:0);refresh();
}
art.onpointerdown=e=>{
  if(view==='print')return;
  art.focus({preventScroll:true});keyboard=false;const p=pos(e);cursor=p;
  if(mode==='bridge'){bridgePoint(p);return;}
  if(mode==='inspect'){
    probe=p;const group=audit.groups[p.y*W+p.x];
    notify(group>0?'孤岛面积 '+(audit.sizes[group]*SCALE*SCALE).toFixed(2)+' mm²。':group===0?'此处已与外框相连。':'此处为镂空。');return;
  }
  remember();art.setPointerCapture(e.pointerId);stroke=p;dab(p,p);
};
art.onpointermove=e=>{
  if(view==='print')return;
  const p=pos(e);cursor=p;keyboard=false;
  if(stroke){dab(stroke,p);stroke=p;}else if(pending)paint();
};
function endStroke(){if(stroke){stroke=null;refresh(true);}}
art.onpointerup=endStroke;art.onpointercancel=endStroke;
art.onkeydown=e=>{
  if(view==='print')return;
  const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(!moves[e.key]&&e.key!==' '&&e.key!=='Enter')return;
  e.preventDefault();keyboard=true;cursor??=SheetWindow.centre();
  const step=e.shiftKey?10:1;
  if(moves[e.key]){const [x,y]=moves[e.key];cursor={x:Math.max(0,Math.min(W-1,cursor.x+x*step)),y:Math.max(0,Math.min(H-1,cursor.y+y*step))};SheetWindow.reveal(cursor);paint();}
  else if(mode==='bridge')bridgePoint({...cursor});
  else if(mode==='cut'||mode==='paper'){remember();dab(cursor,cursor);autosave();}
  else notify(audit.groups[cursor.y*W+cursor.x]>0?'此处是孤岛。':mask[cursor.y*W+cursor.x]?'此处为镂空。':'此处已连接外框。');
};
document.addEventListener('keydown',e=>{
  if($('dialog').open)return;
  if(e.key==='Escape'){unset();mode='inspect';refresh();}
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();e.shiftKey?navigate(future,history):navigate(history,future);}
});
function download(data,mime,name){const u=URL.createObjectURL(new Blob([data],{type:mime})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),3000);}
$('save').onclick=()=>{download(serialize(),'application/json',design.name+'.bridgecut.json');notify('已输出可重新编辑的设计文件。');};
$('export').onclick=()=>{if(audit.islands||!mask.some(Boolean))return;download(G.svg(mask),'image/svg+xml',design.name+'.svg');notify('已输出 108 × 72 mm 的封闭镂空轮廓。');};
function dialog(title,html){
  $('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;$('dialog').showModal();
}
$('help').onclick=()=>dialog('操作指南','<ol><li>选一张原稿，或导入黑白 PNG、JPEG、WebP、P1 PBM。深色部分将镂空。</li><li>用「采用下一条建议」观察一处孤岛如何连回纸面。「搭桥」可依次点击起点与终点。</li><li>点选桥号可修改宽度、重画或移除。用「刻除」「补纸」修订原稿。点画面后按「局部放大 3×」可在该处精修；默认放大建议桥位。箭头按钮移动视窗。</li><li>检查「印样」。孤岛归零后，将 SVG 以 100% 原尺寸导入切割软件，沿黑色填充的边缘切割。外框即纸张尺寸。</li></ol><p>每格 0.5 mm。横、竖桥的直线段按设置宽度输出。斜桥边缘呈台阶，例如 2 mm 的 45° 桥在不同截面约为 1.42–2.12 mm。</p><p>草稿在本机自动保留。「保存设计」可下载备份。方向键定位，Shift 加速，空格或回车落笔，Esc 取消。</p>');
$('close').onclick=()=>$('dialog').close();
$('open').onclick=()=>$('designfile').click();
$('designfile').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try{
    if(file.size>MAX_DESIGN_BYTES)throw Error('文件超过 3 MB。已保留当前设计。');
    const raw=JSON.parse(await file.text()),next=decode(raw);
    if(!withinLimit(serialize(next,next.bridges,raw.width)))throw Error('工程保存后将超过 3 MB。已保留当前设计。');
    remember();SheetWindow.reset();probe=null;design=next;width=raw.width;unset();mode='inspect';view='draft';refresh(true);notify('已重开设计。');
  }catch(err){notify('无法打开设计。'+(err instanceof SyntaxError?'JSON 语法错误。':err.message));}
};
function importCanvas(src,name){
  const cv=document.createElement('canvas');cv.width=W;cv.height=H;
  const c=cv.getContext('2d',{willReadFrequently:true});c.fillStyle='white';c.fillRect(0,0,W,H);
  const fit=Math.min((W-2*G.RIM)/src.width,(H-2*G.RIM)/src.height),w=src.width*fit,h=src.height*fit;
  c.drawImage(src,(W-w)/2,(H-h)/2,w,h);
  const d=c.getImageData(0,0,W,H).data;
  dialog('导入图像','<p>深色像素将镂空。调整阈值后确认。</p><canvas id="importProof" width="216" height="144" style="width:100%;image-rendering:pixelated"></canvas><label for="threshold">明暗阈值 </label><output id="thresholdOut"></output><input id="threshold" type="range" min="1" max="254" value="128" style="width:100%"><button class="primary" id="confirmImport">使用这个图案</button>');
  let base;
  function update(){
    const t=Number($('threshold').value),preview=$('importProof').getContext('2d'),out=preview.createImageData(W,H);
    $('thresholdOut').textContent=t+' / 255';
    base=Uint8Array.from({length:W*H},(_,i)=>Number(G.inside(i%W,Math.floor(i/W))&&.2126*d[4*i]+.7152*d[4*i+1]+.0722*d[4*i+2]<t));
    base.forEach((v,i)=>{out.data.fill(v?36:244,i*4,i*4+3);out.data[4*i+3]=255;});
    preview.putImageData(out,0,0);
  }
  $('threshold').oninput=update;update();
  $('confirmImport').onclick=()=>{
    remember();SheetWindow.reset();probe=null;design={id:'custom',name:name.replace(/\.[^.]+$/,'').slice(0,100)||'导入图稿',latin:'Imported pattern',base,bridges:[]};
    unset();mode='inspect';view='draft';$('dialog').close();refresh(true);notify('已导入并检查图稿。');
  };
}
function pbm(text){
  const toks=text.replace(/#[^\n\r]*/g,' ').trim().split(/\s+/),[magic,ws,hs]=toks;
  const w=Number(ws),h=Number(hs);
  if(magic!=='P1'||!Number.isInteger(w)||!Number.isInteger(h)||w<=0||h<=0||w*h>1e6||w>8192||h>8192||toks.length!==w*h+3||toks.slice(3).some(v=>v!=='0'&&v!=='1'))throw Error('需要有效的 P1 文本 PBM（最多一百万像素）。');
  const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),d=x.createImageData(w,h);
  for(let i=0;i<w*h;i++){d.data.fill(toks[i+3]==='1'?0:255,4*i,4*i+3);d.data[4*i+3]=255;}x.putImageData(d,0,0);return c;
}
$('import').onclick=()=>$('imagefile').click();
$('imagefile').onchange=async e=>{
  const f=e.target.files[0];e.target.value='';if(!f)return;
  try{
    if(f.size>12e6)throw Error('输入上限为 12 MB。');
    if(/\.pbm$/i.test(f.name)){importCanvas(pbm(await f.text()),f.name);return;}
    const im=await createImageBitmap(f);try{importCanvas(im,f.name);}finally{im.close();}
  }catch(err){notify('图像未导入。'+(/decode|image/i.test(err.message)?'请检查图像格式。':err.message));}
};
$('recoverDraft').onclick=()=>{
  if(protectedDraft!==null)download(protectedDraft,'application/json','bridgecut-recovered.bridgecut.json');
};
$('replaceDraft').onclick=()=>{
  if(protectedDraft===null||!confirm('确定用当前设计替换保留的旧草稿？如需原件，请先下载旧草稿。'))return;
  try{localStorage.setItem(KEY,serialize());protectedDraft=null;storageStatus('');}
  catch{storageStatus('替换失败，旧草稿仍然保留。请下载当前设计。');}
};
loadSpec('moth');
try{
  const saved=localStorage.getItem(KEY);
  if(saved!==null){
    try{
      if(!withinLimit(saved))throw Error('旧草稿超过 3 MB。');
      const raw=JSON.parse(saved),next=decode(raw);
      if(!withinLimit(serialize(next,next.bridges,raw.width)))throw Error('旧草稿重新保存后会超过 3 MB。');
      design=next;width=raw.width;
    }catch(err){
      protectedDraft=saved;
      storageStatus('旧草稿无法打开，已暂停自动保存并保留原件。'+(err instanceof SyntaxError?'JSON 语法错误。':err.message));
      notify('已打开示例。可下载原草稿，也可用「保存设计」下载当前工作。');
    }
  }
}catch{storageStatus('浏览器草稿不可用，请使用「保存设计」下载副本。');}
refresh();
