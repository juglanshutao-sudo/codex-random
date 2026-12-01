'use strict';
const G=MirrorGeometry, M=CutMotif, $=id=>document.getElementById(id);
const inks={
  pelagic:{name:'Pelagic',paper:'#123a3b',body:'#ed977a',fin:'#b6d8a6',tail:'#e4bc77',light:'#faddac',eye:'#f8ebbd'},
  persimmon:{name:'Persimmon',paper:'#4b2830',body:'#f4ad54',fin:'#fedab6',tail:'#e88379',light:'#ffdeb3',eye:'#fff2cb'},
  indigo:{name:'Indigo',paper:'#24354b',body:'#cfb9db',fin:'#b9dcd7',tail:'#e1ad9f',light:'#e7dae9',eye:'#faf0d9'}
};
const cleanOffsets=()=>[[0,0],[0,0],[0,0]];
let state={format:'mirror-disk',version:1,sides:5,depth:4,ink:'pelagic',guides:false,offsets:cleanOffsets()};
const cache=new Map(), raw=[M.samples(2),M.samples(3),M.samples(6)];
const fmt=n=>(100*n).toFixed(2);
function path(points){return 'M'+points.map(([x,y])=>fmt(x)+' '+fmt(y)).join('L')+'Z'}
function active(v){return String(v)}
function report(message){$('status').textContent=message}
function shapes(){
  return raw.map(level=>level.map(p=>({ink:p.ink,points:p.points.map(pt=>M.deform(pt,state.offsets))})));
}
function chamberSide(o,sides){
  const m=o.mirrors[0],dist=Math.hypot(m.x,m.y);
  const vertex=dist*Math.cos(Math.PI/sides)-Math.sqrt((dist*Math.cos(Math.PI/sides))**2-1);
  const vertices=Array.from({length:sides},(_,n)=>{
    const angle=n*2*Math.PI/sides-Math.PI/2;
    return [vertex*Math.cos(angle),vertex*Math.sin(angle)];
  });
  return o.mirrors.flatMap((mirror,i)=>{
    const first=vertices[i], last=vertices[(i+1)%sides];
    const start=Math.atan2(first[1]-mirror.y,first[0]-mirror.x);
    let delta=Math.atan2(last[1]-mirror.y,last[0]-mirror.x)-start;
    delta=Math.atan2(Math.sin(delta),Math.cos(delta));
    return Array.from({length:9},(_,j)=>{
      const theta=start+delta*j/9;
      return [mirror.x+mirror.radius*Math.cos(theta),mirror.y+mirror.radius*Math.sin(theta)];
    });
  });
}
function fishColor(palette, role, parity){
  if(role==='ink') return palette.paper;
  if(parity && role==='body')return palette.fin;
  if(parity && role==='fin')return palette.body;
  return palette[role];
}
let artwork='',lastOrbit;
function render(){
  const key=state.sides+'-'+state.depth;
  if(!cache.has(key))cache.set(key,G.orbit(state.sides,state.depth));
  const o=cache.get(key),palette=inks[state.ink], levels=shapes();
  lastOrbit=o;
  const outlines=state.guides?chamberSide(o,state.sides):[];
  const body=['<circle r="100" fill="'+palette.paper+'"/>'];
  for(const tile of o.visible){
    const [cx,cy]=tile.center,scale=1-cx*cx-cy*cy;
    const size=scale*o.inradius;
    if(outlines.length)body.push('<path d="'+path(outlines.map(p=>G.point(tile.t,p)))+'" fill="none" stroke="'+palette.light+'" stroke-opacity=".44" stroke-width=".23"/>');
    const parts=levels[size>.20?2:size>.058?1:0];
    const max=size>.065?parts.length:size>.024?8:5;
    for(const part of parts.slice(0,max)){
      const points=part.points.map(([x,y])=>G.point(tile.t,[x*o.inradius*.96,y*o.inradius*.96]));
      body.push('<path fill="'+fishColor(palette,part.ink,tile.depth%2)+'" d="'+path(points)+'"/>');
    }
  }
  body.push('<circle r="101.2" fill="none" stroke="'+palette.paper+'" stroke-width=".36"/>');
  artwork=body.join('');
  $('drawing').innerHTML=artwork;
  $('drawing').setAttribute('aria-label',o.visible.length+' fish impressions in a '+state.sides+'-mirror Poincaré disk.');
  $('count').textContent=o.visible.length.toLocaleString();
  $('plateRef').textContent='MD / 0'+state.sides;
  $('depth').value=state.depth;$('depthVal').textContent=String(state.depth).padStart(2,'0');
  $('guides').checked=state.guides;
  $('systems').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',active(+b.dataset.sides===state.sides)));
  $('palettes').querySelectorAll('button').forEach(b=>{
    const selected=b.dataset.ink===state.ink;b.setAttribute('aria-pressed',active(selected));b.querySelector('.tick').textContent=selected?'✓':'';
  });
}
for(const sides of [5,6,7]){
  const button=document.createElement('button');
  const poly=Array.from({length:sides},(_,i)=>{const a=i*2*Math.PI/sides-Math.PI/2;return [12+9*Math.cos(a),12+9*Math.sin(a)].join(',')}).join(' ');
  button.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><polygon points="'+poly+'"/></svg>'+sides;
  button.dataset.sides=sides;button.setAttribute('aria-label',sides+' mirrors');
  button.onclick=()=>{state.sides=sides;render()};$('systems').append(button);
}
for(const [key,p] of Object.entries(inks)){
  const b=document.createElement('button');b.className='palette';b.dataset.ink=key;
  b.innerHTML='<span class="swatches" aria-hidden="true">'+[p.paper,p.body,p.fin,p.tail].map(c=>'<i style="background:'+c+'"></i>').join('')+'</span>'+p.name+'<span class="tick" aria-hidden="true"></span>';
  b.onclick=()=>{state.ink=key;render()};$('palettes').append(b);
}
$('depth').oninput=e=>{state.depth=+e.target.value;render()};
$('guides').onchange=e=>{state.guides=e.target.checked;render()};
function validate(s){
  const offsets=s?.offsets;
  if(s?.format!=='mirror-disk'||s.version!==1||![5,6,7].includes(s.sides)||!Number.isInteger(s.depth)||s.depth<0||s.depth>5||!Object.hasOwn(inks,s.ink)||typeof s.guides!=='boolean'||!Array.isArray(offsets)||offsets.length!==3||!offsets.every(p=>Array.isArray(p)&&p.length===2&&p.every(v=>typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=.35)))throw Error('Unsupported design data.');
  return {format:'mirror-disk',version:1,sides:s.sides,depth:s.depth,ink:s.ink,guides:s.guides,offsets:offsets.map(p=>p.slice())};
}
function exportSVG(){
  const print='<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="1200" viewBox="-107 -107 214 214"><title>Shoal in a disk</title><desc>'+lastOrbit.visible.length+' reflected fish, '+state.sides+' mirrors and '+state.depth+' reflection layers.</desc><metadata id="mirror-disk-design">'+JSON.stringify(state)+'</metadata><rect x="-107" y="-107" width="214" height="214" fill="#f5f2e8"/>'+artwork+'</svg>';
  const url=URL.createObjectURL(new Blob([print],{type:'image/svg+xml'}));
  const a=document.createElement('a');a.href=url;a.download='shoal-'+state.sides+'m-'+state.depth+'d.svg';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
  report('SVG exported. Open this print to keep editing.');
}
$('export').onclick=exportSVG;$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0]; if(!file)return;
  try{
    if(file.size>12_000_000)throw Error('The print exceeds 12 MB.');
    const doc=new DOMParser().parseFromString(await file.text(),'image/svg+xml');
    const metadata=doc.getElementById('mirror-disk-design');
    if(doc.querySelector('parsererror')||!metadata)throw Error('Choose an SVG exported by Mirror Disk.');
    state=validate(JSON.parse(metadata.textContent));render();report('Opened '+file.name+'.');
  }catch(error){report('Could not open this print. '+error.message)}finally{e.target.value=''}
};
const handleNames=['Tail','Head','Lower fin'];
function drawEditor(){
  const p=inks[state.ink],svg=$('editorSvg');
  svg.style.background=p.paper;
  let field=svg.querySelector('g');
  if(!field){
    field=document.createElementNS('http://www.w3.org/2000/svg','g');svg.append(field);
    M.anchors.forEach((_,i)=>{
      const h=document.createElementNS('http://www.w3.org/2000/svg','circle');
      for(const [name,value] of Object.entries({class:'handle',r:6,tabindex:0,role:'button','aria-label':handleNames[i]+' shape handle','data-index':i}))h.setAttribute(name,value);
      h.onfocus=()=>{$('pointName').textContent=handleNames[i]+' handle'};
      h.onkeydown=e=>{
        const dirs={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
        if(!Object.hasOwn(dirs,e.key))return;
        e.preventDefault();const [dx,dy]=dirs[e.key];
        move(i,state.offsets[i][0]+dx*.035,state.offsets[i][1]+dy*.035);
      };
      svg.append(h);
    });
  }
  field.innerHTML=shapes()[2].map(part=>'<path fill="'+fishColor(p,part.ink,false)+'" d="'+path(part.points)+'"/>').join('');
  svg.querySelectorAll('.handle').forEach((h,i)=>{
    h.setAttribute('cx',(M.anchors[i][0]+state.offsets[i][0])*100);h.setAttribute('cy',(M.anchors[i][1]+state.offsets[i][1])*100);
  });
}
function move(i,x,y){state.offsets[i]=[x,y].map(v=>Math.max(-.35,Math.min(.35,v)));drawEditor()}
let drag=null;
$('editorSvg').onpointerdown=e=>{
  if(!e.target.matches('.handle'))return;
  drag=+e.target.dataset.index;e.target.focus();$('editorSvg').setPointerCapture(e.pointerId);
};
$('editorSvg').onpointermove=e=>{
  if(drag===null)return;
  const loc=new DOMPoint(e.clientX,e.clientY).matrixTransform($('editorSvg').getScreenCTM().inverse());
  move(drag,loc.x/100-M.anchors[drag][0],loc.y/100-M.anchors[drag][1]);
};
$('editorSvg').onlostpointercapture=()=>{drag=null};
$('edit').onclick=()=>{drawEditor();$('editor').showModal();$('edit').setAttribute('aria-expanded','true')};
$('done').onclick=()=>$('editor').close();
$('editor').onclose=()=>{render();$('edit').setAttribute('aria-expanded','false');$('edit').focus()};
$('reset').onclick=()=>{state.offsets=cleanOffsets();drawEditor();$('pointName').textContent='Original shape restored'};
render();
