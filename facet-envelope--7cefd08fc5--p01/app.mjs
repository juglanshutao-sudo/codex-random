import {at, sweep} from './model.mjs';
const $ = id => document.getElementById(id);
const svgNS = 'http://www.w3.org/2000/svg';
function mark(root,type,attrs,label) {
  const el = document.createElementNS(svgNS,type);
  for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
  if (label!==undefined) el.textContent=label;
  root.append(el);
  return el;
}
let rows = await (await fetch('./examples/square.json')).json(), trace, phaseFactor=null, profile=[];
function drawShape(s,family) {
  const svg=$('crystal');
  svg.replaceChildren();
  const extent=Math.max(...s.vertices.flat().map(Math.abs));
  const zoom=93/extent;
  const line=(x1,y1,x2,y2,attrs)=>mark(svg,'line',{x1,y1,x2,y2,...attrs});
  for (let n=-150;n<=150;n+=25) {
    line(n,-113,n,113,{stroke:'#d6dfcf','stroke-width':.55});
    line(-174,n,174,n,{stroke:'#d6dfcf','stroke-width':.55});
  }
  for (const r of s.faces) {
    const x=r.energy*r.nx*zoom, y=-r.energy*r.ny*zoom;
    line(x-500*r.ny,y-500*r.nx,x+500*r.ny,y+500*r.nx,
      {stroke:'#8b9a88','stroke-dasharray':'3 4','stroke-width':.8});
  }
  mark(svg,'polygon',{points:s.vertices.map(v=>[v[0]*zoom,-v[1]*zoom].join(',')).join(' '),fill:'#b7cbb1','fill-opacity':.74});
  for (const r of s.faces.filter(r=>r.length>0)) {
    line(r.start[0]*zoom,-r.start[1]*zoom,r.end[0]*zoom,-r.end[1]*zoom,
      {stroke:r.family===family?'#98451d':'#216356','stroke-width':3.2,'stroke-linecap':'round'});
  }
  line(-4,0,4,0,{stroke:'#243c33'}); line(0,-4,0,4,{stroke:'#243c33'});
  mark(svg,'text',{x:-170,y:115,fill:'#47594f','font-size':9},'Scale');
  line(-122,111,-82,111,{stroke:'#47594f','stroke-width':1.3});
  mark(svg,'text',{x:-77,y:115,fill:'#47594f','font-size':9},(40/zoom).toPrecision(2)+' u');
}

function drawTrace(factor) {
  const svg=$('trace'); svg.replaceChildren();
  const width=window.matchMedia('(max-width:630px)').matches ? 360 : 620;
  svg.setAttribute('viewBox','0 0 '+width+' 92');
  const x=v=>36+(v-.5)/1.2*(width-60), y=v=>68-v*52;
  const line=(x1,y1,x2,y2,attrs)=>mark(svg,'line',{x1,y1,x2,y2,...attrs});
  for(const value of [0,1]) {
    line(x(.5),y(value),x(1.7),y(value),{stroke:'#c6cdc2','stroke-width':1});
    mark(svg,'text',{x:0,y:y(value)+4,fill:'#47594f','font-size':11},(100*value)+'%');
  }
  for(const value of [.5,.8,1.1,1.4,1.7])
    mark(svg,'text',{x:x(value),y:86,'text-anchor':'middle',fill:'#47594f','font-size':11},value.toFixed(2));
  for(const e of trace.brackets) line(x(e.low),12,x(e.low),68,{'stroke-dasharray':'3 3',stroke:'#778475'});
  mark(svg,'polyline',{fill:'none',stroke:'#98451d','stroke-width':2.4,points:profile.map(p=>[x(p.x),y(p.selectedLength/p.perimeter)].join(',')).join(' ')});
  line(x(factor),11,x(factor),70,{stroke:'#243c33','stroke-width':1.2});
  const s=at(rows,$('family').value,factor);
  const share=s.faces.filter(r=>r.family===$('family').value).reduce((v,r)=>v+r.length,0)/s.perimeter;
  mark(svg,'circle',{cx:x(factor),cy:y(share),r:3.4,fill:'#98451d',stroke:'white'});
}

function phases(family) {
  const cuts=[.5,...trace.brackets.map(b=>b.value),1.7];
  const select=$('phase');
  select.replaceChildren(new Option('Choose an energy interval',''));
  const extra=[];
  for(let i=1;i<cuts.length;i++){
    const mid=(cuts[i-1]+cuts[i])/2;
    const s=at(rows,family,mid);
    select.add(new Option(cuts[i-1].toFixed(6)+' – '+cuts[i].toFixed(6)+'× · '+s.active.length+' edges',String(mid)));
    for(const x of [cuts[i-1],mid,cuts[i]]) {
      const p=at(rows,family,x);
      extra.push({x,perimeter:p.perimeter,selectedLength:p.faces.filter(r=>r.family===family)
        .reduce((sum,r)=>sum+r.length,0)});
    }
  }
  profile=[...trace.points,...extra].sort((a,b)=>a.x-b.x);
}

function render(recompute=false) {
  const family=$('family').value, factor=phaseFactor??Number($('slider').value);
  if(recompute){trace=sweep(rows,family); phases(family); }
  const s=at(rows,family,factor);
  $('out').value=factor.toFixed(phaseFactor===null?3:6)+'×'; $('count').textContent=s.active.length; $('area').textContent=s.area.toPrecision(4);
  const shortest=s.faces.filter(r=>r.length>0).reduce((a,b)=>a.length<=b.length?a:b);
  $('shortest').textContent='Shortest edge · '+shortest.angle+'° normal · '+shortest.length.toPrecision(3)+' u';
  drawShape(s,family); drawTrace(factor);
  $('events').textContent=trace.brackets.length?'Detected transitions at '+trace.brackets.map(e=>e.value.toFixed(6)+'×').join(', '):'No internal transitions found.';
  $('table').replaceChildren(...s.faces.map(r=>{
    const row=document.createElement('tr');
    for (const value of [r.angle+'°',r.family,r.energy.toPrecision(4),r.length.toPrecision(4)]) {
      const cell=document.createElement('td'); cell.textContent=value; row.append(cell);
    }
    return row;
  }));
}

function setRows(input) {
  const names=[...new Set(input.map(r=>r.family))];
  const family=names.includes('Diagonal')?'Diagonal':names[0];
  for (const name of names) { at(input,name,.5); at(input,name,1.7); }
  sweep(input,family); // Validate before replacing the last working experiment.
  rows=input; phaseFactor=null;
  $('family').replaceChildren(...names.map(name=>new Option(name,name)));
  $('family').value=family; $('slider').value=1;
  render(true);
}
$('editor').value=rows.map(r=>[r.angle,r.energy,r.family].join(', ')).join('\n');
setRows(rows);
$('family').addEventListener('change',()=>{phaseFactor=null;render(true);});
$('slider').addEventListener('input',()=>{phaseFactor=null;$('phase').value='';render();});
$('apply').addEventListener('click',()=>{
  try {
    const input=$('editor').value.trim().split(/\n/).map((s,i)=>{
      const parts=s.split(',').map(v=>v.trim());
      if(parts.length!==3 || parts.some(v=>!v)) throw Error('Incomplete row '+(i+1)+'.');
      return {angle:Number(parts[0]),energy:Number(parts[1]),family:parts[2]};
    });
    setRows(input); $('error').textContent='';
  } catch(e) {$('error').textContent=e.message;}
});

window.matchMedia('(max-width:630px)').addEventListener('change',()=>render());

$('phase').addEventListener('change',()=>{
  phaseFactor=$('phase').value ? Number($('phase').value) : null;
  if(phaseFactor!==null) $('slider').value=String(phaseFactor);
  render();
});
$('split').addEventListener('click',async()=>{
  try{
    const response=await fetch('./examples/split.json');
    if(!response.ok) throw Error('Could not load the split-energy example.');
    const input=await response.json();
    setRows(input);
    $('editor').value=input.map(r=>[r.angle,r.energy,r.family].join(', ')).join('\n');
    $('error').textContent='';
  } catch(e) {$('error').textContent=e.message;}
});
