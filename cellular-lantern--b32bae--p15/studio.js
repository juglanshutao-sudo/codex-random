const $=id=>document.getElementById(id);
const icons={folder:'M3 7h6l2 2h10l-2 10H3z M3 7V5h7l2 2h7v2',save:'M4 4h13l3 3v13H4z M8 4v6h8V4 M8 20v-6h8v6',print:'M7 8V3h10v5 M6 17H3V8h18v9h-3 M7 13h10v8H7z M17 11h1',box:'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5 M12 12v10',sliders:'M3 6h4m4 0h10 M3 12h10m4 0h4 M3 18h3m4 0h11 M7 4h4v4H7z M13 10h4v4h-4z M6 16h4v4H6z',orbit:'M3 14c-3-4 5-9 12-9s9 4 5 8c-3 3-9 6-16 5 M7 15l-4 3 5 2',book:'M3 5c4-1 7 0 9 2 2-2 5-3 9-2v14c-4-1-7-1-9 1-2-2-5-2-9-1z M12 7v13'};
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+icons[el.dataset.icon]+'"/></svg>');
let design=Plica.defaults(),selected=4,orbit=.6,frame=0,noticeTimer;
function tell(message){$('notice').textContent=message;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').textContent='',5000)}
try{const draft=localStorage.getItem('plica.design.v1');if(draft)design=Plica.validate(JSON.parse(draft))}catch{tell('Could not restore a local draft. Open a saved design to recover it.')}
function persist(){try{localStorage.setItem('plica.design.v1',JSON.stringify(design))}catch{tell('Local storage is unavailable. Use Save design to keep this pattern.')}}
function change(changes){try{const next=Plica.validate({...design,...changes});design=next;persist();update();return true}catch(err){tell(err.message);update();return false}}
function draw(){if(frame)return;frame=requestAnimationFrame(()=>{frame=0;renderAssembly($('object'),design,orbit)})}
function profileView(){
  const h=design.height,s=160/h,axis=150,top=14;
  const pts=design.profile.map(([y,r])=>[axis+r*s,top+160*y]);
  const coords=pts.map(p=>p.join(',')).join(' '),mirror=pts.map(([x,y])=>[2*axis-x,y].join(',')).join(' ');
  const lines=[];
  for(let i=0;i<=160;i+=20)lines.push('<path d="M30 '+(top+i)+'H283" stroke="#dcd8ca" stroke-width=".65"/>');
  for(let i=30;i<=290;i+=20)lines.push('<path d="M'+i+' 8V181" stroke="#dcd8ca" stroke-width=".65"/>');
  for(let i=0;i<=2;i++)lines.push('<text x="6" y="'+(top+i*80+3)+'" font-family="monospace" font-size="8" fill="#71695e">'+(h*i/2).toFixed(h%2&&i===1?1:0)+'</text>');
  $('editor').innerHTML=lines.join('')+'<polygon points="'+axis+','+top+' '+mirror+' '+axis+',174" fill="#dfd6c5" fill-opacity=".7"/><polygon points="'+axis+','+top+' '+coords+' '+axis+',174" fill="#dba38d" fill-opacity=".55" stroke="#9b4636" stroke-width="1.3"/><path d="M150 7V182" fill="none" stroke="#666658" stroke-dasharray="3 2"/>'+pts.map(([x,y],i)=>'<circle role="button" tabindex="0" aria-label="Point '+(i+1)+'" data-index="'+i+'" cx="'+x+'" cy="'+y+'" r="'+(i===selected?4.4:3)+'" fill="'+(i===selected?'#9b4636':'#fffaf0')+'" stroke="#944d3d" stroke-width="1.3"/>').join('');
}
let joinIndex=0;
function updateCalibration(){
  const x=$('gaugeX'), y=$('gaugeY'), result=$('calibration');
  if(x.validity.badInput||y.validity.badInput){result.textContent='Use positive measurements in millimetres.';return}
  if(!x.value||!y.value){result.textContent='Enter both measurements from the same printed sheet.';return}
  const scaleX=x.valueAsNumber/50, scaleY=y.valueAsNumber/50;
  if(!Number.isFinite(scaleX)||!Number.isFinite(scaleY)||scaleX<=0||scaleY<=0){result.textContent='Use positive measurements in millimetres.';return}
  const width=Math.max(...design.profile.map(p=>p[1]));
  result.textContent='Estimated cut width '+(width*scaleX).toFixed(2)+' mm × height '+(design.height*scaleY).toFixed(2)+' mm. X '+(scaleX*100).toFixed(1)+'%, Y '+(scaleY*100).toFixed(1)+'% of actual size.';
}
function updateAssembly(){
  joinIndex=Math.min(joinIndex,design.layers-1);
  const joins=Plica.bonds(design),join=joins[joinIndex],select=$('join');
  if(select.options.length!==design.layers)select.replaceChildren(...joins.map((b,i)=>new Option('Join '+b.from+' of '+design.layers,i)));
  select.value=joinIndex;$('prevJoin').disabled=joinIndex===0;$('nextJoin').disabled=joinIndex===design.layers-1;
  $('joinPhase').textContent='GUIDE '+join.phase+'  /  SHEET '+(join.phase==='A'?2:3);
  $('joinTitle').textContent='Leaf '+join.from+' to leaf '+join.to;
  const bands=Plica.rows(design).filter(r=>r.phase===join.phase).length;
  $('joinTip').textContent=join.to===1?'Closing seam. After the spine dries, fan the stack open and use the '+bands+' B rows to close the ring.':'Align top and spine. Apply '+bands+' glue rows on leaf '+join.from+' and place leaf '+join.to+' (color '+(join.to%2?1:2)+') on top.';
  updateCalibration();
}
$('join').onchange=e=>{joinIndex=+e.target.value;updateAssembly()};
$('prevJoin').onclick=()=>{joinIndex--;updateAssembly()};$('nextJoin').onclick=()=>{joinIndex++;updateAssembly()};
$('gaugeX').oninput=updateCalibration;$('gaugeY').oninput=updateCalibration;
function update(){
  selected=Math.max(0,Math.min(selected,design.profile.length-1));
  const R=Math.max(...design.profile.map(p=>p[1]));
  for(const key of ['name','height','layers','pitch','angle'])$(key).value=design[key];
  $('radius').value=+design.profile[selected][1].toFixed(1);
  $('angleVal').value=design.angle+'°';$('stageName').textContent=design.name;$('stagePalette').textContent=design.palette.toUpperCase()+'  /  TISSUE PAPER';
  $('stageSpec').textContent=design.layers+' leaves  ·  '+design.pitch+' mm pitch';
  $('specH').textContent=design.height+' mm';$('specD').textContent=+(R*2).toFixed(1)+' mm';$('specN').textContent=design.layers;
  const pointSelect=$('pointSelect');
  if(pointSelect.options.length!==design.profile.length){
    pointSelect.replaceChildren(...design.profile.map((_,i)=>new Option('Point '+(i+1)+' / '+design.profile.length,i)));
  }
  pointSelect.value=selected;
  $('remove').disabled=selected===0||selected===design.profile.length-1||design.profile.length<=3;
  const interval=selected===design.profile.length-1?selected-1:selected;
  $('add').disabled=design.profile.length>=32||design.profile[interval+1][0]-design.profile[interval][0]<.04;
  document.querySelectorAll('.shapes button').forEach(el=>el.setAttribute('aria-pressed',String(JSON.stringify(design.profile)===JSON.stringify(Plica.profiles[el.textContent]))));
  document.querySelectorAll('#swatches button').forEach(el=>el.setAttribute('aria-pressed',String(design.palette===el.textContent)));
  const rows=Plica.rows(design);$('phase').textContent='Guide A · '+rows.filter(r=>r.phase==='A').length+' rows   /   Guide B · '+rows.filter(r=>r.phase==='B').length+' rows. Last join '+design.layers+' → 1 uses guide B.';
  updateAssembly();profileView();draw();
}
for(const [name,points] of Object.entries(Plica.profiles)){
  const b=document.createElement('button'),coords=points.map(([t,r])=>[20+r*.21,2+t*26].join(','));
  const left=points.slice().reverse().map(([t,r])=>[20-r*.21,2+t*26].join(','));
  b.innerHTML='<svg viewBox="0 0 40 30" aria-hidden="true"><polygon points="'+coords.concat(left).join(' ')+'" fill="currentColor" opacity=".8"/><path d="M20 2v26" stroke="#fff6e9" fill="none"/></svg>'+name;
  b.onclick=()=>{selected=Math.floor(points.length/2);change({profile:points.map(p=>p.slice())})};$('shapes').append(b);
}
for(const [name,colors] of Object.entries(Plica.palettes)){
  const b=document.createElement('button');b.innerHTML='<i style="background:linear-gradient(110deg,'+colors[0]+' 50%,'+colors[1]+' 50%)"></i>'+name;b.onclick=()=>change({palette:name});$('swatches').append(b)
}
for(const page of ['profile','paper','assembly'])$(page+'Tab').onclick=()=>{for(const id of ['profile','paper','assembly']){$(id+'Tab').setAttribute('aria-pressed',String(id===page));$(id+'Pane').hidden=id!==page}if(page==='profile')profileView()};
for(const key of ['height','layers','pitch'])$(key).onchange=()=>change({[key]:Number($(key).value)});
$('name').onchange=()=>change({name:$('name').value.trim()});$('angle').oninput=e=>change({angle:+e.target.value});
function setPoint(t,r){const profile=design.profile.map(p=>p.slice());profile[selected]=[t,r];return change({profile})}
$('radius').onchange=()=>setPoint(design.profile[selected][0],+$('radius').value);
$('add').onclick=()=>{
  const profile=design.profile.map(p=>p.slice()),i=Math.min(selected,profile.length-2),[a,r]=profile[i],[b,s]=profile[i+1];
  selected=i+1;profile.splice(selected,0,[(a+b)/2,(r+s)/2]);change({profile});
};
$('remove').onclick=()=>{const profile=design.profile.map(p=>p.slice());profile.splice(selected,1);selected--;change({profile})};
$('pointSelect').onchange=e=>{selected=Number(e.target.value);update()};
const editor=$('editor');let dragPoint=false;
editor.onpointerdown=e=>{const node=e.target.closest('[data-index]');if(!node)return;selected=+node.dataset.index;dragPoint=true;editor.setPointerCapture(e.pointerId);update();};
editor.onpointermove=e=>{if(!dragPoint)return;const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(editor.getScreenCTM().inverse());
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));let t=design.profile[selected][0];
  if(selected>0&&selected<design.profile.length-1)t=clamp((pt.y-14)/160,design.profile[selected-1][0]+.02,design.profile[selected+1][0]-.02);
  setPoint(t,Math.round(clamp((pt.x-150)*design.height/160,5,85)*10)/10);
};
editor.onlostpointercapture=()=>dragPoint=false;
editor.onkeydown=e=>{
  const node=e.target.closest('[data-index]');if(!node)return;
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Enter',' '].includes(e.key))return;
  e.preventDefault();selected=+node.dataset.index;
  const [t,r]=design.profile[selected],step=e.shiftKey?5:1;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight')setPoint(t,Math.max(5,Math.min(85,r+(e.key==='ArrowRight'?step:-step))));
  else if((e.key==='ArrowUp'||e.key==='ArrowDown')&&selected>0&&selected<design.profile.length-1){
    const lo=design.profile[selected-1][0]+.02,hi=design.profile[selected+1][0]-.02;
    setPoint(Math.min(hi,Math.max(lo,t+(e.key==='ArrowDown'?step:-step)/design.height)),r);
  }else update();
  editor.querySelector('[data-index="'+selected+'"]').focus();
};
let orbitDrag=null;const object=$('object');object.onpointerdown=e=>{orbitDrag=[e.clientX,orbit];object.setPointerCapture(e.pointerId)};
object.onpointermove=e=>{if(orbitDrag){orbit=orbitDrag[1]+(e.clientX-orbitDrag[0])*.012;draw()}};object.onlostpointercapture=()=>orbitDrag=null;
object.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();orbit+=e.key==='ArrowLeft'?-.15:.15;draw()}};
function download(text,name,type){const blob=new Blob([text],{type}),url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)}
const fileName=()=>design.name.replace(/[^\p{L}\p{N}-]+/gu,'-').slice(0,60)||'lantern';
$('save').onclick=()=>{download(JSON.stringify(design,null,2),fileName()+'.plica.json','application/json');tell('Design file prepared.')};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>65536)throw Error('Design exceeds 64 KB.');const next=Plica.validate(JSON.parse(await f.text()));design=next;selected=0;persist();update();tell('Opened '+design.name)}catch(err){tell('Could not open file. '+err.message)}e.target.value=''};
function printSheets(){$('printPages').innerHTML=packetNames.map((_,i)=>'<div class="printpage">'+sheetSVG(design,i)+'</div>').join('')}
$('packet').onclick=()=>{$('pages').replaceChildren();packetNames.forEach((n,i)=>{const b=document.createElement('button');b.textContent='0'+(i+1)+'   '+n+'  ↓';b.onclick=()=>download(sheetSVG(design,i),fileName()+'-'+(i+1)+'.svg','image/svg+xml');$('pages').append(b)});$('packetDialog').showModal()};
$('print').onclick=()=>{$('packetDialog').close();printSheets();window.print()};window.addEventListener('beforeprint',printSheets);$('close').onclick=()=>$('packetDialog').close();
new ResizeObserver(draw).observe($('stage'));update();
