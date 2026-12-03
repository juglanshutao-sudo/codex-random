'use strict';
const $=id=>document.getElementById(id);
const el=(name,attrs={},text='')=>{
  const node=document.createElementNS('http://www.w3.org/2000/svg',name);
  Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,v));
  node.textContent=text;return node;
};
const fmt=n=>Number(n.toFixed(2)).toFixed(2);
const signed=n=>(n>=0?'+':'−')+fmt(Math.abs(n));
let pattern,report,idx=1,fraction=0.5,drag=null,transforms;
const announce=message=>{$('msg').textContent=message;};
function apply(p,index=0){
  const next=Seams.analyze(p);pattern=p;report=next;idx=index;drag=null;
  if(idx>=report.rows.length)idx=0;
  $('source').value=JSON.stringify(p,null,2);draw();table();panel();suggestNotch();
}
function panel(){
  const r=report.rows[idx],range=r.range;
  $('section').textContent=r.from+' → '+r.to;
  $('ease').innerHTML='<strong>'+signed(r.ease)+' <small>mm</small></strong>Section ease · target '+range.join(' to ')+' mm';
  $('armLen').textContent=fmt(r.armLength)+' mm';$('capLen').textContent=fmt(r.capLength)+' mm';
  $('pct').textContent=Math.round(fraction*100)+'%';
  $('walkRead').textContent='Cap '+fmt(r.capLength*fraction)+' / arm '+fmt(r.armLength*fraction)+' mm';
  $('prev').disabled=idx===0;$('next').disabled=idx===report.rows.length-1;
  $('summary').textContent='Total '+signed(report.total)+' mm · '+report.outside+' outside target';
}
function table(){
  const body=$('rows');body.replaceChildren();
  report.rows.forEach((r,i)=>{
    const tr=document.createElement('tr');tr.classList.toggle('active',i===idx);
    const cell=(key,value)=>{
      const td=document.createElement('td');td.dataset.key=key;td.textContent=value;tr.append(td);return td;
    };
    const btn=document.createElement('button');btn.textContent=(i+1)+'  '+r.from+' → '+r.to;
    btn.onclick=()=>select(i);cell('','').append(btn);
    cell('Cap',fmt(r.capLength));cell('Armscye',fmt(r.armLength));cell('Ease',signed(r.ease));
    const pair=cell('Target','');
    r.range.forEach((v,j)=>{
      if(j)pair.append(' – ');
      const input=document.createElement('input');input.type='number';input.step='any';input.value=v;
      input.setAttribute('aria-label',r.from+' to '+r.to+(j?' maximum':' minimum'));
      input.onchange=()=>{
        const copy=structuredClone(pattern);copy.targets[i][j]=input.valueAsNumber;
        try{apply(copy,i);announce('Target range updated.');}catch(e){input.value=v;announce(e.message);}
      };
      pair.append(input);
    });
    const result=cell('',r.status==='within'?'Within range':signed(r.miss)+' mm '+r.status);
    result.classList.toggle('flag',r.status!=='within');body.append(tr);
  });
}
function layout(){
  const out={};
  const widths=['cap','arm'].map(k=>report[k].extent[2]-report[k].extent[0]);
  const heights=['cap','arm'].map(k=>report[k].extent[3]-report[k].extent[1]);
  const scale=Math.min(490/Math.max(...widths,0.01),95/Math.max(...heights,0.01),5);
  for(const [j,k] of ['cap','arm'].entries()){
    const [x,y]=report[k].extent,centerY=j?239:98;
    out[k]={scale,dx:337-(x+widths[j]/2)*scale,dy:centerY-(y+heights[j]/2)*scale};
  }
  return out;
}
function draw(){
  const svg=$('board');svg.replaceChildren();
  const defs=el('defs'), grid=el('pattern',{id:'grid',width:15,height:15,patternUnits:'userSpaceOnUse'});
  grid.append(el('path',{d:'M15 0H0V15',fill:'none',stroke:'#b7c4ad','stroke-width':'.5'}));defs.append(grid);
  svg.append(defs,el('rect',{width:660,height:330,fill:'url(#grid)'}));
  const add=(name,attrs,txt)=>svg.append(el(name,attrs,txt));
  add('path',{d:'M15 15h12m-6 -6v12M645 15h-12m6 -6v12M15 315h12m-6 -6v12M645 315h-12m6 -6v12M22 171H638',stroke:'#94a18c','stroke-width':1});
  transforms=drag?drag.transforms:layout();const walked=Seams.walk(report,idx,fraction);
  for(const [j,k] of ['cap','arm'].entries()){
    const s=report[k], raw=pattern[k], t=transforms[k], {scale,dx,dy}=t;
    const map=p=>[p[0]*scale+dx,p[1]*scale+dy];
    const color=j?'#9e4e30':'#245a4e',y=j?194:36;
    add('text',{x:31,y,fill:color,'font-family':'monospace','font-size':12,'font-weight':700,'letter-spacing':1},j?'B   ARMSCYE':'A   SLEEVE CAP');
    const trans='translate('+dx+' '+dy+') scale('+scale+')';
    const path=(d,stroke,w,dash)=>add('path',{d,transform:trans,fill:'none',stroke,'stroke-width':w,'stroke-dasharray':dash||'none','vector-effect':'non-scaling-stroke'});
    path(s.d,color,2,j?'6 3':null);
    const a=s.marks[idx],b=s.marks[idx+1],lo=Math.min(a,b),hi=Math.max(a,b);
    path('M '+s.vertices[lo]+' '+s.edges.slice(lo,hi).map(e=>e.cmd).join(' '),color,4);
    const handle=(p,type,i,label)=>{
      const [cx,cy]=map(p);
      const n=el(type==='anchor'?'circle':'rect',type==='anchor'?{cx,cy,r:5.8}:{x:cx-4,y:cy-4,width:8,height:8});
      Object.entries({fill:'#fcfbf6',stroke:color,'stroke-width':1.7,tabindex:0,role:'button','aria-label':label,'data-type':type,'data-index':i,class:'handle'}).forEach(([a,b])=>n.setAttribute(a,b));
      n.append(el('title',{},label+' · drag or use arrow keys'));svg.append(n);
    };
    if(!j && $('edit').checked){
      for(let i=lo;i<hi;i++){
        const e=raw.edges[i],first=s.vertices[i];if(!e.c)continue;
        const [c1,c2]=e.c;
        add('path',{d:'M'+map(first)+'L'+map(c1)+'M'+map(e.to)+'L'+map(c2),fill:'none',stroke:'#6f8a79','stroke-dasharray':'3 3'});
        handle(c1,'c0',i,'Cap control 1, edge '+(i+1));
        handle(c2,'c1',i,'Cap control 2, edge '+(i+1));
      }
    }
    s.marks.forEach((m,i)=>{
      const [x,y]=map(s.vertices[m]);
      add('text',{x,y:y+20,'text-anchor':'middle','font-family':'monospace','font-size':12,fill:color,'paint-order':'stroke',stroke:'#eff1e6','stroke-width':3},String(i+1).padStart(2,'0'));
      add('circle',{cx:x,cy:y,r:4.5,fill:'#fcfbf6',stroke:color,'stroke-width':1.5});
    });
    if(!j && $('edit').checked)s.vertices.forEach((p,i)=>handle(p,'anchor',i,'Cap vertex '+i));
    const [wx,wy]=map(walked[k]);
    add('path',{d:'M'+wx+' '+(wy-15)+'v10',stroke:color,'stroke-width':2,'pointer-events':'none'});
    add('circle',{cx:wx,cy:wy,r:3,fill:color,'pointer-events':'none'});
  }
}
function suggestNotch(){
  const row=report.rows[idx];
  $('notchOrigin').textContent=row.from;
  $('notchArm').value=fmt(row.armLength/2);
  $('notchEase').value=fmt(row.ease/2);
  let number=pattern.stations.length;
  while(pattern.stations.includes('Pitch '+number))number++;
  $('notchName').value='Pitch '+number;
  $('notchResult').textContent='';
}
function select(i){idx=i;draw();table();panel();suggestNotch();announce('');}
$('notchForm').onsubmit=event=>{
  event.preventDefault();
  try{
    const name=$('notchName').value.trim();
    const next=Seams.insertNotch(pattern,idx,name,$('notchArm').valueAsNumber,$('notchEase').valueAsNumber);
    apply(next,idx);
    const before=report.rows[idx],after=report.rows[idx+1];
    $('notchResult').textContent=name+' placed. Ease before '+signed(before.ease)+' mm, after '+signed(after.ease)+' mm.';
  }catch(error){$('notchResult').textContent=error.message;}
};
function changePoint(copy,type,index,p){
  const cap=copy.cap;
  if(type==='anchor'){
    const previous=index?cap.edges[index-1].to:cap.start;
    const off=[p[0]-previous[0],p[1]-previous[1]];
    const shift=pt=>pt.map((x,k)=>x+off[k]);
    if(index){const e=cap.edges[index-1];e.to=p;if(e.c)e.c[1]=shift(e.c[1]);}
    else cap.start=p;
    if(cap.edges[index]?.c)cap.edges[index].c[0]=shift(cap.edges[index].c[0]);
  }else cap.edges[index].c[type==='c0'?0:1]=p;
}
function move(type,i,p){
  const copy=structuredClone(pattern);
  changePoint(copy,type,i,p.map(x=>Math.round(x*100)/100));
  try{const next=Seams.analyze(copy);pattern=copy;report=next;draw();panel();table();$('source').value=JSON.stringify(copy,null,2);announce('');}
  catch(e){announce(e.message);}
}
$('board').onpointerdown=e=>{
  const n=e.target.closest('.handle');if(!n)return;
  e.preventDefault();
  drag={type:n.dataset.type,i:+n.dataset.index,transforms};
  $('board').setPointerCapture(e.pointerId);
};
$('board').onpointermove=e=>{
  if(!drag)return;
  const p=new DOMPoint(e.clientX,e.clientY).matrixTransform($('board').getScreenCTM().inverse());
  const {scale,dx,dy}=drag.transforms.cap;move(drag.type,drag.i,[(p.x-dx)/scale,(p.y-dy)/scale]);
};
$('board').onpointerup=$('board').onpointercancel=()=>{if(drag){drag=null;draw();}};
$('board').onkeydown=e=>{
  const n=e.target.closest('.handle'),delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(!n||!delta)return;e.preventDefault();
  const i=+n.dataset.index,type=n.dataset.type,raw=pattern.cap;
  const p=type==='anchor'?(i?raw.edges[i-1].to:raw.start):raw.edges[i].c[type==='c0'?0:1];
  move(type,i,p.map((x,k)=>x+delta[k]*(e.shiftKey?5:1)));
  $('board').querySelector('[data-type="'+type+'"][data-index="'+i+'"]')?.focus();
};
$('edit').onchange=draw;$('prev').onclick=()=>select(idx-1);$('next').onclick=()=>select(idx+1);
$('walk').oninput=e=>{fraction=Number(e.target.value)/100;draw();panel();};
$('preset').onchange=e=>{const i=e.target.selectedIndex;if(i<3){apply(structuredClone(Samples[i]),i===0?1:0);announce('');}};
function load(p){apply(p);const sel=$('preset');if(sel.options.length===3)sel.add(new Option());sel.options[3].text=p.name;sel.selectedIndex=3;}
$('apply').onclick=()=>{try{load(JSON.parse($('source').value));announce('Geometry applied.');}catch(e){announce(e.message);}};
$('importBtn').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  try{const input=e.target.files[0];if(!input)return;
    if(input.size>1024*1024)throw Error('Load a pattern smaller than 1 MB.');
    load(JSON.parse(await input.text()));announce('Opened '+pattern.name+'.');
  }catch(e){announce(e.message);}finally{$('file').value='';}
};
function download(name,body,type){const url=URL.createObjectURL(new Blob([body],{type}));const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
$('save').onclick=()=>download('sleeve-pattern.json',JSON.stringify(pattern,null,2),'application/json');
$('print').onclick=()=>download('stitching-lines.svg',Paper.sheet(pattern,report),'image/svg+xml');
apply(structuredClone(Samples[0]),1);
