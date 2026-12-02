import {defaults,codes,sheet,path,exportSVG,format,bounds} from './sheet.mjs';
const $=id=>document.getElementById(id);
const inputs={};
const key='kerfnest.design.v1';
const fields=[
  ['width','Width','sizes','mm'],['depth','Depth','sizes','mm'],['height','Height','sizes','mm'],
  ['thickness','Thickness','material','mm'],['kerf','Cutting kerf','material','mm'],['fingers','Segments per edge','material','']
];
let initial={...defaults},plan,settings,selected='Lid',view='cut',storageOK=true;
try {
  const saved=JSON.parse(localStorage.getItem(key)||'null');
  if(saved){sheet(saved);initial=saved;}
} catch { /* A stale or damaged draft opens at the defaults. */ }
for(const [name,title,container,unit] of fields){
  const row=document.createElement('div');
  row.className='field';
  row.innerHTML='<label for="'+name+'">'+title+'</label><div class="input-wrap"><input id="'+name+'" type="number" step="'+(name==='fingers'?'2':'any')+'" inputmode="'+(name==='fingers'?'numeric':'decimal')+'"><span>'+unit+'</span></div>';
  $(container).append(row);
  inputs[name]=$(name);
  if(name==='fingers'){inputs[name].min=3;inputs[name].max=51;}
  inputs[name].value=initial[name];
  inputs[name].addEventListener('input',update);
}
for(const [name,code] of Object.entries(codes)) $('panel').add(new Option(code+' · '+name,name));
function select(name){
  selected=name;$('panel').value=name;draw();
}
function switchView(next){
  view=next;
  $('cutview').setAttribute('aria-pressed',String(view==='cut'));
  $('assemblyview').setAttribute('aria-pressed',String(view==='assembly'));draw();
}
$('cutview').onclick=()=>switchView('cut');$('assemblyview').onclick=()=>switchView('assembly');
$('panel').onchange=()=>select($('panel').value);
$('canvas').addEventListener('click',event=>{
  const group=event.target.closest('[data-panel]');
  if(group && plan) select(group.dataset.panel);
});
$('reset').onclick=()=>{for(const [key,v] of Object.entries(defaults))inputs[key].value=v;update();$('feedback').textContent='Default box settings restored.';};
$('download').onclick=()=>{
  if(!plan)return;
  const url=URL.createObjectURL(new Blob([exportSVG(plan)],{type:'image/svg+xml'}));
  const link=document.createElement('a');link.href=url;link.download='kerfnest-'+[settings.width,settings.depth,settings.height].map(format).join('x')+'mm.svg';
  link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  $('feedback').textContent='Exported six closed contours at millimetre scale.';
};
function drawCut(){
  const {width:w,height:h}=plan;
  const padding=Math.max(w,h)*.034;
  $('canvas').setAttribute('viewBox',[-padding,-padding,w+2*padding,h+2*padding].join(' '));
  $('view-title').textContent='PLAN VIEW';$('sheet-size').textContent=format(w)+' × '+format(h)+' mm';
  return plan.panels.map(p=>{
    const active=p.name===selected;
    const cx=p.dx+(p.bounds.left+p.bounds.right)/2, cy=p.dy+(p.bounds.top+p.bounds.bottom)/2;
    const fontSize=Math.min(w*(window.matchMedia('(max-width:660px)').matches?.038:.024),p.length*.19,p.extent*.22);
    const label='text-anchor="middle" pointer-events="none" fill="#23392e"';
    return '<g data-panel="'+p.name+'"><title>'+p.name+' cut contour</title><path d="'+path(p.cut,p.dx,p.dy)+'" fill="'+(active?'#e9a16b':'#c6cfaf')+'" stroke="'+(active?'#fbd1aa':'#d7e4c6')+'" vector-effect="non-scaling-stroke" stroke-width="1.35"/><text '+label+' x="'+cx+'" y="'+(cy-fontSize*.65)+'" font-size="'+(fontSize*.52)+'" font-family="monospace">'+codes[p.name]+'</text><text '+label+' x="'+cx+'" y="'+(cy+fontSize*.55)+'" font-size="'+fontSize+'" font-family="Georgia,serif">'+p.name+'</text></g>';
  }).join('');
}
function drawAssembly(){
  const dims=[settings.width,settings.depth,settings.height].map(v=>v+2*settings.thickness);
  const spread=Math.max(...dims)*.18;
  const project=([x,y,z])=>[(x-y)*.866,(x+y)*.42-z];
  const polygon=(points,face,fill)=>({points:points.map(project),face,fill,order:points.reduce((s,[x,y,z])=>s+x+y+z*1.19,0)/points.length});
  const faces=plan.panels.flatMap(p=>{
    const normal=p.high?1:-1, near=(p.high?dims[p.axis]:0)+normal*spread, far=near-normal*settings.thickness;
    const at=(point,depth)=>{
      const out=[];out[p.axis]=depth;out[p.uAxis]=point[0];out[p.vAxis]=point[1];return out;
    };
    const shape=p.nominal.map(point=>at(point,near)), inner=p.nominal.map(point=>at(point,far));
    const active=p.name===selected;
    const color=active?'#e9a16b':['#a9b496','#b9c2a3','#c7d0b0'][p.axis];
    return [polygon(shape,p.name,color),polygon(inner,p.name,color),...shape.map((v,i)=>{
      const j=(i+1)%shape.length;
      return polygon([v,shape[j],inner[j],inner[i]],p.name,active?'#b87951':'#8c9c80');
    })];
  });
  // Keep each separated plate together, then paint its nearer surface last.
  const centerDepth=name=>{
    const p=plan.panels.find(f=>f.name===name);
    return (p.high?1:-1)*(dims[p.axis]/2+spread)*(p.axis===2?1.19:1);
  };
  faces.sort((a,b)=>centerDepth(a.face)-centerDepth(b.face)||a.order-b.order);
  const ext=bounds(faces.flatMap(f=>f.points)),w=ext.right-ext.left,h=ext.bottom-ext.top,pad=Math.max(w,h)*.06;
  $('canvas').setAttribute('viewBox',[ext.left-pad,ext.top-pad,w+2*pad,h+2*pad].join(' '));
  $('view-title').textContent='EXPLODED ASSEMBLY';$('sheet-size').textContent='6 panels · 12 seams';
  return faces.map(f=>'<g data-panel="'+f.face+'"><title>'+f.face+'</title><path d="'+path(f.points)+'" fill="'+f.fill+'" stroke="#4d614d" stroke-width=".55" vector-effect="non-scaling-stroke"/></g>').join('');
}
function draw(){
  if(!plan) return;
  const p=plan.panels.find(f=>f.name===selected);
  $('canvas').innerHTML='<title id="canvas-title">'+(view==='cut'?'Six nested cut profiles':'Exploded six-panel box')+', '+selected+' selected</title>'+(view==='cut'?drawCut():drawAssembly());
  $('extent').textContent=format(p.length)+' × '+format(p.extent)+' mm';
  $('segments').textContent=settings.fingers+' / edge';
  $('outside').textContent=[settings.width,settings.depth,settings.height].map(v=>format(v+2*settings.thickness)).join(' × ')+' mm';
}
function update(){
  settings=Object.fromEntries(Object.entries(inputs).map(([id,input])=>[id,input.valueAsNumber]));
  $('feedback').textContent='';
  try{
    plan=sheet(settings);$('error').hidden=true;$('download').disabled=false;$('panel').disabled=false;
    try{localStorage.setItem(key,JSON.stringify(settings));storageOK=true;}catch{storageOK=false;}
    $('storage').textContent=storageOK?'Saved on this device':'Session only';
    draw();
  }catch(error){
    plan=null;$('download').disabled=true;$('panel').disabled=true;
    $('error').textContent=error.message;$('error').hidden=false;
    $('storage').textContent='Unapplied changes';$('view-title').textContent='DRAWING PAUSED';$('sheet-size').textContent='';
    $('canvas').setAttribute('viewBox','0 0 300 120');
    $('canvas').innerHTML='<title id="canvas-title">Invalid box settings</title><text x="150" y="63" text-anchor="middle" font-size="9" fill="#f3eada">Adjust the values in Box settings.</text>';
    for(const id of ['segments','extent','outside'])$(id).textContent='—';
  }
}
update();
