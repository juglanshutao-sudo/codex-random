(() => {
  const $ = id=>document.getElementById(id);
  const K=Konane, stateKey='stone-table.konane.v1';
  let record, frames, cursor=0, selected=null, replayOnly=false, timer, epoch=0;
  const sessions={opening:null,'short-stop':null};
  const fresh=(size=6,base='opening',mode='ai')=>({format:'konane/1',size,base,mode,moves:[]});
  function persist() {
    sessions[record.base]={record,cursor,selected,replayOnly};
    try {localStorage.setItem(stateKey,JSON.stringify({active:record.base,sessions}));} catch {}
  }
  function stopTimer(){clearTimeout(timer);epoch++;}
  function load(r,at,marked=null,review=false) {
    const checked=K.read(r);
    stopTimer(); record={format:r.format,size:r.size,base:r.base,mode:r.mode,moves:r.moves.map(m=>m.slice())};
    replayOnly=review; frames=checked; cursor=Number.isInteger(at)?Math.min(Math.max(0,at),frames.length-1):frames.length-1;
    const s=frames[cursor];
    selected=!replayOnly && cursor===frames.length-1 && s.ply>=2 && K.legal(s).some(([a])=>a===marked)?marked:null;
    render();persist();schedule();
  }
  function isCpu(){return !replayOnly && record.mode==='ai' && frames[cursor].side===2 && cursor===record.moves.length;}
  function schedule() {
    stopTimer();
    if(!isCpu() || $('dialog').open || !K.legal(frames[cursor]).length) return;
    const valid=epoch;
    timer=setTimeout(()=>{
      if(valid!==epoch) return;
      const move=K.choose(frames[cursor]);
      if(move) commit(move);
    },380);
  }
  function commit(move) {
    const next=K.play(frames[cursor],move);
    record.moves.push(move);frames.push(next);cursor++;selected=null;
    render();persist();schedule();
  }
  function go(to) {
    if(to<0 || to>=frames.length) return;
    stopTimer();cursor=to;selected=null;render();persist();schedule();
  }
  function stateText(s,moves,history) {
    const side=s.side===1?'黑方':'白方';
    if(history && (moves.length||cursor<record.moves.length)) {
      const atEnd=cursor===record.moves.length;
      return ['走谱回放',atEnd?'已到保存的最后一手。可回看前面的走法，也可选择从此处续弈。':'当前显示第 '+cursor+' 手后的棋面，可用箭头查看前后变化。','回放中 · 第 '+cursor+' 手'];
    }
    if(!moves.length) {
      const winner=s.side===1?'白方':'黑方';
      return [winner+'获胜',side+'没有合法跳法。可在走谱中逐手回看这局棋。','终局 · '+winner+'获胜'];
    }
    if(isCpu()) return ['白方思考中','对手正在选择走法。','白方正在选择走法…'];
    if(s.ply===0) return ['取走一枚黑石','点选铜环中的任意黑石，从角落或中央打开棋局。','点选有铜环的黑石，取走一枚。'];
    if(s.ply===1) return ['取走相邻白石','点选与空位上下左右相邻的白石。','点选与空位相邻的白石。'];
    if(selected!==null) {
      const count=moves.filter(([a])=>a===selected).length;
      return ['选择落点',count>1?'点选虚线圈落点。同方向连跳时，每一次落地都可以收手。':'点选虚线圈落点，移走跳过的敌石。','点选虚线圈落点，跳过敌石。'];
    }
    return ['选择'+(s.side===1?'黑':'白')+'石','点选带铜环的棋子，再选落点。跳过一枚相邻敌石即可吃掉它。','点选带铜环的棋子，再选落点。'];
  }
  function render() {
    const s=frames[cursor], moves=K.legal(s), history=replayOnly || cursor!==record.moves.length;
    const clickable=!history&&!isCpu(), side=s.side===1?'黑方':'白方', study=record.base==='short-stop';
    const [title,instruction,compact]=stateText(s,moves,history);
    $('actionTitle').textContent=title;$('instruction').textContent=instruction;$('mobileCue').textContent=compact;
    $('turnLabel').textContent=history?'走谱回放':!moves.length?'对局结束':side+' · '+(record.mode==='local'?'同屏棋手':s.side===1?'你':'电脑');
    $('turnStone').classList.toggle('whiteTurn',s.side===2);
    $('counter').textContent='PLY '+String(cursor).padStart(2,'0');
    $('mode').textContent=(study?'残局 · 短跳的代价':'自由对局')+'  /  '+(record.mode==='ai'?'人机':'同屏双人');
    $('size').textContent=s.n+' × '+s.n;
    $('boardCaption').textContent='黑 '+s.cells.filter(x=>x===1).length+'  ·  白 '+s.cells.filter(x=>x===2).length;
    const card=$('studyCard');
    card.querySelector('small').textContent=study?'自由对局':'残局研习';
    card.querySelector('strong').textContent=study?'返回自由对局':sessions['short-stop']?'继续残局研习':'一跳，还是两跳？';
    $('navPlay').classList.toggle('nav-on',!study);$('navStudy').classList.toggle('nav-on',study);
    const action=$('contextAction'); action.hidden=false;
    if(history && cursor===record.moves.length && moves.length) {
      action.textContent='从此处续弈 ↗';action.onclick=()=>load(record,cursor);
    } else if(history && cursor===record.moves.length) action.hidden=true;
    else if(history) {action.textContent='从这里另走 ↗';action.onclick=branch;}
    
    else if(!moves.length) {action.textContent='重新开局 ↗';action.onclick=newGame;}
    else if(selected!==null){action.textContent='取消选子';action.onclick=()=>{selected=null;render();persist();};}
    else action.hidden=true;
    $('studyAnalysis').hidden=!study;
    const last=cursor?record.moves[cursor-1]:null;
    const origins=new Set(moves.map(m=>m[0])), dests=new Set(moves.filter(([a])=>a===selected).map(m=>m[1]));
    document.querySelector('.slab').style.setProperty('--n',s.n);
    $('columns').replaceChildren(...Array.from({length:s.n},(_,i)=>span(String.fromCharCode(65+i))));
    $('rows').replaceChildren(...Array.from({length:s.n},(_,i)=>span(s.n-i)));
    const focused=document.activeElement?.dataset.cell;
    $('board').replaceChildren(...s.cells.map((v,i)=>{
      const b=document.createElement('button');b.type='button';b.dataset.cell=i;
      const origin=clickable&&origins.has(i), landing=clickable&&dests.has(i);
      const act=landing?'落点':origin?(s.ply<2?'可抽取':'可选'):'';
      b.className=['cell',origin&&'available',landing&&'landing',selected===i&&'picked',last?.includes(i)&&'last'].filter(Boolean).join(' ');
      b.setAttribute('aria-label',K.cellName(i,s.n)+' '+['空位','黑石','白石'][v]+(act?' '+act:''));
      if(act) b.dataset.act=act;
      b.tabIndex=act?0:-1;
      if(v) {const stone=span('');stone.className='pebble '+(v===1?'black':'white');stone.style.setProperty('--angle',((i*17)%29-14)+'deg');b.append(stone);}
      b.onclick=()=>{
        if(!clickable) return;
        if(landing) commit([selected,i]);
        else if(origin && s.ply<2) commit([i,i]);
        else if(origin) {selected=selected===i?null:i;render();persist();}
      };
      return b;
    }));
    if(focused!==undefined){
      const wanted=$('board').querySelector('[data-cell="'+focused+'"][data-act]')||$('board').querySelector('[data-act]');
      wanted?.focus({preventScroll:true});
    }
    const journal=$('log');
    if(!record.moves.length) {
      const item=document.createElement('li');item.className='emptylog';item.textContent=study?'残局起点 · 黑方先行':'初始棋面 · 等待黑方抽子';journal.replaceChildren(item);
    } else {
      journal.replaceChildren(...record.moves.map((m,i)=>{
        const li=document.createElement('li'),button=document.createElement('button');
        button.className='entry'+(i+1===cursor?' current':'');
        const tone=document.createElement('i');tone.className='token'+(frames[i].side===2?' light':'');
        const step=document.createElement('small');step.textContent=String(i+1).padStart(2,'0');
        const count=K.captures(m,s.n);
        button.append(step,tone,span(K.notation(m,s.n)),span(count?'吃 '+count+' 枚':'开局抽子'));
        button.setAttribute('aria-label','第 '+(i+1)+' 手 '+(frames[i].side===1?'黑方':'白方')+' '+K.notation(m,s.n));
        button.onclick=()=>go(i+1);li.append(button);return li;
      }));
      const e=journal.querySelector('.current');
      if(e) journal.scrollTop+=e.getBoundingClientRect().bottom-journal.getBoundingClientRect().bottom;
      else journal.scrollTop=0;
    }
    $('back').disabled=cursor===0;$('next').disabled=cursor===record.moves.length;
    $('progress').textContent=cursor+' / '+record.moves.length;
  }
  function span(text){const el=document.createElement('span');el.textContent=text;return el;}
  function modal(title,html) {
    stopTimer();
    $('dialogContent').innerHTML='<div class="dhead"><h2 id="dialogTitle"></h2><button aria-label="关闭">×</button></div>'+html;
    $('dialogTitle').textContent=title;$('dialog').setAttribute('aria-labelledby','dialogTitle');
    $('dialogContent').querySelector('.dhead button').onclick=()=> $('dialog').close();
    if(!$('dialog').open) $('dialog').showModal();
  }
  function launch(r) {if($('dialog').open) $('dialog').close();load(r);}
  function newGame() {
    modal('新对局','<p>你执黑先行，可与电脑或身边的棋手对局。开始后会替换自由对局的走谱。残局研习会保存在另一张棋盘中。</p><fieldset><legend>棋盘尺寸</legend>'+[4,6,8].map(n=>'<label><input type="radio" name="size" value="'+n+'" '+(record.size===n?'checked':'')+'>'+n+' × '+n+'</label>').join('')+'</fieldset><fieldset><legend>对手</legend><label><input type="radio" name="mode" value="ai">电脑</label><label><input type="radio" name="mode" value="local">同屏棋手</label></fieldset><div class="dactions"><button id="start" class="primary">开始对局</button></div>');
    document.querySelector('input[name=mode][value='+record.mode+']').checked=true;
    $('start').onclick=()=>launch(fresh(Number(document.querySelector('input[name=size]:checked').value),'opening',document.querySelector('input[name=mode]:checked').value));
  }
  function studyIntro() {
    const restart=record.base==='short-stop';
    modal('一跳，还是两跳？','<p>这是一盘 6 × 6 对局经过 22 手后留下的局面。黑棋 F1 向左有两个落点，选一个试走，观察白方的应手。</p><p class="muted">'+(restart?'重新开始会替换此残局的走谱。':'自由对局会保存在原来的手数，点「对局」可随时返回。')+'你执黑，白方由电脑应对。</p><div class="dactions"><button class="primary" id="openStudy">进入残局</button></div>');
    $('openStudy').onclick=()=>launch(fresh(6,'short-stop','ai'));
  }
  function switchBoard(id) {
    if(record.base===id) {
      if(id==='short-stop') studyIntro();
      else window.scrollTo({top:0,behavior:'smooth'});
      return;
    }
    const saved=sessions[id];
    if(saved) load(saved.record,saved.cursor,saved.selected,saved.replayOnly);
    else if(id==='short-stop') studyIntro();
    else load(fresh());
  }
  function analysis() {
    const positions=[frames[cursor]], trail=[], cache=new Map();
    function show(){
      const s=positions.at(-1), outcome=K.solveStudy(s,cache), who=x=>x===1?'黑方':'白方';
      modal('残局推演','<p id="analysisIntro"></p><div class="analysisRow"><div class="miniBoard" id="miniBoard" aria-label="当前推演棋面"></div><div><strong id="analysisResult"></strong><p class="muted" id="analysisPath"></p></div></div><p id="analysisHelp"></p><div id="analysisChoices"></div><div class="dactions"><button class="outline" id="analysisBack">← 退回一手</button><button class="outline" id="analysisExit">回到对局</button></div>');
      $('analysisIntro').textContent='从棋谱第 '+cursor+' 手的位置出发。选择任一走法，即可查看下一方的全部应手。';
      const board=$('miniBoard'),last=trail.at(-1);
      s.cells.forEach((v,i)=>{
        const c=span(v?'●':'·');
        c.className=['miniCell',v===2?'miniWhite':v===1?'miniBlack':'miniEmpty',last&&last[1]===i?'miniLast':''].filter(Boolean).join(' ');
        c.setAttribute('title',K.cellName(i,s.n)+' '+['空位','黑石','白石'][v]);
        board.append(c);
      });
      $('analysisResult').textContent=outcome.plies?who(outcome.winner)+'可强制取胜 · '+outcome.plies+' 手':who(outcome.winner)+'获胜';
      $('analysisPath').textContent=trail.length?trail.map(m=>K.notation(m,s.n)).join(' ／ '):'推演起点 · '+s.cells.filter(Boolean).length+' 枚棋子';
      $('analysisHelp').textContent=outcome.plies?who(s.side)+'可选的走法。剩余手数包含所选的这一步，按胜方尽快取胜、败方尽量延迟计算。':who(s.side)+'无合法跳法。退回一手可比较另一种走法。';
      for(const line of outcome.lines){
        const row=document.createElement('button');row.className='variation';
        row.append(span(K.notation(line.move,s.n)),span('吃 '+K.captures(line.move,s.n)+' 枚'),span(who(line.winner)+'胜 · '+line.plies+' 手 ›'));
        row.onclick=()=>{trail.push(line.move);positions.push(K.play(s,line.move));show();};$('analysisChoices').append(row);
      }
      $('analysisBack').disabled=!trail.length;
      $('analysisBack').onclick=()=>{trail.pop();positions.pop();show();};
      $('analysisExit').onclick=()=> $('dialog').close();
    }
    show();
  }
  function branch() {
    modal('从这里另走','<p>保留前 '+cursor+' 手并从此处继续。后面的 '+(record.moves.length-cursor)+' 手将从当前走谱移除，可先将棋谱保存为文件。</p><div class="dactions"><button id="yesBranch" class="primary">继续此局</button><button id="downloadBranch" class="outline">保存原谱</button></div>');
    $('yesBranch').onclick=()=>launch({...record,moves:record.moves.slice(0,cursor)});
    $('downloadBranch').onclick=download;
  }
  function rules() {
    modal('玩法','<p>Kōnane 是源自夏威夷的双人策略棋。目标是让对手无子可跳。</p><ul><li>黑方从角落或中央取一枚黑石。白方取走与该空位上下左右相邻的一枚白石。</li><li>轮到你时，选一枚己方棋子，水平或垂直跳过相邻的敌石，落在其后的空位。被跳过的敌石移出棋盘。</li><li>同一枚棋子可以沿原方向连续跳。点选近处或远处的落点，自行决定何时收手。</li><li>轮到一方时完全无法跳跃，另一方获胜。</li></ul><p class="muted">本作采用 GamesCrafters 的角落或中央抽子开局。</p>');
  }
  function download() {
    const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+'\n'],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='konane-'+record.size+'x'+record.size+'-'+record.moves.length+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function fileDialog() {
    modal('棋谱文件','<p>保存完整走谱，或打开先前保存的 JSON 文件逐手复盘。导入成功会替换当前棋局。</p><div class="dactions"><button class="primary" id="export">保存棋谱</button><button class="outline" id="import">打开棋谱</button></div><p id="fileError" role="alert" class="error"></p>');
    $('export').onclick=download;$('import').onclick=()=>{$('file').value='';$('file').click();};
  }
  $('file').onchange=async()=>{
    const f=$('file').files[0];if(!f) return;
    try {if(f.size>32768) throw Error('文件过大。');const r=JSON.parse(await f.text());K.read(r);$('dialog').close();load(r,0,null,true);}
    catch(e){$('fileError').textContent='导入失败。'+(e instanceof SyntaxError?'JSON 格式不正确。':e.message);}
  };
  $('newGame').onclick=newGame;$('navPlay').onclick=()=>switchBoard('opening');
  $('home').onclick=e=>{e.preventDefault();$('navPlay').click();};
  $('studyAnalysis').onclick=analysis;
  $('navRules').onclick=rules;$('navStudy').onclick=()=>switchBoard('short-stop');$('studyCard').onclick=()=>switchBoard(record.base==='short-stop'?'opening':'short-stop');
  $('back').onclick=()=>go(cursor-1);$('next').onclick=()=>go(cursor+1);$('records').onclick=fileDialog;
  $('dialog').addEventListener('close',schedule);
  $('dialog').addEventListener('click',e=>{if(e.target===$('dialog')) $('dialog').close();});
  try {
    const saved=JSON.parse(localStorage.getItem(stateKey));
    if(saved.sessions){
      for(const id of Object.keys(sessions)){
        const entry=saved.sessions[id];
        if(entry?.record.base===id) {
          try {K.read(entry.record);sessions[id]=entry;} catch {}
        }
      }
      const entry=sessions[saved.active]||sessions.opening;
      load(entry.record,entry.cursor,entry.selected,entry.replayOnly);
    } else load(saved.record,saved.cursor);
  } catch {load(fresh());}
})();
