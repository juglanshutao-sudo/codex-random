'use strict';
const $=id=>document.getElementById(id);
const defaults={order:18,seed:'POLAR-071',phase:'fill',palette:'fjord',color:'dir',layer:'all'};
const state={...defaults};
function restore(){
  const p=new URLSearchParams(location.hash.slice(1));
  for(const [k,options] of Object.entries({phase:Object.keys(Press.stages),palette:Object.keys(Press.palettes),color:['dir','age'],layer:['all','0','1','2','3']})){
    state[k]=options.includes(p.get(k))?p.get(k):defaults[k];
  }
  const order=Number(p.get('order'));
  state.order=Number.isInteger(order)&&order>=1&&order<=32?order:defaults.order;
  state.seed=p.get('seed')?.trim().slice(0,64)||defaults.seed;
}
restore();
let deck=Weave.history(state.seed,32), sheet='';
function render(){
  const s=deck[state.order-1], p=Press.palettes[state.palette];
  sheet=Press.plate(s,state);$('art').innerHTML=sheet;
  $('counter').value=String(state.order).padStart(2,'0');
  $('order').value=state.order;$('seed').value=state.seed;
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
$('settings').addEventListener('submit',e=>{e.preventDefault();
  const seed=$('seed').value.trim();
  if(!seed){$('error').textContent='请输入至少一个可见字符。';$('seed').focus();return;}
  $('error').textContent='';state.seed=seed;deck=Weave.history(seed,32);render();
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
  a.href=url;a.download='arctic-weave-'+state.seed.replace(/[^\p{L}\p{N}_.-]/gu,'_')+'-n'+state.order+'-'+state.phase+'-'+state.palette+'-'+state.layer+'.svg';
  a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
render();
