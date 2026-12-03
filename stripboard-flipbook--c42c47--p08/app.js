'use strict';
const $=id=>document.getElementById(id), svg=$('board'),esc=Drawing.esc,copy=v=>JSON.parse(JSON.stringify(v));
let p=copy(boards[0]),back=false,tool='select',pending=null,partDraft=null,mark=null,activeFault=-1,history=[],report,cursor=[0,0];
const storage='stripbook.20261202.v1';let recovered='';
try{const saved=localStorage.getItem(storage);if(saved){p=Strip.validate(JSON.parse(saved));recovered='已恢复本机工程。';}}catch{recovered='本机草稿不可读，已打开示例。';}
const help={select:'点选一个引脚，再点目标孔移动。',wire:'依次点选跨线两端。',cut:'点孔添加切口，再点同孔可恢复铜条。',erase:'点选元件引脚、跨线端点或切口以移除。',part:'点选元件的第一个引脚位置。'};
const rowButton=(id,text,coords)=>'<button data-item="'+esc(id)+'"><b>'+esc(id)+'</b><span>'+esc(text)+'</span><small>'+esc(coords)+'</small></button>';
function message(s){$('msg').textContent=s;}
function showBoard(){
 svg.setAttribute('viewBox','0 0 '+Drawing.width(p)+' '+Drawing.height(p));
 svg.innerHTML=Drawing.board(p,back,{fault:report.faults[activeFault],mark});
 $('coord').textContent=Strip.label(cursor);
}
function viewportNote(){
 const pan=$('pan'),rect=pan.getBoundingClientRect(),matrix=svg.getScreenCTM();
 if(!matrix)return;
 const visible=[];
 for(let x=0;x<p.cols;x++){
  const [a,b]=Drawing.xy(p,back,[x,0]),screen=new DOMPoint(a,b).matrixTransform(matrix);
  if(screen.x>=rect.left+4&&screen.x<=rect.right-4)visible.push(x+1);
 }
 $('viewport-note').textContent=visible.length&&visible.length<p.cols?'可见 '+Math.min(...visible)+'–'+Math.max(...visible)+' 列 / '+p.cols:'';
}
function seek(pos,{focus=false}={}){
 cursor=pos;mark=pos;showBoard();
 const pad=svg.querySelector('[data-pad="'+Strip.key(pos)+'"]');
 if(!pad){message('该坐标没有铜孔。');return;}
 const pan=$('pan'),r=pan.getBoundingClientRect(),dot=pad.getBoundingClientRect(),x=(dot.left+dot.right)/2;
 if(x<r.left+24||x>r.right-24)pan.scrollLeft+=x-(r.left+r.right)/2;
 if(focus){svg.scrollIntoView({block:'nearest'});svg.focus({preventScroll:true});}
 $('find-hole').value=Strip.label(pos);viewportNote();
}
function probeButton(pin){return '<button type="button" data-seek="'+Strip.key(pin.at)+'">'+esc(pin.id)+' · '+Strip.label(pin.at)+'</button>';}
$('pan').onscroll=viewportNote;window.addEventListener('resize',viewportNote);
$('find-form').onsubmit=e=>{
 e.preventDefault();const m=/^([A-X])0?([1-9]|[1-3][0-9]|40)$/.exec(get('find-hole').toUpperCase());
 if(!m)return message('请输入孔号，如 B04。');
 const at=[+m[2]-1,m[1].charCodeAt(0)-65];
 if(at[0]>=p.cols||at[1]>=p.rows)return message('孔号超出这块板的范围。');
 if(!p.strips.some(([y,a,b])=>y===at[1]&&a<=at[0]&&at[0]<=b))return message('该坐标没有铜孔。');
 seek(at,{focus:true});message('已定位 '+Strip.label(at)+'。');
};
document.addEventListener('click',ev=>{
 const b=ev.target.closest('[data-seek]');if(!b)return;
 if($('modal').open)$('modal').close();const at=b.dataset.seek.split(',').map(Number);
 seek(at,{focus:true});message('已定位 '+b.textContent+'。');
});
function draw(note){
 report=Strip.analyze(p);$('title').textContent=p.name;$('front').setAttribute('aria-pressed',!back);$('back').setAttribute('aria-pressed',back);
 $('face').textContent=back?'B / 铜箔面 · 水平镜像':'A / 元件面';$('dim').textContent=p.cols+' × '+p.rows+' 孔  /  '+p.pitch+' mm';
 for(const b of document.querySelectorAll('[data-tool]'))b.setAttribute('aria-pressed',b.dataset.tool===tool);
 $('undo').disabled=!history.length;const count=report.faults.length;
 $('status').className=count?'bad':'';$('status').innerHTML='<i class="dot"></i><b>'+(count?count+' 项冲突':report.nets.length?'网络相符':'未标注网络')+'</b><small>'+report.nets.length+' 个设计网络</small>';
 $('faults').innerHTML=report.faults.map((f,i)=>'<button data-fault="'+i+'" aria-pressed="'+(i===activeFault)+'">'+(f.kind==='short'?'短接 · '+esc(f.nets.join(' / ')):'断开 · '+esc(f.net))+'</button>').join('');
 $('witness').textContent=report.faults[activeFault]?Field.detail(report.faults[activeFault]):count?'点选冲突查看路径或岛上的引脚。':p.parts.length?'所有已标注引脚的物理导通与设计网络一致。':'放入带有网络名的引脚后开始核对。';
 const fault=report.faults[activeFault];
 $('probes').innerHTML=fault?Field.groups(fault).map(probeButton).join(''):'';
 $('parts-count').textContent=p.parts.length+' 件 / '+p.wires.length+' 线';
 $('parts').innerHTML=p.parts.map(c=>rowButton(c.id,c.value,c.pins.map(n=>Strip.label(n.at)).join('·'))).join('')+p.wires.map(w=>rowButton(w.id,'跨线',Strip.label(w.a)+'·'+Strip.label(w.b))).join('');
 showBoard();viewportNote();message(note||help[tool]);
}
function saveLocal(){try{localStorage.setItem(storage,JSON.stringify(p));return '';}catch{return ' 本机草稿空间不可用，请保存工程文件。';}}
function commit(next,note){
 try{Strip.validate(next);}catch(e){message(e.message);return false;}
 history.push(p);if(history.length>70)history.shift();p=next;activeFault=-1;mark=null;pending=null;
 cursor=[Math.min(cursor[0],p.cols-1),Math.min(cursor[1],p.rows-1)];draw(note+saveLocal());return true;
}
function undo(){if(!history.length)return;p=history.pop();pending=null;mark=null;activeFault=-1;cursor=[0,0];draw('已撤销。'+saveLocal());}
function locate(pos){
 for(const c of p.parts){const i=c.pins.findIndex(n=>String(n.at)===String(pos));if(i>=0)return {kind:'part',id:c.id,i};}
 const w=p.wires.find(w=>String(w.a)===String(pos)||String(w.b)===String(pos));
 if(w)return {kind:'wire',id:w.id};
 return null;
}
function nextId(prefix){let n=1;const ids=new Set([...p.parts,...p.wires].map(o=>o.id));while(ids.has(prefix+n))n++;return prefix+n;}
function modal(title,body){$('dialog-title').textContent=title;$('dialog-body').innerHTML=body;if(!$('modal').open)$('modal').showModal();}
const field=(id,name,value,type='text',extra='')=>'<label>'+esc(name)+'<input id="'+id+'" type="'+type+'" value="'+esc(value)+'" required '+extra+'></label>';
function get(id){return $(id).value.trim();}
function err(msg){$('error').textContent=msg;}
function choose(t){pending=null;mark=null;tool=t;draw();}
function draftPart(){
 modal('放置元件','<form id="form">'+field('refid','位号',nextId('R'),'text','maxlength="48"')+field('value','标称值 / 名称','10 kΩ','text','maxlength="48"')+
 '<label>封装<select id="n"><option value="2">双脚元件</option><option value="1">单脚端子</option></select></label>'+field('n1','引脚 1 网络','IN')+field('n2','引脚 2 网络','OUT')+'<p id="error" class="err"></p><button class="primary">在板上放置</button></form>');
 $('n').onchange=()=>{$('n2').disabled=get('n')==='1';};
 $('form').onsubmit=e=>{e.preventDefault();const id=get('refid');if([...p.parts,...p.wires].some(v=>v.id===id))return err('位号已存在');
  partDraft={id,value:get('value'),nets:get('n')==='1'?[get('n1')]:[get('n1'),get('n2')]};$('modal').close();choose('part');};
}
function hit(pos){
 cursor=pos;const item=locate(pos),next=copy(p),k=String(pos);mark=pos;showBoard();
 const pad=p.strips.some(([y,a,b])=>y===pos[1]&&a<=pos[0]&&pos[0]<=b);
 if(!pad)return message('此位置没有铜孔。');
 if(tool==='cut'){const index=next.cuts.findIndex(c=>String(c)===k);if(index<0)next.cuts.push(pos);else next.cuts.splice(index,1);commit(next,'已更新切口 '+Strip.label(pos));return;}
 if(tool==='erase'){
   if(item?.kind==='part')next.parts=next.parts.filter(c=>c.id!==item.id);
   else if(item?.kind==='wire')next.wires=next.wires.filter(w=>w.id!==item.id);
   else if(next.cuts.some(c=>String(c)===k))next.cuts=next.cuts.filter(c=>String(c)!==k);
   else return message('此孔没有可移除的对象。');
   commit(next,'已移除 '+(item?.id||Strip.label(pos)));return;
 }
 if(tool==='select'){
   if(pending){const c=next.parts.find(c=>c.id===pending.id);c.pins[pending.i].at=pos;commit(next,'引脚移至 '+Strip.label(pos));}
   else if(item?.kind==='part'){pending=item;message(item.id+'.'+(item.i+1)+' 在 '+Strip.label(pos)+'，点选目标孔。Esc 取消。');}
   else message(Strip.label(pos)+(item?' · 跨线 '+item.id:' · 孔位'));
   return;
 }
 if(item||p.cuts.some(c=>String(c)===k))return message('端点需要空闲且未切铜的孔。');
 if(tool==='wire'){
   if(!pending){pending=pos;return message('从 '+Strip.label(pos)+' 出发，点选另一端。');}
   next.wires.push({id:nextId('W'),a:pending,b:pos});commit(next,'已放置跨线。');return;
 }
 if(tool==='part'&&partDraft){
   if(!pending&&partDraft.nets.length===2){pending=pos;return message('引脚 1 在 '+Strip.label(pos)+'，点选引脚 2。');}
   const pts=pending?[pending,pos]:[pos];
   next.parts.push({id:partDraft.id,value:partDraft.value,pins:pts.map((at,i)=>({at,net:partDraft.nets[i]}))});
   if(commit(next,'已放置 '+partDraft.id)){choose('select');message('已放置 '+partDraft.id+'。');}
 }
}
function boardPos(e){
 const pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;
 const q=pt.matrixTransform(svg.getScreenCTM().inverse()),x=Math.round((q.x-43)/30),y=Math.round((q.y-43)/30);
 if(x>=0&&x<p.cols&&y>=0&&y<p.rows)return [back?p.cols-1-x:x,y];return null;
}
svg.onclick=e=>{const a=boardPos(e);if(a)hit(a);};
svg.onpointermove=e=>{const a=boardPos(e);if(a)$('coord').textContent=Strip.label(a);};
svg.onkeydown=e=>{
 const v={ArrowRight:[back?-1:1,0],ArrowLeft:[back?1:-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
 if(v){e.preventDefault();cursor=[Math.min(p.cols-1,Math.max(0,cursor[0]+v[0])),Math.min(p.rows-1,Math.max(0,cursor[1]+v[1]))];seek(cursor);}
 if(['Enter',' '].includes(e.key)){e.preventDefault();hit(cursor);}
};
for(const btn of document.querySelectorAll('[data-tool]'))btn.onclick=()=>btn.dataset.tool==='part'?draftPart():choose(btn.dataset.tool);
$('front').onclick=()=>{back=false;draw();if(mark)seek(mark);};$('back').onclick=()=>{back=true;draw();if(mark)seek(mark);};$('undo').onclick=undo;
$('faults').onclick=e=>{const b=e.target.closest('[data-fault]');if(b){activeFault=+b.dataset.fault;draw('已标出对应孔位，点选测点可定位。');seek(Field.groups(report.faults[activeFault])[0].at);}};
$('parts').onclick=e=>{const b=e.target.closest('[data-item]');if(!b)return;const c=p.parts.find(v=>v.id===b.dataset.item);
 if(!c){const w=p.wires.find(v=>v.id===b.dataset.item);seek(w.a);return modal('跨线 '+w.id,'<p>定位焊接端点</p><div class="actions">'+[w.a,w.b].map((at,i)=>probeButton({at,id:w.id+'.'+(i+1)})).join('')+'</div>');}
 seek(c.pins[0].at);modal('编辑 '+c.id,'<form id="form">'+field('value','标称值 / 名称',c.value)+c.pins.map((n,i)=>field('pin'+i,'引脚 '+(i+1)+' · '+Strip.label(n.at),n.net)).join('')+'<p id="error" class="err"></p><button class="primary">应用</button></form><p>定位引脚</p><div class="actions">'+c.pins.map((pin,i)=>probeButton({at:pin.at,id:c.id+'.'+(i+1)})).join('')+'</div>');
 $('form').onsubmit=ev=>{ev.preventDefault();const next=copy(p),target=next.parts.find(v=>v.id===c.id);target.value=get('value');target.pins.forEach((pin,i)=>pin.net=get('pin'+i));try{Strip.validate(next);}catch(ex){return err(ex.message);}commit(next,'已更新 '+c.id);$('modal').close();};};
$('close').onclick=()=>$('modal').close();
$('new').onclick=()=>{modal('新建条板','<form id="form">'+field('name','工程名称','我的条板')+field('cols','列数',16,'number','min="3" max="40"')+field('rows','行数',9,'number','min="3" max="24"')+field('pitch','孔距 / mm',2.54,'number','min="1.27" max="3.81" step="0.01"')+'<p id="error" class="err"></p><button class="primary">建立空板</button></form>');
 $('form').onsubmit=e=>{e.preventDefault();const cols=+get('cols'),rows=+get('rows'),next={format:'stripbook/1',name:get('name'),cols,rows,pitch:+get('pitch'),refs:[[0,0],[cols-2,rows-1]],strips:Array.from({length:rows},(_,y)=>[y,0,cols-1]),parts:[],wires:[],cuts:[],traces:[]};try{Strip.validate(next);}catch(ex){return err(ex.message);}tool='select';back=false;commit(next,'已新建空板。');$('modal').close();};};
$('examples').onchange=e=>{if(e.target.value==='')return;tool='select';back=false;commit(copy(boards[+e.target.value]),'已载入示例。');e.target.value='';};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>1024*1024)throw Error('工程文件超过 1 MiB');const data=Strip.validate(JSON.parse(await f.text()));tool='select';back=false;commit(data,'已打开 '+f.name);}catch(ex){message('打开失败：'+ex.message);}e.target.value='';};
$('save').onclick=()=>Output.download(p.name+'.json',new Blob([JSON.stringify(p,null,2)],{type:'application/json'}));
$('export').onclick=()=>{
 const snapshot=p,pages=Drawing.sheets(snapshot),snapshotReport=report;
 modal('导出施工页','<p>A4 实尺双面模板 · '+p.pitch+' mm 孔距。按 100% 打印，先测量页脚的 50 mm 校准尺。</p><p>'+esc(Field.status(snapshotReport)+' · 工程 '+Field.fingerprint(snapshot))+'</p><div class="actions"><button id="pdf" class="primary">下载整套 PDF</button><button id="csv">切口 CSV</button></div><p>单页矢量模板</p><div class="actions">'+pages.map((s,i)=>'<button data-sheet="'+i+'">'+esc(s.title)+' SVG</button>').join('')+'</div><p aria-live="polite" id="progress"></p>');
 $('pdf').onclick=async()=>{const b=$('pdf');b.disabled=true;$('progress').textContent='正在生成 PDF…';try{const blob=await Output.pdf(pages);Output.download(snapshot.name+'.pdf',blob);$('progress').textContent='已生成 '+pages.length+' 页 PDF。';}catch(e){$('progress').textContent=e.message;}finally{b.disabled=false;}};
 $('csv').onclick=()=>Output.download(snapshot.name+'-cuts.csv',new Blob([Field.cutCsv(snapshot,snapshotReport)],{type:'text/csv;charset=utf-8'}));
 for(const b of document.querySelectorAll('[data-sheet]'))b.onclick=()=>Output.download(p.name+'-'+(+b.dataset.sheet+1)+'.svg',new Blob([pages[+b.dataset.sheet].svg],{type:'image/svg+xml'}));
};
document.addEventListener('keydown',e=>{if($('modal').open)return;if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'){e.preventDefault();undo();}else if(e.key==='Escape')choose('select');});
draw(recovered||undefined);
