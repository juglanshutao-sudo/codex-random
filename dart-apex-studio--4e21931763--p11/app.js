'use strict';
const $=id=>document.getElementById(id);
const G=Dart, O=DraftOutput, key='dart-atlas-project-v1';
let model=structuredClone(G.sample), result, mode='overlay', baseText='', storageOK=true;
function note(s,error=false){$('notice').textContent=s;$('notice').classList.toggle('error',error);}
try {
  const prev=localStorage.getItem(key);
  if(prev){const v=JSON.parse(prev);G.solve(v);model=v;note('已恢复上次编辑的净样。');}
} catch { note('上次草稿无法读取，已打开教学净样。',true); }
function change(next,message) {
  try {const valid=G.solve(next);model=next;result=valid;}
  catch(e){note(e.message+' 已保留上一份有效纸样。',true);return false;}
  try {localStorage.setItem(key,JSON.stringify(model));storageOK=true;}catch{storageOK=false;}
  render();note(message+(storageOK?'':' 浏览器存储不可用，请保存工程文件。'));return true;
}
const clone=()=>structuredClone(model), n=v=>Number(v.toFixed(2));
const point=p=>p.join(' ');
function draw(){
  const r=result, x=$('drawing'), box=O.box([...r.curves.flat(),...r.final.flat()]),[l,t,ri,b]=box;
  const height=b-t, scale=Math.max(height/405,(ri-l)/245,.15),pad=29*scale;
  const narrow=x.clientWidth<500;
  const side=narrow?39:110;
  x.setAttribute('viewBox',[l-side*scale,t-pad,ri-l+2*side*scale,height+2*pad].join(' '));
  const old=G.path(r.curves)+' L '+point(r.o)+' Z';
  const before=mode!=='result',after=mode!=='source';
  const lab=(p,dx,dy,txt,color,anchor='start')=>{
    let xx=p[0]+dx*scale,yy=p[1]+dy*scale;
    return '<path d="M '+point(p)+' L '+xx+' '+yy+'" stroke="'+color+'" fill="none" stroke-width=".7"/><text x="'+(xx+(anchor==='end'?-3:3)*scale)+'" y="'+(yy+2.2*scale)+'" text-anchor="'+anchor+'" font-size="'+(9*scale)+'" fill="'+color+'" stroke="#eeeee4" stroke-width="'+(2.4*scale)+'" paint-order="stroke" font-family="sans-serif">'+txt+'</text>';
  };
  const circle=(p,rad,fill,stroke)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="'+(rad*scale)+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+(1.4*scale)+'"/>';
  let art='<defs><pattern id="stripe" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M 0 0 V7" stroke="#a65e3c" stroke-opacity=".4" stroke-width="1"/></pattern></defs>';
  if(before)art+='<path d="'+old+'" fill="#d2d5c7" fill-opacity=".91"/>';
  if(after){
    art+='<path d="'+G.path(r.final)+'Z" fill="#f8f5e6" fill-opacity=".92"/>';
    art+='<path d="'+G.path(r.moved)+' L '+point(r.o)+'Z" fill="#cfddca"/>';
    art+='<path d="M '+point(r.o)+' L '+point(r.t)+' L '+point(r.t2)+'Z" fill="#e9d2af"/><path d="M '+point(r.o)+' L '+point(r.t)+' L '+point(r.t2)+'Z" fill="url(#stripe)"/>';
    art+='<path d="'+G.path(r.final)+'Z" fill="none" stroke="#255046" stroke-width="'+1.8*scale+'" stroke-linejoin="round"/>';
  }
  if(before)art+='<path d="'+old+'" fill="none" stroke="#6a7164" stroke-width="'+(mode==='source'?1.7:1.05)*scale+'" stroke-dasharray="'+(mode==='source'?'none':'4 3')+'"/>';
  if(after){
    art+='<path d="M '+point(r.o)+' L '+point(r.mid)+'" fill="none" stroke="#9e5239" stroke-dasharray="3 2"/><path d="M '+point(r.t)+' L '+point(r.tip)+' L '+point(r.t2)+'" fill="none" stroke="#a14932" stroke-width="'+1.7*scale+'"/>';
    art+=circle(r.tip,2.3,'#fff5db','#9b462f')+circle(r.t,3,'#f7f5e7','#a14932')+circle(r.t2,3,'#f7f5e7','#a14932');
    art+=lab(r.mid,narrow?8:20,-10,'新省口','#98412b',narrow?'end':'start');
  }else art+='<path d="M '+point(r.o)+' L '+point(r.t)+'" fill="none" stroke="#a14932" stroke-dasharray="4 2"/>'+circle(r.t,3,'#f7f5e7','#a14932');
  art+=circle(r.o,4,'#f9f6e8','#284f43')+'<g color="#284f43" stroke-width="1.2">'+O.mark(r.o,6*scale)+'</g>'+lab(r.o,-12,-14,'胸点','#294b3f','end');
  if(before)art+=lab(G.mix(r.a,r.b,.5),13,-13,'旧省口','#5c6356');
  const markPt=G.mix(r.curves[1][0],r.curves[1].at(-1),.70);
  if(model.name===G.sample.name) {
    const tx=markPt[0]+16*scale,ty=markPt[1]+6*scale;
    art+='<g transform="translate('+tx+' '+ty+') rotate(-90)" fill="#546653" font-family="monospace" font-size="'+7*scale+'" letter-spacing="'+1.4*scale+'"><text>FRONT BODICE</text></g>';
  }
  if(before)r.curves.forEach((c,i)=>{art+='<path data-edge="'+i+'" d="'+G.path([c])+'" fill="none" stroke="transparent" stroke-width="'+14*scale+'" style="cursor:crosshair" />';});
  x.innerHTML=art;
}
function render(){
  result=G.solve(model);
  $('edge').replaceChildren(...model.seams.map((s,i)=>new Option(s.name,String(i))));
  $('edge').value=String(model.target.edge);$('fraction').value=Math.round(model.target.t*100);
  $('fractionVal').textContent=n(model.target.t*100)+'%';$('offset').value=n(model.backoff);
  $('angle').innerHTML=n(Math.abs(result.rot)*180/Math.PI).toFixed(1)+'<small>°</small>';
  $('width').innerHTML=n(result.width).toFixed(1)+'<small> mm</small>';
  $('footname').textContent=model.name;document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===mode));
  draw();$('sheets').innerHTML=O.pages(model,result);
}
function update(changeFields,msg){const next=clone();changeFields(next);if(!change(next,msg))render();}
$('edge').onchange=()=>update(m=>{m.target={edge:Number($('edge').value),t:.5};},'已切换新省位置。');
$('fraction').oninput=()=>update(m=>{m.target.t=Number($('fraction').value)/100;},'已更新边线切口。');
$('offset').onchange=()=>update(m=>{m.backoff=$('offset').valueAsNumber;},'已重新连接缝止点。');
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;render();note(mode==='result'?'成样显示转动后的位置。选择「叠图」可点选原样边缘。':'点选原样边缘，或用右侧的位置菜单更改切口。');});
$('drawing').addEventListener('click',e=>{
 const edge=e.target.dataset.edge;
 if(edge===undefined)return;
 const svg=$('drawing'),p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse()),c=result.curves[Number(edge)];
 let best=.5,min=Infinity;
 for(let i=1;i<200;i++){const t=i/200,dist=G.dist([p.x,p.y],G.split(c,t)[1][0]);if(dist<min){min=dist;best=t;}}
 update(m=>{m.target={edge:Number(edge),t:best};},'已将新切口移到所选位置。');
});
new ResizeObserver(draw).observe($('drawing'));
function download(data,type,name){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
$('save').onclick=()=>{download(JSON.stringify(model,null,2)+'\n','application/json','dart-atlas.dart.json');note('已下载可编辑工程，可用「打开工程」继续制版。');};
$('open').onclick=()=>$('file').click();$('file').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{if(file.size>512000)throw Error('工程文件须小于 500 KB。');change(JSON.parse(await file.text()),'已打开工程。');}catch{note('读取失败，请选择有效的 dart-apex/1 JSON 工程（小于 500 KB）。原净样已保留。',true);}
};
$('svg').onclick=()=>{download(O.svg(model,result),'image/svg+xml','dart-atlas-1to1.svg');note('已导出毫米净样。按 100% 比例打印并核对 50 mm 标尺。');};
$('print').onclick=()=>{note('请选择 A4、100% 和无页眉页脚。打印后量取 50 mm 标尺。');window.print();};
$('edit').onclick=()=>{
 $('name').value=model.name;$('px').value=model.apex[0];$('py').value=model.apex[1];$('intake').value=G.dist(model.start,model.seams.at(-1).points.at(-1));
 baseText=JSON.stringify({start:model.start,seams:model.seams},null,2);$('outline').value=baseText;$('editerror').textContent='';$('editor').showModal();
};
$('apply').onclick=()=>{
 try{
  const m=clone(),apex=[$('px').valueAsNumber,$('py').valueAsNumber],width=$('intake').valueAsNumber;
  if(!apex.every(Number.isFinite)||!Number.isFinite(width)||width<=0)throw Error('请输入数值，旧省口宽须大于零。');
  m.name=$('name').value.trim();
  if($('outline').value!==baseText){
    const data=JSON.parse($('outline').value);m.start=data.start;m.seams=data.seams;
    if(width!==G.dist(model.start,model.seams.at(-1).points.at(-1)))throw Error('直接编辑省脚时，请通过两脚坐标设置宽度，或恢复旧省口宽输入。');
  }else{
    const a=m.start,b=m.seams.at(-1).points.at(-1),len=G.dist(a,b),u=[(b[0]-a[0])/len,(b[1]-a[1])/len];
    const projection=(apex[0]-a[0])*u[0]+(apex[1]-a[1])*u[1];
    m.start=[a[0]+u[0]*(projection-width/2),a[1]+u[1]*(projection-width/2)];
    m.seams.at(-1).points[m.seams.at(-1).points.length-1]=[a[0]+u[0]*(projection+width/2),a[1]+u[1]*(projection+width/2)];
  }
  m.apex=apex;G.solve(m);change(m,'基础净样已更新。');$('editor').close();
 }catch(e){$('editerror').textContent=e.message;}
};
render();
