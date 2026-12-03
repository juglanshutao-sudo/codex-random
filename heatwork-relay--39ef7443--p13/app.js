(() => {
  'use strict';
  const E = Heatwork, levels = HeatworkLevels, ware = Pottery.pots;
  const $ = id => document.getElementById(id);
  const pad = n => String(n).padStart(2,'0');
  const order = id => ware[id.charCodeAt(0)-65];
  const art = id => '<canvas data-piece="'+id+'" aria-hidden="true"></canvas>';
  const key = 'heatwork-relay.v1';
  let shelf = { active:levels[0].id, books:{}, best:{} };
  let storageNote = '';
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const saved = JSON.parse(raw);
      if (levels.some(l=>l.id===saved.active)) shelf.active=saved.active;
      for (const level of levels) {
        for (const prop of ['books','best']) {
          const series = saved[prop]?.[level.id];
          if (!Array.isArray(series)) continue;
          try {
            const end=E.replay(level,series);
            if (prop==='books' || end.status==='won') shelf[prop][level.id]=series;
          } catch { storageNote='已跳过一条无效存档。'; }
        }
      }
    }
  } catch { storageNote='本地存档暂不可读，可用回放码保存。'; }
  let level = levels.find(l=>l.id===shelf.active);
  let moves=shelf.books[level.id] || [];
  let state=E.replay(level,moves);
  let pending=null, displayIndex=0;
  const opt = new Map(levels.map(l=>[l.id,E.solve(l,E.start(l)).moves.length]));
  const bookName = l => pad(levels.indexOf(l)+1)+' · '+l.title;
  $('book').innerHTML=levels.map(l=>'<option value="'+l.id+'">'+bookName(l)+'</option>').join('');
  const say = message => { $('message').textContent=message; };
  function save(){
    shelf.active=level.id;
    shelf.books[level.id]=moves;
    if (state.status==='won' && (!shelf.best[level.id] || moves.length<shelf.best[level.id].length)) shelf.best[level.id]=moves.slice();
    try { localStorage.setItem(key,JSON.stringify(shelf)); }
    catch { storageNote='浏览器未写入存档，可从「回放 / 记录」保存回放码。'; }
  }
  function paint(){
    document.querySelectorAll('canvas[data-piece]').forEach(c => Pottery.draw(c,c.dataset.piece));
  }
  function loss(s) {
    if (s.reason.type==='late') return '到期未交：'+s.reason.ids.map(id=>order(id).short).join('、')+'（第 '+s.beat+' 拍）';
    return s.reason.ids.map(id=>{
      const p=s.racks.find(item=>item?.id===id);
      return order(id).short+' '+p.heat+' 点超过上限 '+E.ruleFor(level,id)[1];
    }).join('；');
  }
  function render(){
    const lIndex=levels.indexOf(level), predicted=pending?E.preview(level,state,pending):null;
    const shown=predicted || state;
    const dueNow=predicted ? level.rules.map((r,i)=>({ id:E.idFor(i), due:r[2] }))
      .filter(row=>row.due===predicted.beat && !state.ledger.some(p=>p.id===row.id))
      .map(row=>row.id) : [];
    $('book').value=level.id;
    $('brief').textContent=level.brief;
    $('beat').innerHTML=pad(state.beat)+'<span> / '+pad(Math.max(...level.rules.map(r=>r[2])))+'</span>';
    $('paid').innerHTML=pad(state.ledger.length)+'<span> / '+pad(level.rules.length)+'</span>';
    $('phase').textContent=predicted?'第 '+predicted.beat+' 拍 · 预演':state.status==='play'?'换位前 · 当前点数':'结算 · 最终点数';
    $('zones').innerHTML=shown.racks.map((p,i)=>{
      const rule=p?E.ruleFor(level,p.id):null;
      const quality=p?(p.heat>rule[1]?'超窗':p.heat>=rule[0]?'入窗':'未足'):'';
      return '<div class="zone"><div class="zone-head"><span>架 '+['I','II','III'][i]+'</span><b>+'+(3-i)+'</b></div>'+
        (p?art(p.id)+'<div class="piece-name">'+order(p.id).short+'</div><div class="readout"><strong>'+pad(p.heat)+'</strong> 点 · '+quality+'<br>窗口 '+rule[0]+'–'+rule[1]+'</div>':
          '<div class="empty-pot">—</div><div class="piece-name">空架</div><div class="readout">等待补位</div>')+'</div>';
    }).join('');
    for (const k of ['L','R']){
      $('swap'+k).disabled=state.status!=='play';
      $('swap'+k).setAttribute('aria-pressed',String(pending===k));
    }
    $('slip').textContent='Nº '+pad(lIndex+1);
    $('orders').innerHTML=level.rules.map((r,i)=>{
      const id=E.idFor(i), delivered=state.ledger.find(x=>x.id===id);
      return '<div class="order'+(delivered?' done':'')+'">'+art(id)+'<div><strong>'+order(id).name+'</strong><small>'+
        (delivered?'第 '+delivered.beat+' 拍交付 · '+delivered.heat+' 点':'窗口 '+r[0]+'–'+r[1]+' 点')+'</small></div><span class="due">'+
        (delivered?'✓ 已交':pad(r[2]))+'</span></div>';
    }).join('');
    $('target').textContent='最短 '+opt.get(level.id)+' 拍'+(shelf.best[level.id]?'  ·  个人最佳 '+shelf.best[level.id].length+' 拍':'');
    $('queue').innerHTML=level.rules.slice(state.front).map((r,i)=>{
      const id=E.idFor(i+state.front);
      return '<span class="queue-chip">'+art(id)+(i+1)+'. '+order(id).short+'</span>';
    }).join('') || (state.front===3?'本册三件已全部上架。':'候补已全部入场。');
    let html;
    if (state.status==='won'){
      html='<strong>本班齐单</strong><span>'+state.beat+' 拍完成 · 最短 '+opt.get(level.id)+' 拍</span>'+
        (lIndex<levels.length-1?'<button class="primary" id="next">下一册 →</button>':'<span>终册完成</span>')+
        '<button id="see-ledger">查看交单记录</button>';
    }else if(state.status==='lost'){
      html='<strong>本班失约</strong><span>'+loss(state)+'</span><button class="primary" id="retry">撤销末拍</button><button id="inspect-loss">回看分岔</button>';
    }else if(!predicted){
      html='<span class="step">第一步</span><span>选一对相邻器架，预演换位后的点数。</span>';
    }else if(predicted.burnt.length){
      html='<span class="step">超窗预警</span><span>'+predicted.burnt.map(id=>order(id).short).join('、')+' 将超窗。可改换另一对。</span><button data-sale="-" id="confirm">照此结算</button>';
    }else{
      html='<span class="step">第二步</span><span>'+(predicted.ready.length?'交一件，或暂缓。':'尚无可交件，暂缓进入下一拍。')+'</span>'+
        predicted.ready.map(id=>'<button class="primary" data-sale="'+id+'">交'+order(id).short+(dueNow.includes(id)?' · 本拍截止':'')+'</button>').join('')+
        '<button data-sale="-" id="confirm">暂缓交单</button>';
    }
    if(dueNow.length) {
      html='<div class="due-note">本拍截止 · '+dueNow.map(id=>order(id).short).join('、')+'</div>'+html;
    }
    $('decision').innerHTML=html;
    $('undo').disabled=!moves.length&&!pending;
    $('hint').disabled=state.status!=='play';
    $('reset').disabled=!moves.length&&!pending;
    paint();
  }
  function choose(swap){
    if(state.status!=='play')return;
    pending=swap;
    render();
    say('');
  }
  function commit(sale){
    if (!pending)return;
    const move=pending+sale;
    state=E.step(level,state,move);
    moves=[...moves,move];pending=null;
    save();render();
    say('第 '+state.beat+' 拍已结算。'+(sale==='-'?'':'已交'+order(sale).short+'。')+storageNote);
    (state.status==='play'?$('swapL'):$('decision').querySelector('button'))?.focus({preventScroll:true});
  }
  function change(l){
    level=l;moves=shelf.books[level.id]||[];state=E.replay(level,moves);
    pending=null;save();render();say(storageNote);
  }
  function undo(){
    if(pending){pending=null;render();say('已取消预演。');return;}
    if(!moves.length)return;
    moves=moves.slice(0,-1);state=E.replay(level,moves);save();render();say('已撤销末拍。'+storageNote);
  }
  function hint(){
    if(state.status!=='play')return;
    const p=E.solve(level,state);
    if(p.moves===null){
      const trace=E.diagnose(level,moves);
      say('从当前局面已无完整交付路径。第 '+trace.beat+' 拍仍有可行替代。 ');
      const button=document.createElement('button');
      button.textContent='回看分岔';
      button.onclick=()=>showFork(trace);
      $('message').append(button);
      return;
    }
    const [s,d]=p.moves[0];
    say('最短余程 '+p.moves.length+' 拍。下一拍换'+(s==='L'?'左':'右')+'两架，'+(d==='-'?'暂缓交单':'交'+order(d).short)+'。');
  }
  function modal(title, body){
    $('dialog-title').textContent=title;
    $('dialog-body').innerHTML=body;
    if(!$('modal').open)$('modal').showModal();
  }
  function describeMove(move){
    return '换'+(move[0]==='L'?'左':'右')+'两架，'+(move[1]==='-'?'暂缓交单':'交'+order(move[1]).short);
  }
  function handoff(before,after){
    const additions=after.racks.flatMap((item,i)=>{
      if(!item || item.id.charCodeAt(0)-65<before.front)return [];
      return [order(item.id).short+'以 0 点补入架 '+['I','II','III'][i]];
    });
    if(additions.length)return additions.join('、')+'。';
    if(before.front<level.rules.length)return '队首'+order(E.idFor(before.front)).short+'仍在候补。';
    return '队列已空。';
  }
  function showFork(trace){
    if(!trace)return;
    const before=E.replay(level,trace.prefix);
    const actual=E.step(level,before,trace.actual);
    const alternate=E.step(level,before,trace.alternate);
    modal('第 '+trace.beat+' 拍的分岔',
      '<p>这是本次记录中，最后一次仍能选择完整交付路线的时刻。</p>'+
      '<div class="fork-cards"><section><h3>实际走法</h3><strong>'+describeMove(trace.actual)+'</strong><p>'+handoff(before,actual)+'</p><p>'+
      (actual.status==='lost'?loss(actual):'从拍末起，所有后续分支均无法交齐。')+'</p></section>'+
      '<section><h3>可行替代</h3><strong>'+describeMove(trace.alternate)+'</strong><p>'+handoff(before,alternate)+'</p><p>这条路径在第 '+trace.witness.length+' 拍交齐。</p></section></div>'+
      '<h3>试读替代路径</h3><div class="record-state" id="fork-frame" aria-live="polite"></div>'+
      '<div class="row"><button id="fork-prev">← 前一拍</button><button id="fork-next" class="primary">后一拍 →</button></div>'+
      '<p class="fork-note">试读保留当前局面。回到原局，撤销 '+(moves.length-trace.prefix.length)+' 拍可亲自改选。</p>');
    let index=trace.beat;
    function update(){
      const s=E.replay(level,trace.witness.slice(0,index));
      const step=index===trace.prefix.length?'分岔前':describeMove(trace.witness[index-1]);
      $('fork-frame').innerHTML='<strong>第 '+pad(index)+' / '+pad(trace.witness.length)+' 拍</strong><span>'+step+'</span><span>'+
        s.racks.map(item=>item?order(item.id).short+' '+item.heat:'空架').join(' ｜ ')+'</span><span>'+
        '已交 '+s.ledger.length+' / '+level.rules.length+(s.status==='won'?' · 本班齐单':'')+'</span>';
      $('fork-prev').disabled=index===trace.prefix.length;
      $('fork-next').disabled=index===trace.witness.length;
    }
    $('fork-prev').onclick=()=>{index--;update();};
    $('fork-next').onclick=()=>{index++;update();};
    update();
  }
  function showRecord(){
    displayIndex=moves.length;
    modal('回放与交单记录',
      '<p>逐拍查看已落定的动作。载入回放码后，可从该局面继续。</p>'+
      '<div class="record-state" id="frame" aria-live="polite"></div><div class="row"><button id="back">← 前一拍</button><button id="forward">后一拍 →</button></div>'+
      '<h3>交单账</h3><p class="ledger-list" id="ledger"></p><h3><label for="code">回放码</label></h3>'+
      '<textarea id="code" rows="2" maxlength="128" spellcheck="false"></textarea><div class="row"><button id="load" class="primary">载入回放码</button><button id="select-code">选中回放码</button></div><p id="code-error" class="error" role="status"></p>');
    $('code').value=E.encode(level,moves);
    frame();
    $('back').onclick=()=>{displayIndex--;frame();};
    $('forward').onclick=()=>{displayIndex++;frame();};
    $('select-code').onclick=()=>{$('code').focus();$('code').select();};
    $('load').onclick=()=>{
      try{
        const imported=E.decode(levels,$('code').value);
        level=imported.level;moves=imported.moves;state=imported.state;pending=null;save();render();
        $('modal').close();say('已载入「'+level.title+'」第 '+state.beat+' 拍。'+storageNote);
      }catch(e){$('code-error').textContent=e.message;}
    };
  }
  function frame(){
    const s=E.replay(level,moves.slice(0,displayIndex));
    const m=moves[displayIndex-1];
    const desc=m?'换'+(m[0]==='L'?'左':'右')+'两架 · '+(m[1]==='-'?'暂缓':'交'+order(m[1]).short):'初始排架';
    $('frame').innerHTML='<strong>第 '+pad(displayIndex)+' / '+pad(moves.length)+' 拍</strong><span>'+desc+'</span><span>'+
      s.racks.map(p=>p?order(p.id).short+' '+p.heat:'空架').join(' ｜ ')+'</span>'+
      (s.status==='lost'?'<span>'+loss(s)+'</span>':s.status==='won'?'<span>本班齐单</span>':'');
    $('ledger').textContent=s.ledger.map(row=>'第 '+row.beat+' 拍 · '+order(row.id).short+' '+row.heat+' 点（架 '+['I','II','III'][row.zone]+'）').join(' / ') || '本拍尚无交单。';
    $('back').disabled=displayIndex===0;$('forward').disabled=displayIndex===moves.length;
  }
  $('swapL').onclick=()=>choose('L');$('swapR').onclick=()=>choose('R');
  $('decision').onclick=e=>{
    const b=e.target.closest('button');if(!b)return;
    if(b.dataset.sale)commit(b.dataset.sale);
    else if(b.id==='retry')undo();
    else if(b.id==='inspect-loss')showFork(E.diagnose(level,moves));
    else if(b.id==='next')change(levels[levels.indexOf(level)+1]);
    else if(b.id==='see-ledger')showRecord();
  };
  $('undo').onclick=undo;$('hint').onclick=hint;$('record').onclick=showRecord;
  $('book').onchange=e=>change(levels.find(l=>l.id===e.target.value));
  $('reset').onclick=()=>{
    modal('重新开局','<p>清空本册当前动作，个人最佳会保留。</p><div class="row"><button id="do-reset" class="primary">重开本册</button><button id="cancel-reset">保留当前局面</button></div>');
    $('do-reset').onclick=()=>{moves=[];state=E.start(level);pending=null;save();render();$('modal').close();say('已重新开局。'+storageNote);};
    $('cancel-reset').onclick=()=>$('modal').close();
  };
  $('help').onclick=()=>modal('玩法说明',
    '<p>在交期内交齐本册陶件。每一拍都必须交换一对相邻器架。</p><ol><li>先选左两架或右两架预演。交换后，三格陶件同时加 3、2、1 点。</li><li>任一陶件超过窗口上限，本班当即失约。点数落在闭区间内的器件可以交单，每拍限交一件，也可暂缓。</li><li>队首陶件从左至右填补空格，以 0 点入场。截止拍仍可交，拍末到期未交则失约。</li></ol><p>预演可反复更换。数字键 1 / 2 选架，Tab 与 Enter 操作按钮，Esc 取消预演，Z 撤销，H 显示最短路径的下一步。完成的动作自动保存在当前浏览器。</p>');
  $('close').onclick=()=>$('modal').close();
  document.addEventListener('keydown',e=>{
    if(e.altKey||e.metaKey||e.ctrlKey||e.repeat||$('modal').open||['SELECT','TEXTAREA','INPUT'].includes(e.target.tagName))return;
    const k=e.key.toLowerCase();
    if(k==='1'||k==='2')choose(k==='1'?'L':'R');
    else if(k==='z')undo();else if(k==='h')hint();
    else if(k==='escape'&&pending){pending=null;render();say('已取消预演。');}
    else return;
    e.preventDefault();
  });
  window.addEventListener('resize',paint);
  render();say(storageNote);
})();
