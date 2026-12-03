'use strict';
const $=id=>document.getElementById(id);
const defaults={order:18,seed:'POLAR-071',phase:'fill',palette:'fjord',color:'dir',layer:'all',trace:'off'};
const state={...defaults};
function restore(){
  const p=new URLSearchParams(location.hash.slice(1));
  for(const [k,options] of Object.entries({phase:Object.keys(Press.stages),palette:Object.keys(Press.palettes),color:['dir','age'],trace:['off','on'],layer:['all','0','1','2','3']})){
    state[k]=options.includes(p.get(k))?p.get(k):defaults[k];
  }
  const order=Number(p.get('order'));
  state.order=Number.isInteger(order)&&order>=1&&order<=32?order:defaults.order;
  state.seed=p.get('seed')?.trim().slice(0,64)||defaults.seed;
}
let deck=[], sheet='', deckSeed;
function replay(){
  restore();
  if(deckSeed!==state.seed){deck=Weave.history(state.seed,32); deckSeed=state.seed;}
  $('seed').value=state.seed;
  $('error').textContent='';
  render();
}
window.addEventListener('hashchange', replay);
function drawTrace(frame){
  const active=state.trace==='on';
  $('trace').textContent=active?'收起滑移观察':'观察第 4 阶的一次滑移';
  $('trace').setAttribute('aria-pressed',String(active));
  const overlay=$('motion'), note=$('witness');
  overlay.replaceChildren();note.textContent='';
  if(!active)return;
  const moved=frame.moved.find(d=>state.layer==='all' ||
    Number(state.layer)===Press.inkIndex(d,state.color,frame.order));
  if(!moved){
    note.textContent='此阶与色层没有存活骨牌。切换合版或前进一阶。';
    return;
  }
  const prior=frame.kept.find(d=>d.id===moved.id);
  const h=Weave.horizontal(moved), w=h?2:1, height=h?1:2;
  const unit=216/frame.order;
  const start=[prior.x+w/2,prior.y+height/2], end=[moved.x+w/2,moved.y+height/2];
  const dx=end[0]-start[0],dy=end[1]-start[1];
  // The preview registration is in diamond coordinates. The exported SVG stays ink-only.
  const geometry='<rect x="'+prior.x+'" y="'+prior.y+'" width="'+w+'" height="'+height+'" stroke-dasharray=".16 .10"/>'+
    '<rect x="'+moved.x+'" y="'+moved.y+'" width="'+w+'" height="'+height+'"/>'+
    '<path d="M'+start.join(' ')+'L'+end.join(' ')+'m'+(-.22*dx+.13*dy)+' '+(-.22*dy-.13*dx)+'L'+end.join(' ')+'l'+(-.22*dx-.13*dy)+' '+(-.22*dy+.13*dx)+'"/>';
  overlay.innerHTML='<g transform="translate(240 240) scale('+unit+')" fill="none" stroke-linejoin="round">'+
    '<g stroke="white" stroke-width=".12">'+geometry+'</g><g stroke="#21251f" stroke-width=".06">'+geometry+'</g></g>';
  const name={N:'北',E:'东',S:'南',W:'西'}[moved.dir];
  note.textContent='牌 '+moved.id+'（生于第 '+moved.born+' 阶）向'+name+'移一格。虚线是原位，实线是新位。观察线仅在屏幕上显示。';
}
function render(){
  const s=deck[state.order-1], p=Press.palettes[state.palette];
  sheet=Press.plate(s,state);$('art').innerHTML=sheet;
  drawTrace(s);
  $('counter').value=String(state.order).padStart(2,'0');
  $('order').value=state.order;
  $('back').disabled=state.order===1;$('forward').disabled=state.order===32;
  $('palette').value=state.palette;$('color').value=state.color;
  for(const b of $('phases').children)b.setAttribute('aria-pressed',String(b.value===state.phase));
  const ageLabels=Array.from({length:4},(_,i)=>{
    const first=Math.ceil(i*s.order/4)+1,last=Math.ceil((i+1)*s.order/4);
    return first>last?'空':first===last?first+'阶':first+'–'+last;
  });
  const labels=['合版',...(state.color==='dir'?['北','东','南','西']:ageLabels)];
  $('swatches').innerHTML='';
  labels.forEach((label,i)=>{
    const b=document.createElement('button');b.type='button';
    b.value=i===0?'all':String(i-1);b.setAttribute('aria-pressed',String(b.value===state.layer));
    if(i){const dot=document.createElement('i');dot.style.background=p.ink[i-1];b.append(dot);}
    b.append(label);b.title='显示'+label+'色版';$('swatches').append(b);
  });
  const brief={cut:'消去 '+s.removed.length+' 块 · 留存 '+s.kept.length+' 块',move:'滑移 '+s.moved.length+' 块 · 腾出 '+s.holes+' 个方孔',fill:'填入 '+s.created.length+' 块 · 全图 '+s.full.length+' 块'};
  $('ledger').textContent=brief[state.phase];
  $('proofNum').textContent='Nº '+String(state.order).padStart(2,'0');
  $('imprint').textContent=state.seed+'  /  '+p.name+'  /  '+Press.stages[state.phase];
  const hash=new URLSearchParams(state).toString();
  try{history.replaceState(null,'','#'+hash);}catch(e){/* File URLs can restrict writes. */}
}
$('trace').onclick=()=>{
  if(state.trace==='on')state.trace='off';
  else Object.assign(state,{trace:'on',order:4,phase:'move',layer:'all'});
  render();
};
$('toControls').onclick=()=>{ $('order').focus();$('settings').scrollIntoView({block:'start'}); };
$('toProof').onclick=()=>{ const proof=document.querySelector('.proof');proof.focus();proof.scrollIntoView({block:'start'}); };
$('settings').addEventListener('submit',e=>{e.preventDefault();
  const seed=$('seed').value.trim();
  if(!seed){$('error').textContent='请输入至少一个可见字符。';$('seed').focus();return;}
  $('error').textContent='';state.seed=seed;deck=Weave.history(seed,32);deckSeed=seed;$('seed').value=seed;render();
});
$('order').oninput=e=>{state.order=Number(e.target.value);render();};
$('back').onclick=()=>{state.order--;render();};$('forward').onclick=()=>{state.order++;render();};
for(const id of ['palette','color'])$(id).onchange=e=>{state[id]=e.target.value;render();};
for(const [id,prop] of [['phases','phase'],['swatches','layer']]){
  $(id).onclick=e=>{const b=e.target.closest('button');if(!b)return;state[prop]=b.value;render();
    if(id==='swatches')$(id).querySelector('[aria-pressed="true"]').focus();};
}
$('export').onclick=()=>{
  const url=URL.createObjectURL(new Blob([sheet],{type:'image/svg+xml'})),a=document.createElement('a');
  a.href=url;a.download='arctic-weave-'+state.seed.replace(/[^\p{L}\p{N}_.-]/gu,'_')+'-n'+state.order+'-'+state.phase+'-'+state.palette+'-'+state.color+'-'+state.layer+'.svg';
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
replay();
