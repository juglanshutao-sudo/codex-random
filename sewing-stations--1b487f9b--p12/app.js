'use strict';
const $=id=>document.getElementById(id);
let p=preset('bands'),sel=2,drag=null,lastCustom=null;
function normalize(model){return {format:model.format,output:model.output||'single',length:model.length,head:model.head,tail:model.tail,paper:model.paper,origin:model.origin,stations:model.stations};}
function presetKey(model){return ['bands','five'].find(key=>JSON.stringify(model)===JSON.stringify(preset(key)))||'custom';}
const headName=()=>p.origin==='head'?'书头':'书尾';
const station=()=>p.stations.find(s=>s.id===sel);
const name=id=>'S'+String(id).padStart(2,'0');
const msg=t=>{$('notice').textContent=t;};
const sorted=()=>p.stations.slice().sort((a,b)=>fromOrigin(p,a.c)-fromOrigin(p,b.c));
function preview(){
  const L=p.length,x0=58,x1=742,scale=(x1-x0)/L,xx=v=>x0+fromOrigin(p,v)*scale,fmt=v=>mm(v);
  let ticks='',labels='',bands='',markers='';
  const increment=[1,2,5,10,20,25,50,100,200].find(v=>L/v<=11)||200;
  for(let i=0;i<=L;i+=increment/5){
    const x=x0+i*scale,major=Math.abs(i/increment-Math.round(i/increment))<1e-7;
    ticks+='<path d="M'+x+' 60v-'+(major?10:5)+'"/>';
    if(major)labels+='<text x="'+x+'" y="44">'+fmt(i)+'</text>';
  }
  const headEnd=fromOrigin(p,p.head),tailEnd=fromOrigin(p,L-p.tail);
  const safeLo=Math.min(headEnd,tailEnd),safeHi=Math.max(headEnd,tailEnd);
  const endText=p.origin==='head'?'书尾':'书头';
  let index=0;
  for(const s of sorted()){
    const x=xx(s.c),active=s.id===sel,color=active?'#a64027':'#254a3d',hy=index++%2?201:178;
    if(s.kind==='band')bands+='<rect x="'+(x-s.w*scale/2)+'" y="79" width="'+s.w*scale+'" height="61" fill="url(#weave)" stroke="#ad9567"/>';
    const crosses=holes(s).map(h=>{const z=xx(h);return '<path d="M'+(z-4)+' 110h8 M'+z+' 104v12" stroke-width="2.4" stroke="'+color+'"/>';}).join('');
    markers+=crosses+'<g class="hit" data-station="'+s.id+'" tabindex="0" role="button" aria-label="选择 '+name(s.id)+'"><path d="M'+x+' 138V'+(hy-20)+'" stroke="'+color+'" stroke-dasharray="2 3"/><rect x="'+(x-20)+'" y="'+(hy-19)+'" width="40" height="20" rx="3" fill="'+(active?color:'#eeeade')+'" stroke="'+color+'"/><text x="'+x+'" y="'+(hy-5)+'" text-anchor="middle" fill="'+(active?'white':color)+'" font-weight="700" font-size="13">'+name(s.id)+'</text><rect x="'+(x-11)+'" y="90" width="22" height="'+(hy-90)+'" fill="transparent"/></g>';
  }
  const parts=pagePlan(p);
  const joins=parts.slice(1).map((part,i)=>{
    const middle=(part.lo+parts[i].hi)/2, x=x0+middle*scale;
    return '<path d="M'+x+' 66v81" stroke="#694878" stroke-dasharray="2 3"/><text x="'+x+'" y="68" text-anchor="middle" fill="#553465" font-size="12">J'+(i+1)+'</text>';
  }).join('');
  $('drawing').innerHTML='<svg viewBox="0 0 800 234" aria-label="针站布带与毫米尺" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="weave" patternUnits="userSpaceOnUse" width="5" height="5"><rect width="5" height="5" fill="#dec79a"/><path d="M-1 2l4 -4M0 6l7 -7M3 7l4 -4" stroke="#ab8d61" stroke-width=".6"/></pattern></defs><g font-family="monospace"><g text-anchor="middle" fill="#455d4d" font-size="13">'+labels+'</g><path d="M58 60H742" stroke="#637764"/><g stroke="#637764">'+ticks+'</g><rect x="48" y="78" width="708" height="70" rx="2" fill="#9aa890" opacity=".32"/><rect x="44" y="73" width="712" height="70" fill="#fcf7e5" stroke="#a69f82"/><rect x="'+x0+'" y="76" width="'+Math.max(0,Math.min(L,safeLo))*scale+'" height="64" fill="#ede9d8"/><rect x="'+(x0+Math.max(0,Math.min(L,safeHi))*scale)+'" y="76" width="'+Math.max(0,L-Math.max(0,safeHi))*scale+'" height="64" fill="#ede9d8"/>'+bands+'<path d="M58 110H742" stroke="#6d7666" stroke-dasharray="6 4"/><path d="M58 74v67M742 74v67" stroke="#4b6051"/>'+joins+markers+'<g fill="#355844" font-size="14" font-family="sans-serif"><text x="45" y="222">'+headName()+' · 0 mm</text><text x="754" y="222" text-anchor="end">'+endText+' · '+L+' mm</text></g></g></svg>';
}
function render(){
  const s=station(),r=inspect(p);
  for(const id of ['length','head','tail','paper','origin','output'])$(id).value=p[id]??'single';
  const key=presetKey(p);
  if((key==='custom'||lastCustom)&&!$('preset').querySelector('[value="custom"]'))$('preset').add(new Option('上次自定义方案','custom'));
  $('preset').value=key;
  $('stats').textContent=p.stations.length+' 针站　/　'+r.positions.length+' 孔';
  $('capacity').textContent='保留两端各 16 mm 纸边，单张可印书脊长 '+r.capacity+' mm。';
  const sheets=pagePlan(p);
  if(p.output==='tiles')$('capacity').textContent+=sheets.length===1?' 此样板可用一张纸。':' 将输出 '+sheets.length+' 张，邻页重合 12 mm。可在透光处对齐同号上下两个十字，再固定纸条。';
  $('errors').replaceChildren(...r.errors.map(t=>{const a=document.createElement('p');a.textContent=t;return a;}));
  $('pdf').disabled=!!r.errors.length;$('remove').disabled=p.stations.length===1;$('add').disabled=p.stations.length>=40;
  $('stations').innerHTML=sorted().map(a=>'<button data-id="'+a.id+'" aria-pressed="'+(a.id===sel)+'" class="'+(a.id===sel?'active':'')+'">'+name(a.id)+'</button>').join('');
  $('centerlabel').textContent='中心距'+headName()+'（mm）';
  $('center').value=fromOrigin(p,s.c);$('kind').value=s.kind;$('width').value=s.w;$('clear').value=s.a;
  $('width').disabled=$('clear').disabled=s.kind==='single';
  const coords=a=>holes(a).map(x=>fromOrigin(p,x)).sort((a,b)=>a-b).join(' / ');
  $('position').textContent=name(sel)+'　孔位 '+coords(s)+' mm（距'+headName()+'）';
  $('list').textContent=sorted().map(a=>name(a.id)+'　'+coords(a)+' mm').join('　·　');
  preview();
}
function commit(){
  if(presetKey(p)==='custom')lastCustom=structuredClone(p);
  render();
  try{
    localStorage.setItem('sewing-stations/current',JSON.stringify(p));
    if(lastCustom)localStorage.setItem('sewing-stations/custom',JSON.stringify(lastCustom));
  }catch{}
}
try{
  const saved=JSON.parse(localStorage.getItem('sewing-stations/custom'));
  if(schema(saved))lastCustom=normalize(saved);
  const q=JSON.parse(localStorage.getItem('sewing-stations/current'));
  if(schema(q)){p=normalize(q);sel=p.stations[0].id;if(presetKey(p)==='custom')lastCustom=structuredClone(p);}
}catch{}
$('preset').onchange=e=>{
  const custom=e.target.value==='custom';
  p=custom?structuredClone(lastCustom):preset(e.target.value);
  sel=p.stations[Math.min(1,p.stations.length-1)].id;
  msg(custom?'已恢复上次自定义的针孔、布带与纸型。':'已载入起始方案。');commit();
};
$('zoom').onclick=()=>{
  const large=$('drawing').classList.toggle('enlarged');
  $('zoom').setAttribute('aria-pressed',String(large));
  $('zoom').textContent=large?'显示全脊':'放大看刻度';
  $('viewhint').textContent=large?'左右滑动可查看两端。':'当前显示整条书脊。';
};
for(const id of ['head','tail','length','center','width','clear'])$(id).onchange=e=>{
  const field=e.target,n=field.valueAsNumber,range=id==='center'?[-1000,2000]:id==='length'?[20,1000]:[0,1000];
  if(!Number.isFinite(n)||n<range[0]||n>range[1]){msg('请输入 '+range[0]+' 至 '+range[1]+' 的有效毫米数。');render();return;}
  const s=station();
  if(id==='center')s.c=fromOrigin(p,n);
  else if(id==='width')s.w=mm(n);
  else if(id==='clear')s.a=mm(n);
  else p[id]=mm(n);
  msg('');commit();
};
for(const id of ['paper','origin','output'])$(id).onchange=e=>{p[id]=e.target.value;msg('');commit();};
$('kind').onchange=e=>{const s=station();s.kind=e.target.value;if(s.kind==='band'&&!s.w){s.w=12;s.a=1;}commit();};
$('stations').onclick=e=>{if(e.target.dataset.id){sel=Number(e.target.dataset.id);render();}};
$('add').onclick=()=>{
  const occupied=[p.head,...inspect(p).positions.map(a=>a.x).filter(v=>v>=p.head&&v<=p.length-p.tail),p.length-p.tail].sort((a,b)=>a-b);
  let gap=-1,centre=p.length/2;
  for(let i=1;i<occupied.length;i++){const a=occupied[i-1],b=occupied[i];if(b-a>gap&&!p.stations.some(s=>s.kind==='band'&&a>=holes(s)[0]&&b<=holes(s)[1])){gap=b-a;centre=(a+b)/2;}}
  sel=Math.max(...p.stations.map(s=>s.id))+1;
  if(sel>1e6){sel=1;while(p.stations.some(s=>s.id===sel))sel++;}
  p.stations.push(make(sel,mm(centre)));commit();
};
$('remove').onclick=()=>{if(p.stations.length>1){p.stations=p.stations.filter(s=>s.id!==sel);sel=p.stations[0].id;commit();}};
$('drawing').onpointerdown=e=>{const g=e.target.closest('[data-station]');if(!g)return;const svg=g.ownerSVGElement,rect=svg.getBoundingClientRect();sel=+g.dataset.station;drag={start:e.clientX,base:station().c,ratio:p.length/(684/800*rect.width),id:e.pointerId};$('drawing').setPointerCapture(e.pointerId);render();};
$('drawing').onpointermove=e=>{if(drag&&e.pointerId===drag.id){const d=(e.clientX-drag.start)*drag.ratio*(p.origin==='head'?1:-1);station().c=mm(Math.max(0,Math.min(p.length,Math.round((drag.base+d)*10)/10)));render();}};
$('drawing').onpointerup=$('drawing').onpointercancel=()=>{if(drag){drag=null;commit();}};
$('drawing').onkeydown=e=>{const id=e.target.closest('[data-station]')?.dataset.station;if(id&&['Enter',' '].includes(e.key)){e.preventDefault();sel=+id;render();$('center').focus();}};
function download(payload,type,filename){const a=document.createElement('a'),url=URL.createObjectURL(new Blob([payload],{type}));a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
$('pdf').onclick=()=>{download(makePDF(p),'application/pdf','sewing-stations-'+p.paper+'.pdf');msg('已导出纸样。打印时选“实际大小 / 100%”，并测量校准线。');};
$('save').onclick=()=>{download(JSON.stringify(p,null,2),'application/json','sewing-stations.json');msg('已保存可重新编辑的方案。');};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;
  try{if(f.size>200000)throw Error();const q=JSON.parse(await f.text());if(!schema(q))throw Error();p=normalize(q);sel=p.stations[0].id;msg('方案已打开。');commit();}catch{msg('无法打开：文件须为本工具保存的有效 JSON 方案。');}
  e.target.value='';
};
$('measured').oninput=e=>{const n=e.target.valueAsNumber;$('diagnosis').textContent=!Number.isFinite(n)||n<=0?'':Math.abs(n-100)<0.0001?'实测与标称一致。':'纸样比例为 '+mm(n)+'%，相差 '+mm(n-100)+' mm。关闭“适应页面”并重打复测。';};
render();
