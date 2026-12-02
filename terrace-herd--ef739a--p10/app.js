(() => {
  'use strict';
  const E = Terrace, $ = id => document.getElementById(id);
  const study = {
    free:{name:'自由对弈', note:'从山坡四角开局，山羊先行。'},
    leap:{name:'残局一 · 断径', note:'执虎。在羊阵中找出通向第五只羊的跳路。'},
    lock:{name:'残局二 · 封山', note:'执羊。移动一只羊，封住四虎最后的出口。'},
    fork:{name:'残局三 · 双关', note:'执虎。先调整虎位，让羊群下一手顾此失彼。'}
  };
  const saveKey = 'terrace-herd-v1', names = ['空点','山羊','山虎'];
  let scenario = 'free', human = E.G, level = 'ridge', records = [], states = [], seen = [];
  let selected = -1, reviewing = null, pointer = 12, timer, worker = null, epoch = 0, hint = '';
  const current = () => states.at(-1);
  const end = () => E.outcome(current(),seen);
  const botTurn = () => human !== 0 && current().turn !== human;
  function startPosition(id) {
    return id === 'free' ? E.initial() : E.restore(E.initial(), TerraceStudies[id].prefix).at(-1);
  }
  function store() {
    try { localStorage.setItem(saveKey,JSON.stringify({scenario,human,level,records})); } catch {}
  }
  function cancelBot() {
    clearTimeout(timer);
    if (worker) worker.terminate();
    worker = null; epoch++;
  }
  function reset(id, player, difficulty, history = []) {
    const initial = startPosition(id);
    const replayed = E.restore(initial,history);
    cancelBot(); scenario = id; human = player; level = difficulty; records = history.slice();
    states = replayed; seen = states.map(E.key); selected = -1; reviewing = null; hint = '';
  }
  try {
    const saved = JSON.parse(localStorage.getItem(saveKey));
    if (!saved || !Object.hasOwn(study,saved.scenario) || ![0,1,2].includes(saved.human)
      || !['ridge','trail'].includes(saved.level) || !Array.isArray(saved.records)) throw Error();
    reset(saved.scenario,saved.human,saved.level,saved.records);
  } catch { reset('free',E.G,'ridge'); }
  const pitch = 18, origin = 14;
  const pos = i => [origin + i % 5 * pitch, origin + Math.floor(i/5) * pitch];
  const icon = (side,cls) => '<span class="'+cls+' '+(side===E.T?'tiger':'goat')+'"><svg aria-hidden="true"><use href="#'+(side===E.T?'tiger':'goat')+'"/></svg></span>';
  function setupBoard() {
    let paths = '';
    for (let i=0;i<25;i++) {
      const [x,y] = pos(i);
      for (const j of E.adj[i]) if (j>i) { const [u,v]=pos(j); paths += 'M'+x+' '+y+'L'+u+' '+v; }
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.point = i; b.style.left = x+'%'; b.style.top = y+'%';
      b.onclick = () => { pointer=i; press(i); };
      b.onkeydown = ev => {
        const delta={ArrowUp:-5,ArrowDown:5,ArrowLeft:-1,ArrowRight:1}[ev.key];
        if (!delta) return;
        ev.preventDefault();
        if (Math.abs(delta)===1 && Math.floor((i+delta)/5)!==Math.floor(i/5)) return;
        const to=i+delta; if(to<0||to>24)return;
        pointer=to; setTabStops(); $('points').children[to].focus();
      };
      $('points').append(b);
    }
    let labels='';
    for (let k=0;k<5;k++) {
      const s=origin+k*pitch;
      labels+='<text class="board-label" x="'+s+'" y="7.8" text-anchor="middle">'+ 'ABCDE'[k]+'</text>';
      labels+='<text class="board-label" x="6.1" y="'+(s+.9)+'" text-anchor="middle">'+(5-k)+'</text>';
    }
    $('roads').innerHTML='<path class="net" d="'+paths+'"/>'+labels;
  }
  function setTabStops(){Array.from($('points').children).forEach((b,i)=>b.tabIndex=i===pointer?0:-1);}
  function board(s,moves,last) {
    const dest = selected<0?[]:moves.filter(m=>m.from===selected);
    Array.from($('points').children).forEach((b,i)=>{
      const pc=s.board[i], legal=dest.find(m=>m.to===i);
      b.className='point '+(pc?'occupied':'empty')+(legal?' legal':'')+(legal&&legal.over>=0?' jump':'')
        +(selected===i?' selected':'')+(last?.[1]===i?' latest':'');
      b.innerHTML = pc ? icon(pc,'piece') : '';
      b.setAttribute('aria-label',E.coord(i)+' '+names[pc]+(legal?(legal.over>=0?' 可跳吃':' 可移动'):''));
      b.setAttribute('aria-pressed',String(selected===i));
    });
    setTabStops();
  }
  function describe(ply) {
    if(!ply) return scenario==='free'?'尚未落子。':'残局起始位置。';
    const [a,b]=records[ply-1], side=states[ply-1].turn;
    if(a<0) return '山羊投放于 '+E.coord(b);
    const over=states[ply].taken>states[ply-1].taken;
    return names[side]+' '+E.coord(a)+' → '+E.coord(b)+(over?'，跳吃 '+E.coord((a+b)/2):'');
  }
  function render() {
    const ply=reviewing??records.length, s=states[ply], moves=E.moves(s), result=E.outcome(s,seen.slice(0,ply+1),moves);
    const past=reviewing!==null, bot=!past&&botTurn(), side=result?.winner||s.turn;
    board(s,moves,records[ply-1]);
    $('stage-name').textContent=study[scenario].name;
    $('reserve').textContent=20-s.placed+' / 20'; $('taken').textContent=s.taken+' / 5'; $('trapped').textContent=E.pressure(s).trapped+' / 4';
    $('latest').textContent=describe(ply);
    $('board-state').textContent=(past?'回看':'棋局')+' · 第 '+ply+' 手 · '+(s.placed===20?'移动阶段':'投放阶段');
    $('turn-kicker').textContent=past?'REPLAY':result?'GAME RESULT':'CURRENT TURN';
    $('sigil').innerHTML=icon(side,'medal');
    $('who').textContent=result?(result.winner?names[result.winner]+'胜':'和棋'):names[s.turn]+'回合';
    $('actor').textContent=past?'棋谱回放':result?(result.winner===0?'双方和棋':human===0?'对局结束':human===result.winner?'你赢了':'电脑获胜'):human===0?'同桌双人':bot?'电脑执'+(s.turn===E.T?'虎':'羊'):'你执'+(s.turn===E.T?'虎':'羊');
    const phaseText=s.turn===E.G && s.placed<20?'点击一个空交点，放下一只山羊。':selected>=0?'点击标出的落点走子，菱形表示跳吃。':'先选一枚己方棋子，再点相连的空交点。';
    $('instruction').textContent=result?(result.reason==='capture'?'山虎已捕获第五只山羊。':result.reason==='repeat'?'同一方行棋的相同局面第三次出现。':names[s.turn]+'已经没有合法行动。'):past?describe(ply):hint||(bot?'正在推演下一步。':phaseText);
    $('next-study').hidden=past||!result;
    $('next-study').textContent=human===result?.winner&&scenario!=='fork'&&scenario!=='free'?'下一残局 →':'重新对弈';
    $('replay').hidden=past; const pane=$('replay-pane');
    pane.hidden=!past;
    if(past) { $('scrub').max=records.length; $('scrub').value=ply; $('ply-number').textContent=ply+' / '+records.length;
      $('prev').disabled=ply===0; $('next').disabled=ply===records.length; }
  }
  function commit(m) {
    const s=E.move(current(),m.from,m.to,seen);
    records.push([m.from,m.to]); states.push(s); seen.push(E.key(s));
    selected=-1; hint=''; store(); render(); schedule();
  }
  function schedule() {
    cancelBot();
    if(reviewing!==null||end()||!botTurn()||$('modal').open) return;
    const revision=epoch;
    const apply=m=>{if(revision===epoch && m && reviewing===null && !$('modal').open)commit(m);};
    timer=setTimeout(()=>{
      if(location.protocol.startsWith('http')&&typeof Worker!=='undefined'){
        try {
          worker=new Worker('think.js');
          worker.onmessage=ev=>apply(ev.data);
          worker.onerror=()=>{if(revision===epoch)apply(E.choose(current(),seen,level).move);};
          worker.postMessage({state:current(),history:seen,level}); return;
        } catch {}
      }
      apply(E.choose(current(),seen,level).move);
    },200);
  }
  function press(i) {
    if(reviewing!==null||end()||botTurn()) return;
    const s=current(), moves=E.moves(s);
    const m=moves.find(m=>m.from===selected&&m.to===i);
    if(m){commit(m);return;}
    if(s.turn===E.G && s.placed<20)hint='投放阶段只能选择空交点。';
    else if(s.board[i]===s.turn) {
      if(selected===i){selected=-1;hint='';}
      else if(!moves.some(m=>m.from===i)){selected=-1;hint='这枚棋子被围住了，请选另一枚。';}
      else {selected=i;hint='';}
    } else hint=selected<0?'请先选择己方可以移动的棋子。':'该处不能到达。请点标出的落点。';
    render();
  }
  function open(title,html) {
    cancelBot(); $('modal-title').textContent=title; $('dialog-content').innerHTML=html; $('modal').showModal();
  }
  function newGame() {
    open('更换棋局','<fieldset><legend>棋局</legend><select id="scenario" aria-label="棋局">'+Object.entries(study).map(([k,v])=>'<option value="'+k+'">'+v.name+'</option>').join('')+'</select><p id="study-note" class="study-hint"></p></fieldset><fieldset id="side-field"><legend>执子</legend><select id="side" aria-label="执子"><option value="1">山羊 · 先手</option><option value="2">山虎 · 后手</option><option value="0">同桌双人</option></select></fieldset><fieldset id="level-field"><legend>电脑棋力</legend><select id="level" aria-label="电脑棋力"><option value="ridge">山脊 · 深入推演</option><option value="trail">山径 · 入门对局</option></select></fieldset><div class="dialog-actions"><button id="begin">开始此局</button></div>');
    $('scenario').value=scenario;$('side').value=human;$('level').value=level;
    function sync(){const id=$('scenario').value;$('study-note').textContent=study[id].note;
      $('side-field').hidden=id!=='free';$('level-field').hidden=id==='free'&&$('side').value==='0';}
    $('scenario').onchange=sync;$('side').onchange=sync;sync();
    $('begin').onclick=()=>{const id=$('scenario').value;reset(id,id==='free'?Number($('side').value):startPosition(id).turn,$('level').value);
      store(); $('modal').close(); render(); schedule();};
  }
  function review(p){reviewing=Math.max(0,Math.min(records.length,p));selected=-1;hint='';cancelBot();render();}
  $('newgame').onclick=newGame;
  $('rules').onclick=()=>open('玩法','<ol class="help-list"><li><b>执羊围虎。</b>羊先行，每回合在空交点放一只。二十只羊全部上场后，每回合选一只，沿线走到相邻空点。</li><li><b>执虎破围。</b>虎从四角出发，每回合可沿线走一步，或沿直线跳过一只相邻的羊，落在其后的空点。每手最多捕羊一只，可以放弃跳吃。</li><li><b>胜负。</b>捕到五羊，虎胜。轮到行棋的一方如全无合法行动即告负。移动阶段同方行棋的相同局面第三次出现则和棋。</li><li><b>操作。</b>点击交点；键盘可用 Tab 进入棋盘，用方向键选点、Enter 落子。标点为可走位置，菱形为跳吃。</li></ol>');
  $('next-study').onclick=()=>{const next={leap:'lock',lock:'fork'}[scenario];
    const id=end()?.winner===human&&next?next:scenario;reset(id,id==='free'?human:startPosition(id).turn,level);store();render();schedule();};
  $('modal').querySelector('.close').onclick=()=>$('modal').close();
  $('modal').addEventListener('close',schedule);
  $('modal').addEventListener('click',ev=>{if(ev.target===$('modal')){const r=$('modal').getBoundingClientRect();
    if(ev.clientX<r.left||ev.clientX>r.right||ev.clientY<r.top||ev.clientY>r.bottom)$('modal').close();}});
  const pane=document.createElement('div');pane.className='replay-pane';pane.id='replay-pane';pane.hidden=true;
  pane.innerHTML='<div class="replay-row"><button id="prev">上一手</button><strong id="ply-number"></strong><button id="next">下一手</button><button id="live">返回棋局</button></div><input id="scrub" type="range" aria-label="回放手数" min="0" step="1">';
  document.querySelector('.under').after(pane);
  $('replay').onclick=()=>review(records.length);$('prev').onclick=()=>review(reviewing-1);$('next').onclick=()=>review(reviewing+1);
  $('scrub').oninput=()=>review(+$('scrub').value);$('live').onclick=()=>{reviewing=null;render();schedule();};
  setupBoard(); render(); schedule();
})();
