import {start,step,encode,replay,clock,riders,paces,rivals,laps} from './engine.mjs';
import {drawTrack} from './track.mjs';
const $=id=>document.getElementById(id);
const choices=[...document.querySelectorAll('[data-pace]')], key='pursuit-line:last:v1';
const names={win:'本队获胜',loss:'对手获胜',dnf:'未能完赛',tie:'同秒平局'};
const notes={float:'降低速度，给疲劳队员留出距离余量。',tempo:'按巡航速度过线，轮换能分摊迎风消耗。',drive:'抢回秒差，领骑与跟骑的体能消耗都会上升。'};
let live=start(), pace='tempo', saved=null, viewing=null, tick=0;
try{const record=JSON.parse(localStorage.getItem(key));if(record&&replay(record).ending)saved=record;}catch{}
function delta(gap){return gap===null?'—':gap===0?'齐平':(gap<0?'−':'+')+(Math.abs(gap)/1000).toFixed(3)+' s';}
function render(previous=null){
  const s=viewing?replay(viewing,tick):live, ended=!!s.ending;
  $('league').textContent='对阵 '+rivals[s.course];$('time').textContent=clock(s.third);$('rtime').textContent=clock(s.rival);$('gap').textContent=delta(s.gap);
  $('result').textContent=s.ending?names[s.ending]:s.lap?'第 '+s.lap+' 圈':'发车就位';
  const split=s.splits.at(-1);
  $('summary').textContent=split?[
    split.rotate?'已换领骑':'保持队列',
    split.finishers[2]?'计时轮 '+riders[split.finishers[2].id].name:'不足三人',
    ...split.dropped.map(d=>riders[d.id].name+' 掉队')
  ].join(' · '):'从相对的直道发车，十六圈后比较第三轮时间。';
  $('controls').hidden=ended||!!viewing;$('finish').hidden=!ended||!!viewing;$('review').hidden=!viewing;
  $('bench-title').textContent=viewing?'逐圈回放':ended?'比赛结果':'场边指挥';
  if(ended)$('finishtext').textContent= s.ending==='dnf'?'第 '+s.lap+' 圈仅剩 '+s.order.length+' 名队员，没有第三轮成绩。':names[s.ending]+' · '+riders[split.finishers[2].id].name+' 在 '+clock(s.third)+' 压线。';
  if(viewing){$('scrub').max=viewing.actions.length;$('scrub').value=tick;$('scrubval').textContent=tick+' / '+viewing.actions.length;$('prev').disabled=tick===0;$('next').disabled=tick===viewing.actions.length;}
  $('upcoming').textContent='第 '+Math.min(laps,s.lap+1)+' / 16 圈';
  for(const b of choices)b.setAttribute('aria-pressed',String(pace===b.dataset.pace));$('pace-note').textContent=notes[pace];
  $('rotate').disabled=!s.lap;$('change').textContent=!s.lap?'首圈固定队列':s.order.length>1?riders[s.order[0]].name+' → '+riders[s.order[1]].name:'';
  $('roster').replaceChildren();
  const occupants=[...s.order,...s.drops.map(d=>d.id)];
  for(const [i,id] of occupants.entries()){
    const li=document.createElement('li'),out=!s.order.includes(id);
    li.className='rider'+(s.energy[id]<25?' low':'');
    li.innerHTML='<span class="rank"></span><strong></strong><div class="energy"><span></span></div><span class="number"></span>';
    li.querySelector('.rank').textContent=out?'×':String(i+1).padStart(2,'0');
    li.querySelector('strong').textContent=riders[id].name;
    const role=document.createElement('small');role.textContent=out?'已掉队':i===0?'领骑':i===2?'计时轮':'跟骑';li.querySelector('strong').append(role);
    li.querySelector('.energy span').style.width=100*s.energy[id]/riders[id].stock+'%';
    li.querySelector('.number').textContent=s.energy[id];$('roster').append(li);
  }
  $('rows').replaceChildren();
  for(const x of [...s.splits].reverse()){
    const tr=document.createElement('tr');
    for(const v of [x.lap,riders[x.leader].name,paces[x.pace].name+(x.rotate?' ↺':''),clock(x.third),delta(x.gap),x.dropped.map(d=>riders[d.id].name).join('、')||'—']){
      const td=document.createElement('td');td.textContent=v;tr.append(td);
    }
    $('rows').append(tr);
  }
  $('count').textContent=s.lap+' / 16';$('saved').hidden=!saved||!!viewing;
  drawTrack(s,previous);
}
choices.forEach(b=>b.onclick=()=>{pace=b.dataset.pace;render();});
$('ride').onclick=()=>{const prev=live;live=step(live,{pace,rotate:$('rotate').checked});$('rotate').checked=false;if(live.ending){saved=encode(live);try{localStorage.setItem(key,JSON.stringify(saved));}catch{}}render(prev);};
function watch(record){viewing=record;tick=0;render();$('scrub').focus();}
$('watch').onclick=()=>watch(encode(live));$('saved').onclick=()=>watch(saved);
$('scrub').oninput=e=>{tick=Number(e.target.value);render();};$('prev').onclick=()=>{tick--;render();};$('next').onclick=()=>{tick++;render();};
$('back').onclick=()=>{viewing=null;render();};
$('reset').onclick=()=>{live=start($('course').value);viewing=null;pace='tempo';$('rotate').checked=false;render();};
render();
