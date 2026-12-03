'use strict';
const $=id=>document.getElementById(id);
const canvas=$('canvas'),ctx=canvas.getContext('2d'),dialog=$('dialog'),fields=$('fields');
let p=Scenes.harbor(),frame=0,ink=18,tool='brush',run=null,history=[],point=[0,0],drag=null,submitDialog;
let beforeEdit=null;
let lensX=0,lensY=0,lensSelection=null;
let autosaveMessage='';
try{const prev=localStorage.getItem('cycle-plates-v1');if(prev)p=Cycle.validate(JSON.parse(prev));}catch{autosaveMessage='本地草稿读取失败，已打开示例';}
ink=Math.min(ink,p.palette.length-1);
const n2=n=>String(n).padStart(2,'0');
function status(s){$('status').textContent=s;}
function stop(){if(run!==null)clearInterval(run);run=null;$('play').textContent='▶ 播放';}
function checkpoint(){stop();beforeEdit=JSON.stringify(p);}
function persist(msg){try{localStorage.setItem('cycle-plates-v1',JSON.stringify(p));status(msg+' · 已存本地草稿');}catch{status(msg+' · 本地草稿不可用，请保存工程文件');}}
function button(text,fn){const b=document.createElement('button');b.type='button';b.textContent=text;b.onclick=fn;return b;}
function paint(c,t){c.width=p.width;c.height=p.height;c.getContext('2d').putImageData(new ImageData(Cycle.rgba(p,t),p.width,p.height),0,0);}
function showFrame(t){
  frame=t;ctx.putImageData(new ImageData(Cycle.rgba(p,t),p.width,p.height),0,0);
  $('counter').textContent=n2(t)+' / '+n2(Cycle.period(p)-1);$('frame').value=t;
  for(const b of $('film').children)b.classList.toggle('active',Number(b.dataset.t)===t);
}
function makeFilm(){
  const strip=$('film'),end=Cycle.period(p)-1;strip.replaceChildren();
  const frames=Array.from({length:Math.min(6,end+1)},(_,i)=>end===0?0:Math.round(i*end/Math.min(5,end)));
  for(const t of frames){const b=button('',()=>{stop();showFrame(t);}),c=document.createElement('canvas'),s=document.createElement('span');
    paint(c,t);s.textContent='F '+n2(t);b.dataset.t=t;b.append(c,s);strip.append(b);}
}
function bandList(){
  const root=$('bands');root.replaceChildren();
  if(!p.bands.length){const s=document.createElement('p');s.className='empty';s.textContent='添加一条色带，选择要轮换的索引范围。';root.append(s);}
  p.bands.forEach((b,i)=>{
    const e=button('',()=>editBand(i));e.className='band';
    for(const [cls,value,tag] of [['bandnum',n2(i+1),'span'],['',b.name,'b'],['bandnum','↗','span'],['meta',n2(b.start)+'–'+n2(b.end)+'　'+(b.dir===1?'正向':'逆向')+'　每 '+b.hold+' 帧 / '+b.step+' 格','span']]){
      const el=document.createElement(tag);el.className=cls;el.textContent=value;e.append(el);}
    const chips=document.createElement('span');chips.className='chips';
    for(const color of p.palette.slice(b.start,b.end+1)){const s=document.createElement('i');s.style.background=color;chips.append(s);}
    e.append(chips);root.append(e);
  });
}
function swatches(root,select){
  root.replaceChildren();
  p.palette.forEach((rgb,i)=>{
    const b=button('',()=>select(i));const s=document.createElement('span');s.textContent=n2(i);b.append(s);
    const v=parseInt(rgb.slice(1),16);
    b.style.color=((v>>>16)*.299+((v>>>8)&255)*.587+(v&255)*.114)>145?'#121817':'#fff';
    b.style.backgroundColor=rgb;b.classList.toggle('active',i===ink);b.title='索引 '+i+' · '+rgb;b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',i===ink);root.append(b);
  });
}
function palette(){
  swatches($('palette'),i=>{ink=i;palette();});
  for(const dot of document.querySelectorAll('.ink-dot')) dot.style.background=p.palette[ink];
  $('lensInk').querySelector('span').textContent='选色 '+n2(ink);
  $('color').value=p.palette[ink];$('colorLabel').textContent=n2(ink)+' / '+p.palette[ink].toUpperCase();$('inkcount').textContent=p.palette.length+' 色';$('addColor').disabled=p.palette.length>=32;
  $('toolstatus').textContent='选色 '+n2(ink);
}
function refresh(){
  Cycle.validate(p);const period=Cycle.period(p);frame=Math.min(frame,period-1);
  $('title').textContent=p.title;$('size').textContent=p.width+' × '+p.height;$('cycle').textContent=period+' 帧';
  canvas.width=p.width;canvas.height=p.height;canvas.style.setProperty('--ratio',p.width/p.height);
  $('frame').max=period-1;$('undo').disabled=!history.length;bandList();palette();makeFilm();showFrame(frame);if($('loupe').open)renderLens();
}
function finish(msg){
  if(beforeEdit!==null){
    const changed=JSON.stringify(p)!==beforeEdit;
    if(changed){
      history.push(beforeEdit);
      if(history.length>40)history.shift();
    }
    beforeEdit=null;
    if(!changed){
      status(msg==='工程已打开'?'工程已打开 · 内容相同':'工程内容相同 · 已保留撤销历史');
      refresh();return;
    }
  }
  persist(msg);refresh();
}
function formField(id,label,type,value,opts={}){
  const wrap=document.createElement('label');if(opts.wide)wrap.className='wide';wrap.textContent=label;
  const e=document.createElement(type==='select'?'select':'input');e.id=id;
  if(type==='select')for(const [v,t] of opts.choices){e.add(new Option(t,v));}
  else{e.type=type;e.required=true;for(const key of ['min','max','maxLength'])if(key in opts)e[key]=opts[key];}
  e.value=value;wrap.append(e);fields.append(wrap);return e;
}
const num=id=>Number($(id).value);
function note(s){const el=document.createElement('p');el.textContent=s;fields.append(el);return el;}
function modal(title,action,fn){stop();fields.replaceChildren();$('error').textContent='';$('dialogTitle').textContent=title;$('confirm').textContent=action;$('confirm').disabled=false;$('extra').hidden=true;submitDialog=fn;dialog.showModal();}
$('form').onsubmit=async e=>{e.preventDefault();$('error').textContent='';$('confirm').disabled=true;
  try{await submitDialog();dialog.close();}catch(err){$('error').textContent=err.message;}finally{$('confirm').disabled=false;}};
$('cancel').onclick=$('close').onclick=()=>dialog.close();
function editBand(i){
  let free=0;
  if(i===null){while(free<p.palette.length-1&&p.bands.some(b=>free+1>=b.start&&free<=b.end))free++;
    if(free>=p.palette.length-1){status('请先添加两个相邻的空闲索引，或缩短已有色带');return;}}
  const old=i===null?{start:free,end:free+1,name:'新色带',dir:1,step:1,phase:0,hold:2}:p.bands[i];
  modal(i===null?'新建色带':'编辑色带','应用色带',()=>{
    const b={name:$('bn').value.trim(),start:num('bs'),end:num('be'),dir:num('bd'),hold:num('bh'),step:num('bt'),phase:num('bp')};
    const bands=p.bands.slice();if(i===null)bands.push(b);else bands[i]={...old,...b};
    Cycle.validate({...p,bands});checkpoint();p.bands=bands;finish('已更新色带');
  });
  formField('bn','色带名称','text',old.name,{wide:true,maxLength:32});
  formField('bs','起始索引','number',old.start,{min:0,max:p.palette.length-2});
  formField('be','终止索引（含）','number',old.end,{min:1,max:p.palette.length-1});
  formField('bd','方向','select',old.dir,{choices:[[1,'正向 →'],[-1,'逆向 ←']]});
  formField('bh','每次换色间隔（帧）','number',old.hold,{min:1,max:24});
  formField('bt','每次移动（格）','number',old.step,{min:0,max:32});
  formField('bp','初始相位（格）','number',old.phase,{min:0,max:31});
  if(i!==null){$('extra').hidden=false;$('extra').textContent='删除色带';$('extra').onclick=()=>{checkpoint();p.bands.splice(i,1);dialog.close();finish('色带已移除');};}
}
$('new').onclick=()=>{
  modal('打开工作印版','载入印版',()=>{
    const choice=$('scene').value;
    const next=choice==='blank'?Scenes.blank($('name').value.trim(),num('nw'),num('nh')):Scenes[choice]();
    Cycle.validate(next);checkpoint();p=next;frame=0;ink=0;point=[0,0];$('point').textContent='方向键定位 · 回车落笔';finish('已载入 '+p.title+'，可撤销返回');
  });
  const sel=formField('scene','内容','select','blank',{wide:true,choices:[['blank','空白索引画布'],['harbor','落照岬灯 · 海岸'],['arcade','夜雨商店 · 街景']]});
  const group=[formField('name','印版名称','text','未命名印版',{wide:true,maxLength:80}),formField('nw','宽度（像素）','number',64,{min:1,max:160}),formField('nh','高度（像素）','number',40,{min:1,max:96})];
  sel.onchange=()=>group.forEach(e=>{e.disabled=sel.value!=='blank';e.parentElement.style.display=e.disabled?'none':'';});
  note('载入后可撤销返回当前印版。');
};
$('addBand').onclick=()=>editBand(null);
$('addColor').onclick=()=>{if(p.palette.length<32){checkpoint();p.palette.push(p.palette[ink]);ink=p.palette.length-1;finish('已新建独立索引');}};
$('color').onchange=e=>{checkpoint();p.palette[ink]=e.target.value;finish('已修改原色');};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>1e6)throw Error('工程文件超过 1 MB');
  const next=Cycle.validate(JSON.parse(await f.text()));checkpoint();p=next;ink=0;frame=0;point=[0,0];$('point').textContent='方向键定位 · 回车落笔';finish('工程已打开');
}catch(err){status('无法打开工程 · '+err.message);}finally{e.target.value='';}};
$('save').onclick=()=>{Exports.save(p.title+'.cycle.json',new Blob([JSON.stringify(p)],{type:'application/json'}));status('工程文件已生成');};
$('export').onclick=()=>{
  const period=Cycle.period(p),max=Math.min(period,Cycle.LIMIT);
  modal('导出 PNG 帧表','下载 ZIP',async()=>{
    const start=num('start'),count=num('count'),ms=num('ms'),clip=$('mode').value==='clip';
    if(!clip&&(start!==0||count!==period))throw Error('完整环必须从第 0 帧导出全部帧');
    if(start+count>period ||count>Cycle.LIMIT)throw Error('片段超出合成周期或单次导出上限');
    const blob=await Exports.sheet({...p,frameMs:ms},start,count);
    if(ms!==p.frameMs){checkpoint();p.frameMs=ms;finish('已保存帧时长');}
    Exports.save(p.title+(count===period?'-完整环':'-片段')+'.zip',blob);status('已生成 '+count+' 帧 PNG 与 timing.json');
  });
  const mode=formField('mode','导出范围','select',period>Cycle.LIMIT?'clip':'full',{wide:true,choices:period>Cycle.LIMIT?[['clip','指定片段']]:[['full','完整循环'],['clip','指定片段']]});
  note(period>Cycle.LIMIT?'完整周期 '+period+' 帧，超过 '+Cycle.LIMIT+' 帧预算。请选择要导出的片段。':'完整周期 '+period+' 帧。压缩包包含普通 PNG 和逐帧坐标、时长清单。');
  const start=formField('start','起始帧（从 0 起）','number',0,{min:0,max:period-1}),count=formField('count','导出帧数','number',max,{min:1,max});
  formField('ms','每帧时长（毫秒）','number',p.frameMs,{min:25,max:1000,wide:true});
  mode.onchange=()=>{const full=mode.value==='full';start.readOnly=full;count.readOnly=full;if(full){start.value=0;count.value=period;}};mode.onchange();
};
$('undo').onclick=()=>{if(!history.length)return;stop();p=JSON.parse(history.pop());ink=Math.min(ink,p.palette.length-1);point=[bound(point[0],p.width-1),bound(point[1],p.height-1)];locate(point);finish('已撤销');};
$('play').onclick=()=>{if(run!==null){stop();return;}$('play').textContent='Ⅱ 暂停';run=setInterval(()=>showFrame((frame+1)%Cycle.period(p)),p.frameMs);};
$('frame').oninput=e=>{stop();showFrame(+e.target.value);};
for(const k of ['brush','fill','pick'])$(k).onclick=()=>{tool=k;for(const key of ['brush','fill','pick'])$(key).setAttribute('aria-pressed',key===tool);};
function coords(e){const r=canvas.getBoundingClientRect();return [Math.max(0,Math.min(p.width-1,Math.floor((e.clientX-r.left)*p.width/r.width))),Math.max(0,Math.min(p.height-1,Math.floor((e.clientY-r.top)*p.height/r.height)))];}
function locate(pt){point=pt;$('point').textContent='X '+n2(pt[0])+'　Y '+n2(pt[1])+'　·　索引 '+n2(p.pixels[pt[1]*p.width+pt[0]]);}
function dab(x,y){p.pixels[y*p.width+x]=ink;}
function flood(x,y){
  const old=p.pixels[y*p.width+x];if(old===ink)return;const queue=[y*p.width+x];dab(x,y);
  for(let k=0;k<queue.length;k++){const i=queue[k],x=i%p.width,y=Math.floor(i/p.width);
    for(const [a,b] of [[x-1,y],[x+1,y],[x,y-1],[x,y+1]])if(a>=0&&a<p.width&&b>=0&&b<p.height&&p.pixels[b*p.width+a]===old){dab(a,b);queue.push(b*p.width+a);}}
}
function begin(pt){stop();locate(pt);const [x,y]=pt;if(tool==='pick'){ink=p.pixels[y*p.width+x];palette();return;}
  checkpoint();if(tool==='fill')flood(x,y);else dab(x,y);showFrame(frame);}
canvas.onpointerdown=e=>{if(drag||e.button!==0)return;e.preventDefault();canvas.focus({preventScroll:true});const pt=coords(e);begin(pt);if(tool==='pick')return;
  drag={id:e.pointerId,pt};canvas.setPointerCapture(e.pointerId);};
canvas.onpointermove=e=>{const pt=coords(e);locate(pt);if(!drag||drag.id!==e.pointerId||tool!=='brush')return;
  const [x,y]=drag.pt,dx=pt[0]-x,dy=pt[1]-y,n=Math.max(Math.abs(dx),Math.abs(dy));for(let j=1;j<=n;j++)dab(x+Math.round(dx*j/n),y+Math.round(dy*j/n));
  drag.pt=pt;showFrame(frame);};
function endDrag(e){if(drag&&e.pointerId===drag.id){drag=null;finish('笔画已记录');}}
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=endDrag;
canvas.onkeydown=e=>{const deltas={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(e.key in deltas){e.preventDefault();const [x,y]=deltas[e.key];locate([Math.max(0,Math.min(p.width-1,point[0]+x)),Math.max(0,Math.min(p.height-1,point[1]+y))]);}
  if(e.key==='Enter'){e.preventDefault();begin(point);if(tool!=='pick')finish('已在键盘坐标落笔');}};
document.addEventListener('keydown',e=>{if(!drag && !dialog.open && !$('inkPicker').open && (e.ctrlKey||e.metaKey) && e.key.toLowerCase()==='z'){
    e.preventDefault();($('loupe').open?$('lensUndo'):$('undo')).click();
  }});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
refresh();status(autosaveMessage||'点选原色后在画布落笔，点击色带可调整换色节奏。');

function openPicker(){
  stop();
  swatches($('quickColors'),i=>{
    ink=i;palette();$('inkPicker').close();
  });
  $('inkPicker').showModal();
  $('quickColors').querySelector('.active').focus({preventScroll:true});
}
$('nearInk').onclick=$('lensInk').onclick=openPicker;
$('exitPicker').onclick=()=>$('inkPicker').close();
$('exitLoupe').onclick=()=>$('loupe').close();
const bound=(v,max)=>Math.max(0,Math.min(max,v));
function renderLens(){
  const w=Math.min(8,p.width),h=Math.min(5,p.height);
  lensX=bound(lensX,p.width-w);lensY=bound(lensY,p.height-h);
  const x=lensX,y=lensY,map=$('mapButton');
  paint($('mapCanvas'),frame);
  // The overview shares its aspect ratio with the original artwork.
  map.style.setProperty('--map-ratio',p.width/p.height);
  const rect=$('mapRect').style;
  rect.left=x/p.width*100+'%';rect.top=y/p.height*100+'%';
  rect.width=w/p.width*100+'%';rect.height=h/p.height*100+'%';
  const grid=$('cells'),mapping=Cycle.indices(p,frame);
  grid.style.gridTemplateColumns='repeat('+w+',1fr)';grid.replaceChildren();
  for(let row=y;row<y+h;row++)for(let col=x;col<x+w;col++){
    const idx=p.pixels[row*p.width+col];
    const active=lensSelection && col===lensSelection[0] && row===lensSelection[1];
    const cell=button('',()=>{
      lensSelection=[col,row];point=[col,row];checkpoint();dab(col,row);locate(point);finish('局部落笔');
      grid.querySelector('[data-x="'+col+'"][data-y="'+row+'"]').focus({preventScroll:true});
    });
    cell.dataset.x=col;cell.dataset.y=row;
    cell.setAttribute('aria-label','X '+col+' Y '+row+'，索引 '+idx+'，点按落笔');
    cell.classList.toggle('selected',Boolean(active));cell.style.background=p.palette[mapping[idx]];
    grid.append(cell);
  }
  $('lensRange').textContent='X '+x+'–'+(x+w-1)+' / Y '+y+'–'+(y+h-1);
  $('lensUndo').disabled=!history.length;
  $('west').disabled=x===0;$('east').disabled=x+w===p.width;
  $('north').disabled=y===0;$('south').disabled=y+h===p.height;
  $('lensPoint').textContent=lensSelection?'X '+lensSelection[0]+'　Y '+lensSelection[1]+'　·　索引 '+n2(p.pixels[lensSelection[1]*p.width+lensSelection[0]]):'点一格，用当前索引落笔。';
}
function centerLens(x,y){
  lensX=x-Math.floor(Math.min(8,p.width)/2);lensY=y-Math.floor(Math.min(5,p.height)/2);renderLens();
}
$('zoomIn').onclick=()=>{
  stop();lensSelection=null;$('loupe').showModal();
  const target=$('point').textContent.startsWith('X ')?point:[Math.floor(p.width/2),Math.floor(p.height/2)];
  centerLens(...target);
};
$('mapButton').onclick=e=>{
  if(e.detail===0)return;
  const r=$('mapButton').getBoundingClientRect();
  centerLens(Math.floor((e.clientX-r.left)/r.width*p.width),Math.floor((e.clientY-r.top)/r.height*p.height));
};
for(const [id,dx,dy] of [['west',-1,0],['east',1,0],['north',0,-1],['south',0,1]]){
  $(id).onclick=()=>{lensX+=dx;lensY+=dy;renderLens();};
}
$('lensUndo').onclick=()=>{lensSelection=null;$('undo').click();};
