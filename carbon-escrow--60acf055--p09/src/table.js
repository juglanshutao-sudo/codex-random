const $=id=>document.getElementById(id);
const who={A:'A 炭黑',B:'B 朱砂'};
const storageKey='carbon-escrow/log/v1';
let log=Carbon.fresh(Carbon.shuffled(),Math.random()<.5?'A':'B'), picks={}, revealed=false;
const message=text=>{$('message').textContent=text;};
try{const saved=localStorage.getItem(storageKey);if(saved){const data=JSON.parse(saved);Carbon.replay(data);log=data;}}catch{message('自动续局不可用，可用局谱文件恢复。');}
function persist(){
  try{localStorage.setItem(storageKey,JSON.stringify(log));}catch{message('浏览器未保存进度，请导出局谱备份。');}
}
function clearPicks(){picks={};revealed=false;}
function setLog(next){Carbon.replay(next);log=next;clearPicks();message('');persist();render();}
function finish(action){
  const move={a:picks.A,b:picks.B,action};
  setLog({...log,rounds:[...log.rounds,move]});
}
function button(label,id,onclick,options={}){
  const b=document.createElement('button');b.textContent=label;b.id=id;b.onclick=onclick;
  b.disabled=!!options.disabled;b.className=options.className||'';return b;
}
function render(){
  const s=Carbon.replay(log),i=s.rows.length, root=$('choice');
  const rack=s.rack;
  $('gallery').classList.toggle('finished',s.done);
  $('analysis').hidden=!s.done;
  if(s.done){
    $('analysisRound').replaceChildren(...s.rows.slice(0,5).map(row=>{
      const option=document.createElement('option');
      option.value=row.round;
      option.textContent='第 '+row.round+' 轮 · '+PLATES[row.value][0];
      return option;
    }));
    showDecision();
  }
  $('round').textContent=s.done?'六版清算':`第 ${i+1} 轮 · 版单`;
  $('seal').textContent='⊕ 套准印　'+who[s.seal];
  $('sa').textContent=s.score.A;$('sb').textContent=s.score.B;
  $('rack').textContent=rack?`${who[rack.owner]}挂《${PLATES[rack.value][0]}》· 押${who[rack.guess]}。`:'空架';
  $('gallery').innerHTML=(s.done?log.order:log.order.slice(i,i+3)).map((v,k)=>`<div class="tile ${k===0?'current':''}"><div class="plate-label">${s.done?'已结清': ['本轮 · NOW','下轮 · NEXT','再下轮 · LATER'][k]}</div>${landscape(v)}<h2>${PLATES[v][0]}<b class="value">${v}</b></h2><i>${PLATES[v][1]}</i></div>`).join('');
  $('startSeal').value=log.seal;$('startSeal').disabled=!!i||revealed;
  $('undo').disabled=!i&&!revealed;root.replaceChildren();
  $('rows').innerHTML=s.rows.length?s.rows.map(r=>{
    const pays=r.payout.map(p=>`${{hit:'押中',miss:'押错',bank:'入库'}[p.kind]}《${PLATES[p.value][0]}》→ ${p.owner} +${p.amount}`).join('；');
    const dry=r.rack?`${r.winner} 挂《${PLATES[r.value][0]}》押 ${r.rack.guess}`:'';
    return `<p><b>${r.round}.　${r.a} 对 ${r.b} · ${r.winner} 得版</b>　${[pays,dry].filter(Boolean).join('；')}　<b>${r.score.A} ∶ ${r.score.B}</b></p>`;
  }).join(''):'<p class="empty">第一轮结算后，在这里核对双方的每笔得分。</p>';
  if(s.done){
    $('phase').textContent=s.score.A===s.score.B?'双方和局':who[s.score.A>s.score.B?'A':'B']+'获胜';
    $('guide').textContent='六轮已结清。导出局谱可保存牌序、起始套准印和每手决策。';return;
  }
  if(revealed){
    const w=picks.A===picks.B?s.seal:picks.A>picks.B?'A':'B';
    $('phase').textContent=who[w]+'获版 · '+picks.A+' 对 '+picks.B;
    let prior='';
    if(rack){const hit=rack.guess===w;prior='旧架'+(hit?'押中，':'押错，')+who[hit?rack.owner:rack.owner==='A'?'B':'A']+' +'+rack.value*(hit?2:1)+'。';}
    $('guide').textContent=prior+(i===5?'末轮只可入库。':'请赢家决定新版去向，再把结果记入账本。');
    const group=document.createElement('div');group.className='actions';root.append(group);
    group.append(button('立即入库 +'+log.order[i],'bank',()=>finish('bank')));
    if(i<5)for(const guess of ['A','B'])group.append(button('挂版 · 押'+who[guess],'guess'+guess,()=>finish(guess)));
    group.append(button('更正亮价','edit',()=>{revealed=false;render();}));return;
  }
  $('phase').textContent='录入已亮出的竞价牌';
  $('guide').textContent='用上方版单代替纸牌堆。桌上同时亮牌后，再点选双方出价。';
  for(const side of ['A','B']){
    const row=document.createElement('div');row.className='bidrow';const name=document.createElement('b');name.textContent=who[side];row.append(name);
    for(let v=1;v<=6;v++){
      const b=button(String(v),side+v,()=>{picks[side]=v;render();},{disabled:!s.hand[side].includes(v),className:picks[side]===v?'chosen':''});
      b.setAttribute('aria-pressed',String(picks[side]===v));b.setAttribute('aria-label',who[side]+' 出 '+v);row.append(b);
    }
    root.append(row);
  }
  root.append(button('核对亮价 →','reveal',()=>{revealed=true;render();},{disabled:!picks.A||!picks.B,className:'primary'}));
}
$('undo').onclick=()=>{if(revealed){clearPicks();render();}else if(log.rounds.length)setLog({...log,rounds:log.rounds.slice(0,-1)});};
function replaceOkay(){return !log.rounds.length||confirm('替换当前局谱？需要留存时，请先导出。');}
$('again').onclick=()=>{if(replaceOkay())setLog(Carbon.fresh(log.order,log.seal==='A'?'B':'A'));};
$('shuffle').onclick=()=>{if(replaceOkay())setLog(Carbon.fresh(Carbon.shuffled(),Math.random()<.5?'A':'B'));};
$('startSeal').onchange=e=>setLog(Carbon.fresh(log.order,e.target.value));
$('save').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(log,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='carbon-escrow.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('import').onchange=async event=>{
  const input=event.target;
  try{const file=input.files[0];if(!file)return;if(file.size>65536)throw Error('局谱文件超过 64 KB');
    const data=JSON.parse(await file.text());Carbon.replay(data);
    if(replaceOkay()){setLog(data);message('已读入局谱。');}
  }catch(error){message('读取失败：'+error.message);}finally{input.value='';}
};
function showDecision(){
  const analysis=Carbon.compareDecision(log,Number($('analysisRound').value));
  const {row,possible,alternatives,nextWinner}=analysis;
  $('known').textContent=who[row.winner]+' 获得《'+PLATES[row.value][0]+'》。依当时余牌与套准印，下轮所有合法出价组合中 A 胜 '+possible.A+' 组，B 胜 '+possible.B+' 组。实录下轮赢家为 '+who[nextWinner]+'。';
  const labels={bank:'立即入库',A:'挂版押 A',B:'挂版押 B'};
  $('alternatives').replaceChildren(...alternatives.map(alt=>{
    const card=document.createElement('div');
    if(alt.action===row.action)card.className='actual';
    const label=document.createElement('b');
    label.textContent=labels[alt.action]+(alt.action===row.action?' · 实录':'');
    const score=document.createElement('strong');
    score.textContent=alt.score.A+' ∶ '+alt.score.B;
    score.setAttribute('aria-label','终分 A '+alt.score.A+'，B '+alt.score.B);
    const diff=document.createElement('span');
    const change=alt.marginChange;
    diff.textContent=row.winner+' 分差变化 '+(change>0?'+':'')+change;
    card.append(label,score,diff);
    return card;
  }));
}
$('analysisRound').onchange=showDecision;
render();

$('useOrder').onclick=()=>{
  try{
    const raw=$('order').value.trim();
    const order=(/^[1-6]{6}$/.test(raw)?raw.split(''):raw.split(/[ ,，-]+/)).map(Number);
    const next=Carbon.fresh(order,log.seal);Carbon.replay(next);
    if(replaceOkay()){setLog(next);message('已按指定版序开局。');}
  }catch(error){message(error.message);}
};
