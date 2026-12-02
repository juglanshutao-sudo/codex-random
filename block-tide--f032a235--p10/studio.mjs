import {MOTIFS,PALETTES,RULES,LIMIT,newPlate,record,readPlate,step,strike,inspect} from './core.mjs';
import {FRAME,artwork,number,plateID} from './print.mjs';
import {reference,compare,drawComparison} from './compare.mjs';
const $=id=>document.getElementById(id);
const say=text=>{$('status').textContent=text;};
const glyph=b=>'<span class="glyph" aria-hidden="true">'+[0,1,2,3].map(k=>'<i class="'+((b>>k)&1?'on':'')+'"></i>').join('')+'</span>';
let p=newPlate(), timer=0, tool='inspect', cursor=null, draft=[], first=null, previous=null;
const names=Object.keys(RULES);
function makeButton(parent,label,action){
  const el=document.createElement('button');
  el.type='button';el.title=label;el.setAttribute('aria-label',label);el.onclick=action;
  parent.append(el);return el;
}
const motifs=MOTIFS.map(name=>{
  const el=makeButton($('motifs'),name,()=>replaceSeed(name,p.seed));
  el.innerHTML=artwork(newPlate(name,42),true)+'<span>'+name+'</span>';return el;
});
for(const key of names) $('rule').add(new Option(key,key));
const inks=Object.entries(PALETTES).map(([name,colors])=>{
  const el=makeButton($('inks'),name,()=>{p.ink=name;render();say('Ink set to '+name+'.');});
  el.className='ink';el.innerHTML=colors.map(c=>'<i style="background:'+c+'"></i>').join('');return el;
});
const inkName=document.createElement('span');inkName.className='ink-name';$('inks').append(inkName);
function ruleName(){
  return names.find(name=>RULES[name].every((value,i)=>value===p.rule[i])) || 'Custom';
}
function settings(){
  $('seed').value=p.seed;
  motifs.forEach((b,i)=>b.setAttribute('aria-pressed',MOTIFS[i]===p.motif));
  const current=ruleName(),custom=$('rule').querySelector('option[value="Custom"]');
  if(current==='Custom' && !custom) $('rule').add(new Option('Custom','Custom'));
  if(current!=='Custom' && custom) custom.remove();
  $('rule').value=current;
}
function note(){
  $('canvas-help').textContent=tool==='inspect'?'Click the impression to inspect a 2 × 2 block.':'Click a cell to strike it at generation '+number(p.t)+'.';
}
function renderComparison(){
  if(!$('comparison').open)return;
  const base=reference(p),delta=compare(p,base);
  let area;
  for(const [canvas,mode] of [['base-proof','base'],['edited-proof','edited'],['delta-proof','delta']]){
    area=drawComparison($(canvas),p,base,delta,mode);
  }
  $('diff-count').textContent='Gen '+number(p.t)+' · '+(delta.added+delta.removed)+' different · +'+delta.added+' / −'+delta.removed;
  $('diff-area').textContent='X '+area[0]+'–'+area[2]+' · Y '+area[1]+'–'+area[3];
  $('compare-back').disabled=p.t===0;$('compare-next').disabled=p.t===LIMIT;
  const first=Math.min(...p.ledger.keys());
  $('before-strike').disabled=!Number.isFinite(first)||first===0||p.t<first;
}
$('comparison').ontoggle=renderComparison;
$('compare-back').onclick=()=>move(-1);
$('compare-next').onclick=()=>move(1);
$('before-strike').onclick=()=>{
  stop();const first=Math.min(...p.ledger.keys());
  while(p.t>=first&&p.t>0)step(p,-1);
  render();say('Returned to the frame before the first recorded strike.');
};
function render(){
  $('proof').innerHTML=artwork(p);
  $('generation').textContent=number(p.t);
  $('export').textContent='↓ SVG · '+number(p.t);
  $('export').setAttribute('aria-label','Export SVG at generation '+number(p.t));
  $('target-action').textContent=tool==='inspect'?'Inspect here':'Strike here';
  $('cell-x').max=p.w-1;$('cell-y').max=p.h-1;
  if(cursor){$('cell-x').value=cursor[0];$('cell-y').value=cursor[1];}
  const indices=[...(p.ledger.get(p.t)||[])];
  const positions=indices.slice(0,4).map(i=>'('+i%p.w+', '+Math.floor(i/p.w)+')');
  $('ledger').textContent='Gen '+number(p.t)+' · '+indices.length+' recorded strike'+(indices.length===1?'':'s')+
    (positions.length?' · '+positions.join(' ')+(indices.length>4?' …':''):'');
  const field=$('proof').querySelector('[data-field]');
  if(indices.length){
    const mark=document.createElementNS('http://www.w3.org/2000/svg','path');
    mark.setAttribute('d',indices.map(i=>'M'+(i%p.w-1)+' '+(Math.floor(i/p.w)-1)+'h3v3h-3z').join(''));
    mark.setAttribute('fill','none');mark.setAttribute('stroke','#a02552');mark.setAttribute('stroke-width','.48');field.append(mark);
  }
  $('plate-code').textContent='BT / '+plateID(p);
  $('back').disabled=$('rewind').disabled=p.t===0;
  $('next').disabled=p.t===LIMIT;
  $('play').disabled=!timer && (+$('direction').value===1 ? p.t===LIMIT : p.t===0);
  $('play').classList.toggle('playing',!!timer);
  $('play-label').textContent=timer?'Pause':'Play';
  $('play').setAttribute('aria-label',timer?'Pause playback':(+$('direction').value===1?'Play forward':'Play backward'));
  $('play-status').textContent=timer?(+$('direction').value===1?'Rolling forward':'Rolling back'):'Press idle';
  document.querySelector('.live i').classList.toggle('running',!!timer);
  inks.forEach((b,i)=>b.setAttribute('aria-pressed',Object.keys(PALETTES)[i]===p.ink));
  inkName.textContent=p.ink;note();probe();renderComparison();
}
function stop(){clearInterval(timer);timer=0;}
function replaceSeed(motif,seed){
  stop();previous=record(p);$('undo-new').hidden=false;const fresh=newPlate(motif,seed);fresh.ink=p.ink;fresh.rule=[...p.rule];
  p=readPlate(record(fresh));cursor=null;settings();render();say('New mother plate started at generation 0000.');
}
$('undo-new').onclick=()=>{
  if(!previous)return;
  stop();p=readPlate(previous);previous=null;cursor=null;$('undo-new').hidden=true;
  settings();render();say('Previous plate restored.');
};
function setRule(rule){
  stop();p=readPlate({...record(p),rule});settings();render();say('Rule applied. Recalculated through generation '+number(p.t)+'.');
}
function move(dir){stop();step(p,dir);render();}
$('back').onclick=()=>move(-1);$('next').onclick=()=>move(1);
$('rewind').onclick=()=>{stop();while(p.t) step(p,-1);render();say('Returned to the mother plate, including any generation-zero strikes.');};
$('direction').onchange=()=>{stop();render();};
$('play').onclick=()=>{
  if(timer)stop();else{
    const dir=+$('direction').value;
    timer=setInterval(()=>{step(p,dir);if(p.t===0||p.t===LIMIT)stop();render();},180);
  }
  render();
};
$('rule').onchange=()=>{if(RULES[$('rule').value])setRule([...RULES[$('rule').value]]);};
$('set-seed').onclick=()=>{
  const n=$('seed').valueAsNumber;
  if(!Number.isInteger(n)||n<0||n>9999){say('Seed must be a whole number from 0 to 9999.');$('seed').focus();return;}
  replaceSeed(p.motif,n);
};
$('seed').onkeydown=e=>{if(e.key==='Enter')$('set-seed').click();};
function chooseTool(value){
  stop();tool=value;
  $('inspect').setAttribute('aria-pressed',tool==='inspect');
  $('strike').setAttribute('aria-pressed',tool==='strike');
  render();say(tool==='inspect'?'Inspect tool selected.':'Strike tool selected.');
}
$('inspect').onclick=()=>chooseTool('inspect');$('strike').onclick=()=>chooseTool('strike');
function probe(){
  $('probe').hidden=!cursor;
  if(!cursor)return;
  const [x,y]=cursor, block=inspect(p,x,y);
  const field=$('proof').querySelector('[data-field]');
  for(const pos of (tool==='strike'?[y*p.w+x]:block.pos)){
    const rect=document.createElementNS('http://www.w3.org/2000/svg','rect');
    for(const [key,value] of Object.entries({x:pos%p.w+.10,y:Math.floor(pos/p.w)+.10,width:.8,height:.8,fill:'#fce64e','fill-opacity':'.55',stroke:'#483811','stroke-width':'.15'}))rect.setAttribute(key,value);
    field.append(rect);
  }
  // The lookup is the local rule result, before any next-generation strikes.
  $('probe').innerHTML='Cell ('+x+', '+y+') · offset '+(block.phase?'B':'A')+' · rule '+glyph(block.input)+block.input+' → '+glyph(block.output)+block.output;
}
function act(){
  stop();
  if(tool==='strike'){try{strike(p,cursor[1]*p.w+cursor[0]);say('Toggled cell ('+cursor.join(', ')+') at generation '+number(p.t)+'.');}catch(err){say(err.message);}}
  else say('Inspected cell ('+cursor.join(', ')+') at generation '+number(p.t)+'.');
  render();
}
$('target').onsubmit=e=>{
  e.preventDefault();
  cursor=[$('cell-x').valueAsNumber,$('cell-y').valueAsNumber];act();
};
$('proof').onclick=e=>{
  const field=$('proof').querySelector('[data-field]').getBoundingClientRect();
  const x=Math.floor((e.clientX-field.left)*p.w/field.width),y=Math.floor((e.clientY-field.top)*p.h/field.height);
  if(x>=0&&x<p.w&&y>=0&&y<p.h){cursor=[x,y];act();}
};
$('proof').onkeydown=e=>{
  const shifts={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(e.key==='Enter'||Object.hasOwn(shifts,e.key)){
    e.preventDefault();stop();cursor??=[Math.floor(p.w/2),Math.floor(p.h/2)];
    if(e.key==='Enter')act();
    else{const [dx,dy]=shifts[e.key];cursor=[(cursor[0]+dx+p.w)%p.w,(cursor[1]+dy+p.h)%p.h];render();}
  }
};
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||document.querySelector('dialog[open]')||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
  if(e.key==='['||e.key===']'){e.preventDefault();move(e.key==='['?-1:1);}
});
function modal(id){stop();render();$(id).showModal();}
$('guide').onclick=()=>modal('guide-box');
function drawTable(){
  $('rule-grid').replaceChildren();
  draft.forEach((out,i)=>{
    const el=makeButton($('rule-grid'),'Input '+i+' maps to '+out,()=>{
      if(first===null){first=i;$('rule-msg').textContent='Selected '+i+'. Choose the second entry.';}
      else{
        [draft[first],draft[i]]=[draft[i],draft[first]];first=null;
        $('rule-msg').textContent='Choose another pair, or apply this rule.';
      }
      drawTable();$('rule-grid').children[i].focus();
    });
    el.setAttribute('aria-pressed',first===i);
    el.innerHTML='<span>'+i.toString(16).toUpperCase()+'</span>'+glyph(i)+'→'+glyph(out);
  });
}
$('edit-rule').onclick=()=>{draft=[...p.rule];first=null;$('rule-msg').textContent='Choose the first entry.';drawTable();modal('rules-box');};
$('cancel-rule').onclick=()=>$('rules-box').close();
$('apply-rule').onclick=()=>{setRule(draft);$('rules-box').close();};
function download(text,type,extension){
  const link=document.createElement('a');
  const url=URL.createObjectURL(new Blob([text],{type}));
  link.href=url;link.download='block-tide-'+plateID(p)+'-s'+number(p.seed)+'-g'+number(p.t)+'.'+extension;
  link.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
}
$('save').onclick=()=>{stop();render();download(JSON.stringify(record(p),null,2),'application/json','json');say('Session saved at generation '+number(p.t)+'.');};
$('export').onclick=()=>{stop();render();download(artwork(p,false,true),'image/svg+xml','svg');say('SVG impression exported at generation '+number(p.t)+'.');};
$('open').onclick=()=>{stop();render();$('file').click();};
$('file').onchange=async()=>{
  const file=$('file').files[0];if(!file)return;
  try{
    if(file.size>1024*1024)throw Error('Session is over the 1 MiB file limit.');
    const candidate=readPlate(JSON.parse(await file.text()));
    stop();p=candidate;cursor=null;previous=null;$('undo-new').hidden=true;settings();render();say('Opened session at generation '+number(p.t)+'.');
  } catch(err){say('Could not open session. '+err.message);}
  finally{$('file').value='';}
};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&timer){stop();render();}});
settings();render();
