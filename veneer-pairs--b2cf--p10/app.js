'use strict';
const G=window.VeneerGeometry,M=window.VeneerModel,{esc,fmt,paper}=window.VeneerPrint;
const $=id=>document.getElementById(id),key='veneer-pairs.b2cf.v1';
let state=M.feather(),selected='F04',line=false,drawing=null,panel='materials',startup='';
try{const raw=localStorage.getItem(key);if(raw){state=M.validate(JSON.parse(raw));startup='已恢复本机草稿';}}
catch{startup='本机草稿无法读取，已打开示例。';}
const chosen=()=>state.regions.find(r=>r.id===selected);
const message=m=>{$('status').textContent=m;};
function saveLocal(){try{localStorage.setItem(key,JSON.stringify(state));$('sync').textContent='● 本机已保存';}catch{$('sync').textContent='本机存储不可用';message('请用「保存作品」下载 JSON。');}}
function change(fn,msg=''){
 const next=structuredClone(state);
 try{fn(next);M.validate(next);}catch(e){message(e.message);return false;}
 state=next;saveLocal();render();if(msg)message(msg);return true;
}
function download(body,type,name){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([body],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);}
const safeName=()=>state.name.replace(/[\\/:*?"<>|]/g,'_');
function activate(id,on){$(id).classList.toggle('on',on);$(id).setAttribute('aria-pressed',String(on));}
function tag(id,label,body){return '<label for="'+id+'">'+label+body+'</label>';}
function makeCal(){
 const n=(id,label,min,max,step)=>tag(id,label,'<input type="number" id="'+id+'" min="'+min+'" max="'+max+'" step="'+step+'">');
 const sel=(id,label,opts)=>tag(id,label,'<select id="'+id+'">'+opts.map(([k,l])=>'<option value="'+k+'">'+l+'</option>').join('')+'</select>');
 $('calfields').innerHTML='<div class="calgrid">'+n('baseT','底板厚 mm',.05,5,.01)+n('inlayT','嵌片厚 mm',.05,5,.01)+n('spacer','层间垫片 mm',0,5,.01)+n('angle','倾角 °',0,45,.01)+n('kerf','切缝 mm',.01,2,.001)+sel('plane','测量平面',[['horizontal','板面水平'],['normal','锯片法向']])+sel('stack','叠层顺序',[['base','底板在上'],['insert','嵌片在上']])+sel('slope','切线向深处倾向',[['out','轮廓外'],['in','轮廓内']])+sel('flush','对齐面',[['back','胶面齐平'],['front','表面齐平']])+tag('trialLabel','试片名称（选填）','<input type="text" id="trialLabel" maxlength="32" placeholder="如：胡桃木试料 A">')+n('observation','实测单边差 mm · 离开即记录',-4,4,.001)+'</div>';
 for(const id of Object.keys(M.config)){
  const el=$(id);el.addEventListener('change',()=>{
   const v=el.value;
   const val=el.type==='number'?(v===''?(id==='observation'?null:NaN):Number(v)):v;
   const record=id==='observation'&&Number.isFinite(val);
   if(!change(s=>{
    s.cal[id]=val;
    if(id!=='observation'&&state.cal[id]!==val)s.cal.observation=null;
    if(record)s.trials.push(M.capture(s.cal,val,$('trialLabel').value.trim(),new Date().toISOString()));
   },record?'已记录本次试片及完整工艺参数。':'试片参数已更新。'))render();
  });
 }
 $('observation').placeholder='未测量';
}
function defs(){return [ ['BASE',state.base,state.baseGrain],...state.regions.map(r=>[r.id,r.wood,r.grain]) ].map(([id,wood,grain],i)=>{
 return '<pattern id="wood'+id+'" patternUnits="userSpaceOnUse" width="106" height="53" patternTransform="rotate('+grain+') translate('+((i*11)%50)+' '+((i*7)%33)+')"><rect width="106" height="53" fill="'+M.species[wood][2]+'"/><image href="textures/'+wood+'.webp" width="106" height="53" preserveAspectRatio="none"/></pattern>';
}).join('');}
function drawBoard(warnings){
 const svg=$('stage'),back=state.back;
 let ticks='';
 for(let x=0;x<=M.W;x+=5){ticks+='<path d="M'+x+' -0.9v-'+(x%20===0?'1.6':'.7')+'"/>';if(x%20===0)ticks+='<text x="'+x+'" y="-3.4">'+x+'</text>';}
 for(let y=0;y<=M.H;y+=5){ticks+='<path d="M-1 '+y+'h-'+(y%20===0?'1.6':'.65')+'"/>';if(y%20===0)ticks+='<text x="-4.3" y="'+(y+.55)+'">'+y+'</text>';}
 let layers='';
 for(const r of state.regions){
  const on=r.id===selected,pts=r.points.map(v=>v.join(',')).join(' ');
  layers+='<polygon data-part="'+r.id+'" class="boardShape" role="button" tabindex="0" aria-label="'+esc(r.id+' '+r.name)+'" points="'+pts+'" fill="'+(line?(on?'#e2e7ce':'#f9f6ec'):'url(#wood'+r.id+')')+'" stroke="'+(on?(line?'#35573d':'#e7ecac'):(line?'#565d4f':'#443724'))+'" stroke-width="'+(on?'.48':'.15')+'"/>';
  if(line){const p=r.points[0];layers+='<text x="'+p[0]+'" y="'+p[1]+'" font-size="1.4" fill="#213b27" pointer-events="none" transform="translate('+p[0]+' '+p[1]+') scale('+(back?-1:1)+' 1) translate('+(-p[0])+' '+(-p[1])+')">'+r.id+'</text>';}
 }
 const draft=drawing?'<polyline points="'+drawing.map(v=>v.join(',')).join(' ')+'" fill="none" stroke="#fff39a" stroke-width=".55"/>'+drawing.map((p,i)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+(i===0?.82:.56)+'" fill="#f9e68f" stroke="#2d3c27" stroke-width=".2"/>').join(''):'';
 const risk=warnings.map(w=>'<circle data-risk="'+w.kind+'" cx="'+w.point[0]+'" cy="'+w.point[1]+'" r="1.6" fill="none" stroke="#ef7946" stroke-width=".5"/>').join('');
 svg.innerHTML='<defs>'+defs()+'</defs><g fill="#626856" font-family="monospace" text-anchor="middle" font-size="1.7">'+ticks.replaceAll('<path ','<path stroke="#777a68" stroke-width=".15" ')+'</g><g transform="'+(back?'translate(136 0) scale(-1 1)':'')+'"><rect data-part="BASE" width="136" height="84" rx=".45" fill="'+(line?'#f4f1e6':'url(#woodBASE)')+'" stroke="#4b493c" stroke-width=".28"/>'+layers+risk+draft+'</g><text x="136" y="88" text-anchor="end" fill="#5e6456" font-family="monospace" font-size="1.7">mm</text>';
 $('stage').classList.toggle('drawing',!!drawing);
}
function coupon(){
 const f=G.fit(state.cal),c=state.cal,split=161+Math.max(-38,Math.min(38,150*f.gap)),lab=f.gap<-.0005?'过盈':f.gap>.0005?'间隙':'吻合';
 $('coupon').innerHTML='<circle cx="43" cy="43" r="29" fill="#ede4ce" stroke="#384c3e"/><circle cx="43" cy="43" r="19" fill="#ad7855" stroke="#594530"/><path d="M24 43h38" stroke="white"/><text x="43" y="79" text-anchor="middle" font-size="10">圆形试片</text><path d="M90 16H161V58H90Z" fill="#b69c72"/><path d="M'+split+' 23H249V58H'+split+'Z" fill="#78533b"/><path d="M161 10V61M'+split+' 10V61" stroke="#344f3b" stroke-dasharray="2 2"/><text x="171" y="79" text-anchor="middle" font-size="10">局部单侧示意 · '+lab+'</text>';
 const measured=c.observation===null?'尚无实测值':('实测 − 预测 '+fmt(c.observation-f.gap)+' mm');
 $('fitdetails').innerHTML='<p>水平缝宽 '+f.k.toFixed(3)+' mm · 横向补偿 '+f.delta.toFixed(3)+' mm</p><p><strong>'+lab+' '+fmt(f.gap)+' mm</strong> · '+measured+'</p><p>配合方向下的中性角 '+(Number.isFinite(f.neutral)?f.neutral.toFixed(2)+'°':'无几何解')+'。实测值为（孔径 − 片径）÷ 2。</p>';
}
function trialbook(){
 const records=state.trials;
 $('trialCount').textContent=records.length+' 次';
 $('trend').textContent=M.trend(records);
 $('repeatTrial').disabled=state.cal.observation===null;
 $('historyList').innerHTML=records.map((r,i)=>'<li data-trial="'+(i+1)+'"><details><summary><b>#'+(i+1)+' '+esc(r.label||'试片')+'</b> · 残差 '+fmt(M.residual(r))+' mm</summary><p>预测 '+fmt(r.predicted)+' / 实测 '+fmt(r.observed)+' mm</p><p>'+M.conditionsText(r.conditions)+'</p><small>'+esc(r.at||'旧版时间未记录')+'</small></details></li>').reverse().join('');
}
$('repeatTrial').onclick=()=>change(s=>{s.trials.push(M.capture(s.cal,s.cal.observation,$('trialLabel').value.trim(),new Date().toISOString()));},'已记录又一次相同读数。');
function render(){
 if(!chosen()&&selected!=='BASE')selected=state.regions[0]?.id||'BASE';
 const r=chosen(),wood=r?r.wood:state.base,a=r?r.grain:state.baseGrain,f=G.fit(state.cal),warn=M.issues(state);
 $('title').textContent=state.name;$('parts').innerHTML=[['BASE','整块底板'],...state.regions.map(r=>[r.id,r.name])].map(([id,label])=>'<option value="'+id+'">'+id+'　'+esc(label)+'</option>').join('');$('parts').value=selected;
 $('partcode').textContent=selected;$('woods').innerHTML=Object.entries(M.species).map(([id,w])=>'<button class="wood '+(id===wood?'on':'')+'" data-wood="'+id+'" aria-pressed="'+(id===wood)+'"><i style="background-image:url(textures/'+id+'.webp)"></i><span><b>'+w[0]+'</b><small>'+w[1]+'</small></span></button>').join('');
 $('grain').value=G.seenAngle(a,state.back);$('degrees').textContent=$('grain').value+'°';$('delete').disabled=!r;$('points').disabled=!r;
 $('depth').textContent=f.depth.toFixed(2)+' mm';$('gap').textContent=fmt(f.gap)+' mm';$('audit').textContent=warn.length?warn.length+' 处风险':'通过';$('audit').classList.toggle('warning',!!warn.length);
 $('audit').title=warn.map(w=>M.warnText(w,state.back)).join('\n');
 $('risks').hidden=!warn.length;$('riskTitle').textContent=warn.length+' 处轮廓风险 · 查看位置';
 $('riskList').innerHTML=warn.map(w=>'<li>'+M.warnText(w,state.back)+'</li>').join('');
 $('boardcaption').textContent=(state.back?'背面镜像':'正面')+' · '+state.regions.length+' 片 · '+(state.back?'逆':'顺')+'时针深偏'+G.side(state.cal,state.back);
 $('mirror').textContent=state.back?'翻回正面 ⇄':'翻到背面 ⇄';$('drawbar').hidden=!drawing;$('draw').disabled=!!drawing;
 if(drawing){$('drafttext').textContent='点击板面落点 · '+drawing.length+' 个顶点';$('finish').disabled=drawing.length<3;$('pop').disabled=!drawing.length;}
 activate('preview',!line);activate('lineview',line);activate('materialsTab',panel==='materials');activate('calTab',panel==='cal');$('materials').hidden=panel!=='materials';$('calibration').hidden=panel!=='cal';
 for(const id of Object.keys(M.config))$(id).value=state.cal[id]??'';
 drawBoard(warn);coupon();trialbook();
}
function dialog(title,body){if($('dialog').open)$('dialog').close();$('dialogBody').innerHTML='<h2>'+title+'</h2><div class="dialogform">'+body+'<p class="error" id="dialogError" role="alert"></p></div>';$('dialog').showModal();}
function select(id){selected=id;panel='materials';message('');render();}
$('parts').onchange=e=>select(e.target.value);
$('stage').addEventListener('click',e=>{
 if(drawing){const q=new DOMPoint(e.clientX,e.clientY).matrixTransform($('stage').getScreenCTM().inverse());const p=[M.round(state.back?M.W-q.x:q.x),M.round(q.y)];
  if(p[0]<1||p[1]<1||p[0]>135||p[1]>83){message('请在板边内 1 mm 以上的位置落点。');return;}
  if(drawing.length>=96){message('最多 96 个顶点。');return;}drawing.push(p);message('');render();return;}
 const elem=e.target.closest('[data-part]');if(elem)select(elem.dataset.part);
});
$('stage').addEventListener('keydown',e=>{if(!drawing&&['Enter',' '].includes(e.key)&&e.target.dataset.part){e.preventDefault();select(e.target.dataset.part);}});
$('woods').onclick=e=>{const el=e.target.closest('[data-wood]');if(el)change(s=>{const r=s.regions.find(r=>r.id===selected);if(r)r.wood=el.dataset.wood;else s.base=el.dataset.wood;});};
function setGrain(v){change(s=>{const r=s.regions.find(r=>r.id===selected),a=G.seenAngle(v,s.back);if(r)r.grain=a;else s.baseGrain=a;});}
$('grain').oninput=e=>setGrain(Number(e.target.value));$('rotate').onclick=()=>setGrain((Number($('grain').value)+15)%180);
$('materialsTab').onclick=()=>{panel='materials';render();};$('calTab').onclick=()=>{panel='cal';render();};
$('preview').onclick=()=>{line=false;render();};$('lineview').onclick=()=>{line=true;render();};$('mirror').onclick=()=>change(s=>{s.back=!s.back;});
$('draw').onclick=()=>{drawing=[];message('逐点画一个闭合分区。已有分区之间请留出木料。');render();};
$('cancelDraw').onclick=()=>{drawing=null;message('已取消绘制。');render();};$('pop').onclick=()=>{drawing.pop();render();};
$('finish').onclick=()=>{const id='F'+String(1+Math.max(0,...state.regions.map(r=>Number(r.id.slice(1))))).padStart(2,'0');if(change(s=>{s.regions.push({id,name:'新嵌片',wood:'maple',grain:0,points:drawing});})){drawing=null;select(id);message('已闭合 '+id+'。在「编辑顶点」中可改名或精确输入坐标。');}};
$('points').onclick=()=>{const r=chosen();if(!r)return;dialog('编辑 '+r.id,tag('partname','嵌片名称','<input id="partname" maxlength="28">')+tag('coords','正面顶点 · 每行 x,y（mm）','<textarea id="coords"></textarea>')+'<button class="primary" id="apply">应用坐标</button>');
 $('partname').value=r.name;$('coords').value=r.points.map(p=>p.join(', ')).join('\n');
 $('apply').onclick=()=>{const next=structuredClone(state),q=next.regions.find(x=>x.id===r.id);
 q.name=$('partname').value.trim();q.points=$('coords').value.trim().split(/\n/).map(l=>l.trim().split(/[,，\s]+/).map(Number));try{M.validate(next);}catch(e){$('dialogError').textContent=e.message;return;}
 state=next;saveLocal();$('dialog').close();render();message('顶点与名称已更新。');};};
$('rename').onclick=()=>{dialog('作品名称',tag('newname','名称','<input id="newname" maxlength="40">')+'<button id="apply" class="primary">保存名称</button>');$('newname').value=state.name;$('apply').onclick=()=>{const n=$('newname').value.trim();if(!n){$('dialogError').textContent='请输入名称。';return;}change(s=>{s.name=n;});$('dialog').close();};};
$('delete').onclick=()=>{const r=chosen();if(!r)return;dialog('移除 '+r.id,'<p>从本作品移除「'+esc(r.name)+'」的轮廓和材料设置。</p><button id="apply">确认移除</button>');$('apply').onclick=()=>{change(s=>{s.regions=s.regions.filter(p=>p.id!==selected);});$('dialog').close();};};
$('blank').onclick=()=>{dialog('新建空板','<p>新作品会替换本机草稿。可先保存正在编辑的作品文件。</p><button id="backup">下载当前作品</button><button class="primary" id="apply">建立空板</button>');$('backup').onclick=saveFile;$('apply').onclick=()=>{state={...M.feather(),name:'无题嵌片',regions:[]};$('trialLabel').value='';drawing=null;selected='BASE';line=false;saveLocal();$('dialog').close();render();message('点击「画嵌片」，在板面依次落点。');};};
function saveFile(){download(JSON.stringify(state,null,2),'application/json',safeName()+'.veneer.json');message('已下载可重新编辑的作品文件。');}
$('save').onclick=saveFile;$('open').onclick=()=>$('file').click();$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>256000)throw Error('文件应小于 256 KB。');const s=M.validate(JSON.parse(await f.text()));state=s;$('trialLabel').value='';drawing=null;selected=s.regions[0]?.id||'BASE';saveLocal();render();message('已打开 '+f.name+'。');}catch(err){message('打开失败 · '+err.message);}e.target.value='';};
$('output').onclick=()=>{const errors=M.issues(state);dialog('等大输出','<p>两层套准稿、圆形试片和材料清单。用 A4 纸，缩放设为 100%，先复核 50 mm 标尺。</p>'+(errors.length?'<p class="warning">风险位置已用圆圈标记：'+errors.slice(0,6).map(w=>M.warnText(w,state.back)).join('；')+(errors.length>6?'；完整位置见风险清单':'')+'。修整后再加工。</p>':'')+'<button class="primary" id="exportHtml">下载可打印图稿</button><button id="printNow">打开打印窗口</button>');$('exportHtml').onclick=()=>{download(paper(state),'text/html;charset=utf-8',safeName()+'-定位稿.html');message('已下载等大图稿。');};$('printNow').onclick=()=>{const w=window.open('','_blank');if(!w){$('dialogError').textContent='浏览器阻止弹窗，可下载图稿后打印。';return;}w.document.open();w.document.write(paper(state));w.document.close();w.focus();setTimeout(()=>w.print(),150);};};
makeCal();render();if(startup)message(startup);
