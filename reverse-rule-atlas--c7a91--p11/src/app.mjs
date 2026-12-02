import {flip} from './engine.mjs';
import {palettes,studies,newAtlas,createPlate,createFork,portablePair,endpointSubject,readAtlas,LIMIT,MAX_PLATES} from './model.mjs';
import {makeWitness,readEndpoint} from './recovery.mjs';
import {proof,printSVG} from './proof.mjs';
const $=id=>document.getElementById(id);
let state=newAtlas(), page=0, timer=null, direction=0, toastTimer, mark=false, fileRequest=0;
const plate=()=>state.plates[state.active];
const fmt=n=>n>0?'+'+n:String(n);
const number=n=>String(n).padStart(2,'0');
const element=(tag,txt='',cls='')=>{const e=document.createElement(tag);e.textContent=txt;if(cls)e.className=cls;return e;};
const button=(txt,fn)=>{const b=element('button',txt);b.addEventListener('click',fn);return b;};
const setPressed=(el,value)=>el.setAttribute('aria-pressed',String(value));
function notify(text){clearTimeout(toastTimer);$('status').textContent=text;toastTimer=setTimeout(()=>$('status').textContent='',4000);}
function playbackLabel(el,kind,label){
  const ns='http://www.w3.org/2000/svg',icon=document.createElementNS(ns,'svg'),use=document.createElementNS(ns,'use');
  icon.setAttribute('class','ico');icon.setAttribute('aria-hidden','true');use.setAttribute('href','#icon-'+kind);icon.append(use);
  el.replaceChildren(icon,document.createTextNode(' '+label));
}
function stop(){clearInterval(timer);timer=null;direction=0;playbackLabel($('play'),'play','Play');$('play').setAttribute('aria-label','Play forward');playbackLabel($('reverse'),'reverse','Rewind');}
function setTime(n){
  if(Math.abs(n)>LIMIT){stop();notify('Generation limit reached. Save the current pair to archive this point.');return;}
  state.time=n;render();
}
function playback(d){
  if(direction===d){stop();return;}
  stop();direction=d;
  const b=d===1?$('play'):$('reverse');playbackLabel(b,'pause','Pause');if(d===1)b.setAttribute('aria-label','Pause forward');
  timer=setInterval(()=>setTime(state.time+d),matchMedia('(prefers-reduced-motion: reduce)').matches?600:185);
}
function choosePlate(i){
  stop();state.active=i;state.time=state.probe=plate().anchor;state.cell=Math.floor(plate().pair[0].length/2);state.view='plate';page=0;mark=false;
  render();
}
function draw(){
  const p=proof(state), cvs=$('canvas'), dpr=Math.min(window.devicePixelRatio||1,2);
  const w=Math.max(1,Math.round(cvs.clientWidth*dpr)), h=Math.max(1,Math.round(cvs.clientHeight*dpr));
  cvs.width=w;cvs.height=h;
  const c=cvs.getContext('2d'),[past,future,paper]=palettes[state.palette];
  c.fillStyle=paper;c.fillRect(0,0,w,h);
  for(let y=0;y<p.height;y++){
    let y0=Math.round(y*h/p.height),y1=Math.round((y+1)*h/p.height);
    for(let x=0;x<p.width;){
      const val=p.pixels[y][x],start=x;
      while(x<p.width&&p.pixels[y][x]===val)x++;
      if(!val)continue;
      c.fillStyle=state.view==='difference'?(val===1?past:future):(p.start+y<plate().anchor?past:future);
      const x0=Math.round(start*w/p.width);c.fillRect(x0,y0,Math.round(x*w/p.width)-x0,y1-y0);
    }
  }
  if(mark&&state.probe>=p.start&&state.probe<p.start+p.height){
    const x=Math.round(state.cell*w/p.width),y=Math.round((state.probe-p.start)*h/p.height);
    c.strokeStyle='#fff';c.lineWidth=3*dpr;c.strokeRect(x,y,w/p.width,h/p.height);
    c.strokeStyle='#221f28';c.lineWidth=dpr;c.strokeRect(x,y,w/p.width,h/p.height);
  }
  const axis=$('yaxis');axis.replaceChildren();
  const labels=[[p.start,fmt(p.start)],[p.start+p.height-1,fmt(p.start+p.height-1)]];
  if(plate().anchor>p.start+3&&plate().anchor<p.start+p.height-4) labels.push([plate().anchor,'▸'+fmt(plate().anchor)]);
  for(const [t,label] of labels){const e=element('span',label);e.style.top=((t-p.start+.5)/p.height*100)+'%';axis.append(e);}
  $('dimensions').textContent=p.width+' cells × '+p.height+' generations';
  $('differenceCount').textContent=state.view==='difference'?p.changed+' differing cells within this print.':'The source is frozen at the moment of forking.';
}
function render(){
  const p=plate(),subject=endpointSubject(state),frozen=state.view==='source',diff=state.view==='difference';
  const [past,future,paper]=palettes[state.palette],width=subject.pair[0].length;
  const sourceName=p.source?state.plates[p.source.plate].name:'';
  $('settingsTitle').textContent=frozen?'Frozen source':p.reference?'Fork settings':'Plate settings';
  $('sourceInfo').textContent=p.source?'Source · '+sourceName+' · R. '+p.reference.rule+' · t '+fmt(p.source.time):'';
  $('editLabel').textContent=frozen?'Inspect cells':'Edit cells';
  $('pairLabel').textContent=frozen?'Save source pair':p.reference?'Save fork pair':'Save current pair';
  $('forkLabel').textContent=frozen?'Fork source':diff?'Fork active plate':'Fork at probe';
  $('ruleHint').textContent=frozen?'Rule and seeds are frozen. Select Fork plate to edit the branch.':'Tap a triplet to change its output bit.';
  $('rule').disabled=frozen;
  for(const [k,v] of Object.entries({past,future,paper}))document.documentElement.style.setProperty('--'+k,v);
  $('title').textContent=frozen?sourceName:p.name;
  $('folio').textContent='CELLULAR STUDIES   /   PLATE '+number(state.active+1)+(frozen?'   /   SOURCE':diff?'   /   DIFFERENCE':'');
  $('ruleStamp').textContent='R. '+String(subject.rule).padStart(3,'0');
  $('plateCount').textContent=state.plates.length+' '+(state.plates.length===1?'PLATE':'PLATES');
  $('rule').value=subject.rule;$('radius').value=state.radius;$('time').textContent=fmt(state.time);
  $('cell').max=width-1;$('cell').value=state.cell;$('probeTime').value=state.probe;
  $('compareSection').hidden=!p.reference;$('compare').value=state.view;
  const legend=$('legend');legend.replaceChildren(element('i','','ink past'),document.createTextNode(state.view==='difference'?'Removed':'Past'),element('i','','ink future'),document.createTextNode(state.view==='difference'?'Added':'Future'));
  $('paletteName').textContent=state.palette;
  [...$('inks').children].forEach(b=>setPressed(b,b.title===state.palette));
  [...$('truth').children].forEach((b,i)=>{b.disabled=frozen;const bit=(subject.rule>>(7-i))&1;b.lastChild.textContent=bit;setPressed(b,Boolean(bit));});
  const strips=$('strips');strips.replaceChildren();
  subject.pair.forEach((row,i)=>{
    const s=element('div','','strip'),r=element('div');s.append(element('label',fmt(p.anchor-1+i)),r);strips.append(s);
    for(const bit of row)r.append(element('i','',bit==='1'?'on':''));
  });
  $('seedCaption').textContent=width+' cells · periodic ring boundary';
  $('fork').disabled=state.plates.length>=MAX_PLATES;
  draw();
}
for(let key=7;key>=0;key--){
  const bits=key.toString(2).padStart(3,'0'),b=button('',()=>{stop();plate().rule^=1<<key;render();});
  b.title='Neighbourhood '+bits;b.setAttribute('aria-label','Output for '+bits);
  const trip=element('span','','triplet');for(const bit of bits)trip.append(element('i','',bit==='1'?'on':''));
  b.append(trip,element('span'));$('truth').append(b);
}
for(const [name,colors] of Object.entries(palettes)){
  const b=button('',()=>{state.palette=name;render();});b.title=name;b.setAttribute('aria-label',name);
  for(const col of colors){const i=element('i');i.style.background=col;b.append(i);} $('inks').append(b);
}
function numeric(id,low,high,apply){
  const e=$(id);e.addEventListener('change',()=>{
    const v=e.valueAsNumber;if(!Number.isInteger(v)||v<low||v>high()){notify('Enter a whole number from '+low+' to '+high()+'.');render();return;}
    stop();apply(v);render();
  });
}
numeric('rule',0,()=>255,v=>plate().rule=v);
numeric('cell',0,()=>plate().pair[0].length-1,v=>{state.cell=v;mark=true;});
numeric('probeTime',-LIMIT,()=>LIMIT,v=>{state.probe=v;state.time=v;mark=true;});
$('radius').onchange=e=>{state.radius=Number(e.target.value);render();};
$('compare').onchange=e=>{state.view=e.target.value;render();};
$('back').onclick=()=>{stop();setTime(state.time-1);};
$('forward').onclick=()=>{stop();setTime(state.time+1);};
$('play').onclick=()=>playback(1);$('reverse').onclick=()=>playback(-1);
$('origin').onclick=()=>{stop();setTime(plate().anchor);};
function probeAt(t,x){
  if(t < -LIMIT || t > LIMIT){notify('The editable generation range is −1024 to +1024.');return;}
  stop();state.probe=t;state.cell=x;mark=true;render();
}
$('canvas').onclick=e=>{
  const r=e.target.getBoundingClientRect(),width=plate().pair[0].length,height=2*state.radius+1;
  probeAt(state.time-state.radius+Math.min(height-1,Math.floor((e.clientY-r.top)/r.height*height)),Math.min(width-1,Math.floor((e.clientX-r.left)/r.width*width)));
};
$('canvas').onkeydown=e=>{
  const delta={ArrowDown:[1,0],ArrowUp:[-1,0],ArrowRight:[0,1],ArrowLeft:[0,-1]}[e.key];if(!delta)return;
  e.preventDefault();const t=Math.max(-LIMIT,Math.min(LIMIT,state.probe+delta[0]));
  if(Math.abs(t-state.time)>state.radius)state.time=t;
  probeAt(t,Math.max(0,Math.min(plate().pair[0].length-1,state.cell+delta[1])));
};
$('fork').onclick=()=>{try{stop();createFork(state);page=Math.floor(state.cell/8);mark=true;render();notify('Fork created. Showing changes against its source.');}catch(e){notify(e.message);}};
function dialog(title){
  stop();$('dlgTitle').textContent=title;$('dlgContent').replaceChildren();if(!$('dialog').open)$('dialog').showModal();return $('dlgContent');
}
$('close').onclick=()=>$('dialog').close();
$('dialog').addEventListener('click',e=>{if(e.target===$('dialog')){const r=$('dialog').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('dialog').close();}});
function seeds(){
  const frozen=state.view==='source',body=dialog(frozen?'Frozen seed cells':'Edit seed cells'),p=endpointSubject(state),w=p.pair[0].length,max=Math.ceil(w/8)-1;
  page=Math.max(0,Math.min(page,max));
  body.append(element('p',frozen?'These are the two frozen source rows. Highlighted cells are 1.':'Toggle either seed row. Evolution is recalculated in both time directions.'));
  const pager=element('div','','pager'),prev=button('←',()=>{page--;seeds();}),next=button('→',()=>{page++;seeds();});
  prev.setAttribute('aria-label','Previous seed cells');next.setAttribute('aria-label','Next seed cells');prev.disabled=page===0;next.disabled=page===max;
  pager.append(prev,element('output','Cells '+(page*8)+'–'+Math.min(w-1,page*8+7)+' of '+w),next);body.append(pager);
  p.pair.forEach((row,i)=>{
    body.append(element('div','GENERATION '+fmt(p.anchor-1+i),'seedlabel'));
    const group=element('div','','seedrow');body.append(group);
    for(let x=page*8;x<Math.min(w,page*8+8);x++){
      const b=button(x,()=>{p.pair[i]=flip(p.pair[i],x);setPressed(b,p.pair[i][x]==='1');render();});
      b.disabled=frozen;b.setAttribute('aria-label','Generation '+(p.anchor-1+i)+' cell '+x);setPressed(b,row[x]==='1');group.append(b);
    }
  });
}
$('edit').onclick=seeds;
function collection(){
  const body=dialog('Plate collection'),list=element('div','','collectionplates');body.append(list);
  state.plates.forEach((p,i)=>{
    const line=p.source?' · from '+number(p.source.plate+1)+' at t '+fmt(p.source.time)+', x '+p.source.cell:' · original';
    const b=button(number(i+1)+'   '+p.name+line,()=>{choosePlate(i);$('dialog').close();});
    b.setAttribute('aria-current',String(i===state.active));list.append(b);
  });
  body.append(element('h3','Pull a new study'));
  const fields=element('div','','studypicker'),s=element('select'),w=element('select');
  const field=(name,select)=>{const label=element('label',name);select.setAttribute('aria-label',name);label.append(select);return label;};
  for(const [i,v] of studies.entries())s.add(new Option(v.name,i));
  for(const n of [31,51,79,95,127])w.add(new Option(n+' cells',n));w.value='79';
  const add=button('Add plate',()=>{state.plates.push(createPlate(Number(s.value),Number(w.value)));choosePlate(state.plates.length-1);$('dialog').close();});
  add.disabled=state.plates.length>=MAX_PLATES;fields.append(field('Study',s),field('Width',w),add);body.append(fields);
}
$('collection').onclick=collection;
function notes(){
  const body=dialog('Field notes');
  for(const [head,txt] of [
    ['Read the print','Each column is a cell on a ring. Time runs downward. The two inks separate generations before and after the seed anchor. Numbers on the left mark the print’s range.'],
    ['Write a rule','The eight triplets run from 111 to 000. A pale square is 1. The number below each triplet is the output of that neighbourhood. Tap to invert it or enter a rule from 0 to 255.'],
    ['Reverse a run','At each cell, the next bit equals the previous-generation bit XOR the rule output for the current neighbourhood. The same operation reconstructs the earlier bit from the next one. Rewind runs this inverse.'],
    ['Branch a proof','Click the print, use its arrow keys, or enter a probe generation and cell. Fork at probe flips that single cell. Use Compare with source to inspect the preserved source, fork, or changed cells.'],
    ['Recover an earlier pair','Open a standalone endpoint, choose Recover earlier pair and enter a target generation. Load a separately saved checkpoint to compare both rows bit by bit. Save witness keeps inputs and the computed result for command-line replay.'],
    ['Keep your work','Save atlas stores every plate, fork and its source. Save current pair stores only two rows and the rule at the displayed generation. Open accepts either JSON file. Export print produces a vector SVG of the current view.']
  ])body.append(element('h3',head),element('p',txt));
}
$('notes').onclick=notes;$('footNotes').onclick=notes;
function download(name,content,type){
  const url=URL.createObjectURL(new Blob([content],{type}));const a=element('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function recovery(){
  const endpoint=portablePair(endpointSubject(state),state.time);
  const body=dialog('Recover a state pair');
  const info=element('p','Start from the two rows at t '+fmt(endpoint.anchor)+' · rule '+endpoint.rule+' · '+endpoint.pair[0].length+' cells.');
  const target=element('input');target.type='number';target.min=-LIMIT;target.max=LIMIT;
  target.value=Math.max(-LIMIT,endpoint.anchor-24);target.id='recoveryTime';
  const label=element('label','Target generation');label.htmlFor=target.id;
  const controls=element('div','','recoverycontrols');controls.append(label,target);
  const upload=element('input');upload.type='file';upload.accept='.json,application/json';upload.id='compareFile';upload.hidden=true;
  const compare=button('Compare saved pair…',()=>upload.click());
  controls.append(compare,upload);
  const output=element('section','','recoveryoutput'), actions=element('div','','dialogactions');
  const use=button('Use recovered plate',()=>{
    if(!reconstructed||state.plates.length>=MAX_PLATES)return;
    state.plates.push({name:'Recovery '+fmt(reconstructed.anchor),anchor:reconstructed.anchor,rule:reconstructed.rule,pair:[...reconstructed.pair],source:null,reference:null});
    choosePlate(state.plates.length-1);$('dialog').close();
  });
  use.id='useRecovered';
  const save=button('Save witness',()=>{if(witness)download('recovery-witness.json',JSON.stringify(witness,null,2),'application/json');});
  save.id='saveWitness';actions.append(use,save);
  body.append(info,controls,output,actions);
  let observed=null,reconstructed=null,witness=null,attempt=0;
  const fail=message=>{
    output.replaceChildren(element('p',message));output.setAttribute('role','alert');use.disabled=save.disabled=true;
    reconstructed=witness=null;
  };
  function show(){
    const t=target.valueAsNumber;
    if(!Number.isInteger(t)||Math.abs(t)>LIMIT){fail('Enter a whole target generation from −1024 to +1024.');return;}
    witness=observed?makeWitness(endpoint,observed):null;
    reconstructed=portablePair(endpoint,t);
    const steps=t-endpoint.anchor;
    output.removeAttribute('role');
    output.replaceChildren(element('h3',steps===0?'At the endpoint':Math.abs(steps)+' steps '+(steps<0?'backward':'forward')));
    const detail=witness?(witness.result.matched?'Every bit matches the saved pair.':witness.result.mismatches.flat().length+' mismatched bits in the saved pair.'):'Load a checkpoint from this generation to compare both rows.';
    const result=element('p',detail);result.id='recoveryVerdict';output.append(result);
    reconstructed.pair.forEach((row,i)=>{
      const line=element('div','','recoveryrow');
      line.append(element('div','RECONSTRUCTED · T '+fmt(t-1+i),'seedlabel'));
      const bits=element('code'),miss=new Set(witness?.result.mismatches[i]||[]);
      for(let x=0;x<row.length;x++){
        const bit=miss.has(x)?element('mark',row[x]):document.createTextNode(row[x]);bits.append(bit);
        if((x+1)%8===0)bits.append(document.createTextNode(' '));
      }
      line.append(bits);
      if(miss.size)line.append(element('p','Different at cells '+[...miss].join(', ')+'.'));
      output.append(line);
    });
    use.disabled=state.plates.length>=MAX_PLATES;save.disabled=!witness;
  }
  target.oninput=()=>{attempt++;observed=null;show();};
  upload.onchange=async()=>{
    const file=upload.files[0];upload.value='';if(!file)return;
    const id=++attempt;
    try{
      if(file.size>256000)throw Error('File exceeds the 256 KB limit.');
      const fileData=readEndpoint(JSON.parse(await file.text()));
      if(id!==attempt)return;
      observed=fileData;target.value=observed.anchor;show();
    }catch(err){if(id===attempt){observed=null;fail('Cannot compare. '+err.message);}}
  };
  show();
}
$('recover').onclick=recovery;
$('save').onclick=()=>download('reverse-rule-atlas.json',JSON.stringify(state,null,2),'application/json');
$('pair').onclick=()=>download((state.view==='source'?'source':plate().reference?'fork':'state')+'-pair-'+state.time+'.json',JSON.stringify(portablePair(endpointSubject(state),state.time),null,2),'application/json');
$('export').onclick=()=>download('plate-'+number(state.active+1)+'-'+state.view+'-t'+state.time+'.svg',printSVG(state),'image/svg+xml');
$('open').onclick=()=>{stop();$('file').click();};
$('file').onchange=async e=>{
  const file=e.target.files[0],request=++fileRequest;e.target.value='';if(!file)return;
  try{
    if(file.size>256000)throw Error('File exceeds the 256 KB limit.');
    const next=readAtlas(JSON.parse(await file.text()));
    if(request!==fileRequest)return;
    stop();state=next;mark=false;page=0;render();notify('Opened '+file.name+'.');
  }catch(err){if(request===fileRequest)notify('Could not open file. '+err.message);}
};
window.addEventListener('resize',draw);document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
render();
