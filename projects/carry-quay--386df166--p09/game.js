(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const ids = ['A','B','C'], names = ['驳船','货栈','远洋'];
  const key = 'carry-quay-v1';
  let opening=0, mode='cpu', state=Quay.create(), selected=0, seal=-1, cpuTimer;
  const name = player => player===0 ? (mode==='cpu'?'你':'橙方') : (mode==='cpu'?'领航长':'青方');
  const wheelName = i => ids[i]+' 轮';
  const two = n => String(n).padStart(2,'0');
  const idle = () => !state.done && !(mode==='cpu' && state.player===1);

  function resetSelection() {
    selected = [0,1,2].find(i => i!==state.ban);
    seal=-1;
  }
  function save() {
    try {
      localStorage.setItem(key,JSON.stringify({opening,mode,moves:state.moves.map(m=>[m.wheel,m.seal])}));
      $('storage').textContent='';
    } catch {
      $('storage').textContent='本机无法保存进度';
    }
  }
  function restore() {
    let stored;
    try { stored=localStorage.getItem(key); } catch {
      $('storage').textContent='本机无法读取进度';return;
    }
    if (stored===null) return;
    try {
      const raw=JSON.parse(stored);
      if (!raw || !Number.isInteger(raw.opening) || !Quay.openings[raw.opening] || !['cpu','local'].includes(raw.mode) || !Array.isArray(raw.moves) || raw.moves.length>18) throw Error();
      let restored = Quay.create(raw.opening);
      for (const move of raw.moves) {
        if(!Array.isArray(move)||move.length!==2) throw Error();
        restored=Quay.play(restored,...move);
      }
      opening=raw.opening;mode=raw.mode;state=restored;resetSelection();
    } catch { $('storage').textContent='旧进度无法复现，已回到开局'; }
  }
  function dial(value,base,chosen) {
    const tone = chosen?'#b7512f':'#527470', ticks=[];
    for(let i=0;i<=24;i++) {
      const t = (140+i*260/24)*Math.PI/180;
      const inner=i%4===0?39:42;
      ticks.push('<line x1="'+(50+inner*Math.cos(t))+'" y1="'+(50+inner*Math.sin(t))+'" x2="'+(50+45*Math.cos(t))+'" y2="'+(50+45*Math.sin(t))+'" stroke-width="'+(i%4===0?2:1)+'"/>');
    }
    const angle=(140+260*value/(base-1))*Math.PI/180;
    const point=[50+46*Math.cos(angle),50+46*Math.sin(angle)];
    return '<span class="dial"><svg aria-hidden="true" viewBox="0 0 100 100"><circle cx="50" cy="50" r="49" fill="#e8e6d8" stroke="#a5aa97"/><circle cx="50" cy="50" r="36" fill="#fbf6e8" stroke="#c8c9b7"/><g stroke="'+tone+'">'+ticks.join('')+'</g><circle cx="'+point[0]+'" cy="'+point[1]+'" r="4" fill="'+tone+'"/></svg><strong>'+value+'</strong></span>';
  }
  function render() {
    const next=Quay.transfer(state.digits,selected);
    if(next.done || !state.seals[state.player]) seal=-1;
    $('turn').textContent=state.done?'已清仓':'第 '+two(state.moves.length+1)+' 手 · '+name(state.player)+'行动';
    $('wheels').innerHTML=state.digits.map((digit,i)=>{
      const chosen=i===selected&&!state.done, banned=i===state.ban;
      return '<button type="button" class="wheel '+(chosen?'selected ':'')+(banned?'banned':'')+'" data-wheel="'+i+'" aria-pressed="'+chosen+'" aria-label="'+wheelName(i)+' '+names[i]+'，当前 '+digit+'，满 '+Quay.bases[i]+' 进位" '+(!idle()||banned?'disabled':'')+'><span class="wheelTop"><b>'+ids[i]+'</b><span>'+names[i]+'</span></span>'+dial(digit,Quay.bases[i],chosen)+'<span class="wheelfoot">满 '+Quay.bases[i]+' · 得 '+Quay.prizes[i]+' 分</span><span class="chosen">'+(banned?'本手已封':state.done?'已结算':chosen?'● 已选中':'选择此轮')+'</span></button>';
    }).join('');
    const winner=state.scores[0]===state.scores[1]?'平局':name(state.scores[0]>state.scores[1]?0:1)+'获胜';
    if (state.done) {
      const finalMove=state.moves.at(-1);
      $('preview').innerHTML='<strong>清仓结算　'+state.scores.join(' ∶ ')+' · '+winner+'</strong><span class="trace">末手：'+name(finalMove.player)+'转 '+wheelName(finalMove.wheel)+'，'+finalMove.chain.map(wheelName).join(' → ')+' 进位，共 +'+finalMove.gain+' 分。</span>';
    } else if (!idle()) {
      $('preview').textContent='领航长正在选择轮盘…';
    } else {
      const path=next.chain.length?next.chain.map(wheelName).join(' → ')+' 进位':'未触发进位';
      $('preview').innerHTML='<b>本手预演</b>　'+path+'，<strong>+'+next.gain+' 分</strong>。<span class="trace">转后盘面　'+next.digits.join(' · ')+(next.done?'　/　立即清仓':seal>=0?'　/　对手禁用 '+wheelName(seal):'')+'</span>';
    }
    $('sealControl').hidden=state.done;
    $('analyse').hidden=!state.done;
    $('seal').value=seal;
    $('seal').disabled=!idle()||!state.seals[state.player]||next.done;
    $('commit').textContent=state.done?'再开一局 ↗':idle()?'转动 '+wheelName(selected)+' →':'对手行动中';
    $('commit').disabled=!state.done&&!idle();
    $('scores').innerHTML=[0,1].map(i=>'<div class="scoreline"><div><b class="playerName p'+i+'">'+name(i)+'</b><small>封签 '+(state.seals[i]?'1 张':'已用')+'</small></div><strong>'+two(state.scores[i])+'</strong></div>').join('');
    $('count').textContent=two(state.moves.length)+' 手';
    $('journal').innerHTML=state.moves.length?state.moves.map((m,i)=>'<div class="entry"><small>'+two(i+1)+'</small><span>'+name(m.player)+'转 '+wheelName(m.wheel)+'<i>'+ (m.chain.length?m.chain.map(j=>ids[j]).join(' → ')+' 进位':'装载一格')+(m.seal<0?'':' · 封 '+wheelName(m.seal))+'</i></span><em>+'+m.gain+'</em></div>').reverse().join(''):'<p>已靠港。首手完成后，转运与得分将记在这里。</p>';
    $('config').textContent=Quay.openings[opening].name+'　/　'+(mode==='cpu'?'人机对弈':'同屏双人');
  }
  function perform(wheel,lock) {
    state=Quay.play(state,wheel,lock);
    resetSelection();save();render();scheduleCpu();
  }
  function scheduleCpu() {
    clearTimeout(cpuTimer);
    if(!state.done && mode==='cpu' && state.player===1 && !$('dialog').open) {
      cpuTimer=setTimeout(()=>{
        const move=Quay.ranked(state)[0];
        perform(move.wheel,move.seal);
      },800);
    }
  }
  function openDialog(tag,html) {
    clearTimeout(cpuTimer);
    $('dialogTag').textContent=tag;$('dialogBody').innerHTML=html;
    if(!$('dialog').open) $('dialog').showModal();
  }
  function describeMove(move) {
    return '转 '+wheelName(move.wheel)+'，'+(move.seal<0?'保留封签':'封 '+wheelName(move.seal));
  }
  function net(value) {
    return value===0?'打平':(value>0?'多得 ':'少得 ')+Math.abs(value)+' 分';
  }
  function analyse() {
    if (!state.done) return;
    let board=Quay.create(opening);
    const steps=state.moves.map(move=>{
      const before=board;
      const choices=Quay.ranked(before);
      const actual=choices.find(m=>m.wheel===move.wheel && m.seal===move.seal);
      board=Quay.play(before,move.wheel,move.seal);
      return {before,choices,actual,loss:choices[0].value-actual.value};
    });
    const pivot=steps.reduce((best,step,i)=>step.loss>steps[best].loss?i:best,0);
    openDialog('VOYAGE REVIEW','<h2 id="dialogTitle">逐手复盘</h2><label class="field">选择手数<select id="reviewStep">'+steps.map(({before,actual},i)=>'<option value="'+i+'">第 '+two(i+1)+' 手 · '+name(before.player)+' · '+describeMove(actual)+'</option>').join('')+'</select></label><div id="reviewBefore"></div><label class="field">比较可行走法<select id="candidate"></select></label><div id="forecast" aria-live="polite"></div><button class="primary" id="gotIt">返回结算</button>');
    $('reviewStep').value=pivot;
    function inspect() {
      const {before,choices,actual,loss}=steps[Number($('reviewStep').value)];
      $('reviewBefore').innerHTML='<p>手前轮值 <b>'+before.digits.join(' · ')+'</b>　'+(before.ban<0?'三轮可选':wheelName(before.ban)+' 被封')+'</p><p>实战：'+describeMove(actual)+'。'+(loss?'这一选择让行动方少争取 '+loss+' 分净胜分。':'这一手已达到最佳净胜分。')+'</p>';
      $('candidate').innerHTML=choices.map((m,i)=>'<option value="'+i+'">'+describeMove(m)+'　'+(m.value===choices[0].value?'★ 最优':'')+'</option>').join('');
      function forecast() {
        const m=choices[Number($('candidate').value)];
        let current=Quay.play(before,m.wheel,m.seal);
        const continuation=[];
        while(!current.done) {
          const reply=Quay.ranked(current)[0];
          continuation.push(name(current.player)+'转 '+ids[reply.wheel]+(reply.seal<0?'':' 封 '+ids[reply.seal])+'（+'+reply.gain+'）');
          current=Quay.play(current,reply.wheel,reply.seal);
        }
        $('forecast').innerHTML='<p><b>即时 +'+m.gain+' 分</b>　从本手到清仓，行动方'+net(m.value)+'。</p><p>双方随后都选最佳走法，本局总分 <b>'+current.scores.join(' ∶ ')+'</b>。</p><details><summary>展开后续走法（'+continuation.length+' 手）</summary><p>'+(continuation.join(' → ')||'本手已清仓。')+'</p></details>';
      }
      $('candidate').onchange=forecast;forecast();
    }
    $('reviewStep').onchange=inspect;inspect();
  }
  function setup() {
    openDialog('NEW VOYAGE','<h2 id="dialogTitle">开始新对局</h2><label class="field">对手<select id="mode"><option value="cpu">领航长 · 电脑</option><option value="local">同屏双人</option></select></label><label class="field">开局<select id="opening">'+Quay.openings.map((o,i)=>'<option value="'+i+'">'+o.name+'　'+o.digits.join(' · ')+'</option>').join('')+'</select></label><p id="openingTip"></p><p>开始后将替换当前对局。</p><button id="start" class="primary">开航 →</button>');
    $('mode').value=mode;$('opening').value=opening;
    const describe=()=>$('openingTip').textContent=Quay.openings[Number($('opening').value)].tip;
    describe();$('opening').onchange=describe;
    $('start').onclick=()=>{
      opening=Number($('opening').value);mode=$('mode').value;state=Quay.create(opening);resetSelection();save();$('dialog').close();render();
    };
  }
  $('wheels').onclick=e=>{
    const b=e.target.closest('button[data-wheel]');
    if(!b||b.disabled||!idle()) return;
    selected=Number(b.dataset.wheel);render();$('wheels').children[selected].focus({preventScroll:true});
  };
  $('seal').onchange=e=>{seal=Number(e.target.value);render();};
  $('commit').onclick=()=>{if(state.done) setup();else if(idle()) perform(selected,seal);};
  $('analyse').onclick=analyse;
  $('newGame').onclick=setup;$('openSetup').onclick=setup;
  $('rules').onclick=()=>openDialog('FIELD MANUAL','<h2 id="dialogTitle">码头玩法</h2><ol><li>双方轮流选一个可用货轮，将数字加 1，然后交班。</li><li>A、B、C 分别满 2、3、3 时归零。每个归零的轮给本手行动者 1、2、3 分，并向右推一格。</li><li>每人有一张封签。转动前可指定一个轮，使对手下一手无法从该轮开始。连锁仍能穿过封轮。</li><li>C 轮归零立即清仓，累计得分高者获胜，同分为平局。</li></ol><p><strong>举例</strong>　盘面为 1 · 2 · 1，转 A 后 A 和 B 都归零，C 变成 2。你得 3 分。</p><button class="primary" id="gotIt">返回码头</button>');
  $('close').onclick=()=>$('dialog').close();
  $('dialog').onclick=e=>{if(e.target.id==='gotIt') $('dialog').close();};
  $('dialog').addEventListener('close',scheduleCpu);
  restore();render();scheduleCpu();
})();
