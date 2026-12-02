import {fresh,validate,LETTERS} from './project.js';
const $ = id=>document.getElementById(id);
const plates=await (await fetch('./presets.json')).json();
const storeKey='orbit-etch.shelf.v1';
const shelf=Object.fromEntries(plates.map(p=>[p.id,fresh(p)]));
let active=plates[0].id, recovered=false;
try{
  const local=JSON.parse(localStorage.getItem(storeKey));
  if(local){
    for(const id of Object.keys(shelf)) {
      if(local.shelf?.[id]) {const item=validate(local.shelf[id]); if(item.id===id)shelf[id]=item;}
    }
    if(Object.hasOwn(shelf,local.active)) active=local.active;
  }
}catch{recovered=true;}
let p,tab='weights',mapIndex=0,layer=-1,job=0,timer,valid=true;
let exporter=null,exportAttempt=0;
const worker=new Worker('./worker.js',{type:'module'});
const weights=[],coefficients=[];
function element(tag,attrs={}){
  const el=document.createElement(tag);
  Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));
  return el;
}
function printName(name){return name.split(/\s*\/\s*/);}
function store(){
  try{localStorage.setItem(storeKey,JSON.stringify({shelf,active}));$('local').textContent='当前印样已在此浏览器保存';}
  catch{$('local').textContent='浏览器存储不可用 · 请保存工程文件';}
}
function download(blob,name){
  const link=element('a',{download:name,href:URL.createObjectURL(blob)});
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
function makeNumber(label,min,max,step,handler){
  const input=element('input',{'aria-label':label,type:'number',min,max,step});
  input.addEventListener('input',()=>handler(input.valueAsNumber));return input;
}
function matrixTone(input,value){
  input.classList.toggle('zero',value===0);
  input.style.setProperty('--tone', 'hsl(93 25% '+(89-17*Math.min(1,value/5))+'%)');
}
function build(){
  plates.forEach((plate,i)=>{
    const btn=element('button',{'aria-label':'切换印版 '+plate.name});
    const img=element('img',{src:'./thumbnails/'+plate.id+'.png',alt:''});
    const [name,cn]=printName(plate.name);
    const title=element('strong'),detail=element('small'),copy=element('span');
    title.textContent=name;detail.textContent=String(i+1).padStart(2,'0')+' / '+cn;
    copy.append(title,detail);btn.append(img,copy);btn.style.setProperty('--paper',plate.paper);
    btn.addEventListener('click',()=>activate(plate.id));$('library').append(btn);
  });
  const grid=$('weightGrid');
  for(const c of ['↘',...LETTERS]){const s=element('span');s.textContent=c;grid.append(s);}
  for(let i=0;i<4;i++){
    const label=element('span');label.textContent=LETTERS[i];grid.append(label);
    weights[i]=[];
    for(let j=0;j<4;j++){
      const input=makeNumber(LETTERS[i]+' 到 '+LETTERS[j]+' 权重',0,99,'any',value=>{
        p.weights[i][j]=value;matrixTone(input,value);change();
      });
      weights[i][j]=input;grid.append(input);
    }
    const button=element('button',{'aria-label':'变换 '+LETTERS[i]});button.textContent=LETTERS[i];
    button.addEventListener('click',()=>{mapIndex=i;showMap();});$('mapSelectors').append(button);
  }
  for(const [j,letter] of [...'abcdef'].entries()){
    const label=element('label');label.textContent=letter;
    const input=makeNumber('系数 '+letter,-4,4,'any',v=>{p.maps[mapIndex][j]=v;change();});
    coefficients.push(input);label.append(input);$('mapGrid').append(label);
  }
  for(const [index,name] of ['全版',...LETTERS].entries()){
    const button=element('button',{'aria-pressed':index===0,'aria-label':index?'只看变换 '+name+' 的落点':'查看全版'});
    button.textContent=name;button.onclick=()=>{setLayer(index-1);change();};
    $('layers').append(button);
  }
  ['纸张','浅墨','中墨','深墨'].forEach((name,i)=>{
    const input=element('input',{type:'color',title:name,'aria-label':name});
    input.addEventListener('input',()=>{if(i)p.inks[i-1]=input.value;else p.paper=input.value;change();});
    const label=element('label');label.append(input,document.createTextNode(name));$('colors').append(label);
  });
}
function setLayer(selected){
  layer=selected;
  [...$('layers').children].forEach((button,i)=>button.setAttribute('aria-pressed',i===layer+1));
}
function showMap(){
  [...$('mapSelectors').children].forEach((el,i)=>el.setAttribute('aria-pressed',i===mapIndex));
  coefficients.forEach((el,j)=>{const value=p.maps[mapIndex][j];el.value=Number.isFinite(value)?value:'';});
}
function activate(id){
  active=id;p=structuredClone(shelf[id]);setLayer(-1);
  const [name,cn]=printName(p.name),small=element('em');small.textContent=cn||'';
  $('name').replaceChildren(document.createTextNode(name),small);
  $('num').textContent=String(plates.findIndex(x=>x.id===id)+1).padStart(2,'0');
  [...$('library').children].forEach((el,i)=>el.setAttribute('aria-pressed',plates[i].id===id));
  weights.forEach((row,i)=>row.forEach((el,j)=>{el.value=p.weights[i][j];matrixTone(el,p.weights[i][j]);}));
  for(const key of ['density','exposure','seed'])$(key).value=p[key];
  [...$('colors').querySelectorAll('input')].forEach((el,i)=>el.value=[p.paper,...p.inks][i]);
  showMap();change();
}
function change(){
  clearTimeout(timer);const next=++job;
  try{const current=validate(p);shelf[active]=current;valid=true;store();}
  catch(e){valid=false;$('notice').textContent=e.message;$('readout').textContent='参数未生效 · '+e.message;}
  $('export').disabled=$('save').disabled=!valid;
  if(!valid){$('miniName').textContent='参数无效 · 保留上一印样';$('diagnosis').textContent='';return;}
  $('notice').textContent='';
  $('densityOut').textContent=String(p.density)+' 次 / 像素';
  $('exposureOut').textContent=String(p.exposure)+' ×';
  $('stamp').textContent='SEED '+p.seed;
  $('readout').textContent='正在压印…';$('diagnosis').textContent='';$('miniName').textContent='正在压印…';
  timer=setTimeout(()=>worker.postMessage({p,width:780,height:660,layer,job:next}),50);
}
function paint(canvas,data){
  canvas.width=data.width;canvas.height=data.height;
  canvas.getContext('2d',{alpha:false}).putImageData(new ImageData(data.pixels,data.width,data.height),0,0);
}
worker.onmessage=({data})=>{
  if(data.job!==job)return;
  if(data.error){$('readout').textContent='生成失败 · '+data.error;return;}
  paint($('art'),data);
  const cover=(100*data.filled/(data.width*data.height)).toFixed(1);
  const clipped=(100*(1-data.inside/data.samples)).toFixed(1);
  $('readout').textContent=data.samples.toLocaleString('zh-CN')+' 步  ·  '+(layer<0?'全版':'变换 '+LETTERS[layer])+'着墨 '+cover+'%  ·  取景外 '+clipped+'%';
  const notes=[];
  const unreachable=data.reachable.map((ok,i)=>ok?'':LETTERS[i]).filter(Boolean);
  if(unreachable.length)notes.push('从 A 无法抵达 '+unreachable.join('、')+'。');
  const forced=data.forcedCycle;
  if(forced.length===1)notes.push('轨迹锁在 '+LETTERS[forced[0]]+' 的自环，收缩后趋向一个固定点。');
  if(forced.length>1)notes.push('轨迹进入确定循环 '+[...forced,forced[0]].map(i=>LETTERS[i]).join(' → ')+'，收缩后趋向周期落点。');
  if(layer>=0){
    const n=data.visits[layer], fraction=(100*n/data.samples).toFixed(2);
    notes.push('变换 '+LETTERS[layer]+' 访问 '+n.toLocaleString('zh-CN')+' 次（'+fraction+'%），其中 '+data.layerInside.toLocaleString('zh-CN')+' 次在画幅内。此层单独曝光，导出始终使用全版。');
  }
  if(data.filled<=4 && data.inside && layer===-1)notes.push('本次仅有 '+data.filled+' 个像素着墨。');
  if(!data.inside)notes.push('本次采样全部落在取景外，可缩小平移系数 e、f。');
  $('diagnosis').textContent=notes.join(' ');
  const mini=$('mini');mini.getContext('2d').drawImage($('art'),0,0,mini.width,mini.height);
  $('miniName').textContent=printName(p.name)[0]+' · '+(layer<0?'全版':'变换 '+LETTERS[layer]);
  $('art').dataset.job=job;
};
worker.onerror=()=>{$('readout').textContent='渲染线程启动失败，请使用本地 HTTP 服务打开。';};
document.querySelectorAll('[data-tab]').forEach(btn=>btn.onclick=()=>{
  tab=btn.dataset.tab;
  document.querySelectorAll('[data-tab]').forEach(el=>el.setAttribute('aria-pressed',el===btn));
  $('weights').hidden=tab!=='weights';$('maps').hidden=tab!=='maps';
});
$('seed').addEventListener('input',()=>{p.seed=$('seed').valueAsNumber;change();});
for(const [key,increment] of [['density',.1],['exposure',.01]]){
  const slider=$(key);
  function apply(value){
    const min=Number(slider.min),max=Number(slider.max);
    p[key]=Math.max(min,Math.min(max,Number((Math.round(value/increment)*increment).toFixed(2))));
    slider.value=String(p[key]);change();
  }
  slider.addEventListener('input',()=>apply(slider.valueAsNumber));
  slider.addEventListener('keydown',event=>{
    const dir={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1}[event.key];
    if(dir){event.preventDefault();apply(p[key]+dir*increment);}
  });
}
$('shuffle').onclick=()=>{p.seed=crypto.getRandomValues(new Uint32Array(1))[0];$('seed').value=p.seed;change();};
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{
    if(file.size>65536)throw Error('工程文件超过 64 KiB。');
    const imported=validate(JSON.parse(await file.text()));
    shelf[imported.id]=imported;activate(imported.id);
    $('notice').textContent='工程已打开。';
  }catch(e){$('notice').textContent='打开失败 · '+e.message;}
  $('file').value='';
};
$('save').onclick=()=>{if(valid)download(new Blob([JSON.stringify(shelf[active],null,2)+'\n'],{type:'application/json'}),active+'-'+p.seed+'.orbit.json');};
$('export').onclick=()=>{if(valid){$('exportState').textContent='';$('exportDialog').showModal();}};
$('exportDialog').addEventListener('close',()=>{
  ++exportAttempt;exporter?.terminate();exporter=null;$('download').disabled=false;
});
$('download').onclick=()=>{
  if(!valid || exporter)return;
  const snapshot=structuredClone(p),width=Number($('size').value),height=width*11/13;
  const attempt=++exportAttempt;
  $('download').disabled=true;$('exportState').textContent='正在重新采样…';
  exporter=new Worker('./worker.js',{type:'module'});
  function release(message){if(attempt!==exportAttempt)return;exporter?.terminate();exporter=null;$('download').disabled=false;$('exportState').textContent=message;}
  exporter.onerror=()=>release('生成失败，请选择较小尺寸重试。');
  exporter.onmessage=({data})=>{
    if(attempt!==exportAttempt)return;
    if(data.error){release(data.error);return;}
    try{
      const canvas=element('canvas');paint(canvas,data);
      canvas.toBlob(blob=>{
        if(attempt!==exportAttempt)return;
        if(!blob){release('PNG 编码失败，请重试。');return;}
        download(blob,snapshot.id+'-'+snapshot.seed+'-'+width+'.png');
        release('已生成 '+width+' × '+height+' px 印样。');
      },'image/png');
    }catch(e){release('生成失败 · '+e.message);}
  };
  exporter.postMessage({p:snapshot,width,height,job:0});
};
build();activate(active);
if(recovered)$('notice').textContent='本地记录无效，已恢复可用印版。';
