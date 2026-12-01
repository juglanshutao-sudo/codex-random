(() => {
  'use strict';
  const G=window.Orpheum, $=id=>document.getElementById(id);
  const storeKey='orpheum.show.v1', roman=['I','II','III'], cn=['一','二','三'];
  let state=G.start(), storageWarning='';
  try {
    const saved=localStorage.getItem(storeKey);
    if(saved) state=G.restore(JSON.parse(saved));
  } catch {storageWarning='上次记录无法读取；已打开首场。';}
  const pad=n=>String(n).padStart(2,'0');
  const fmtActions=commands=>commands.length?commands.map(x=>G.names[x]).join('、'):'两位场务待命';
  function save(){
    try{localStorage.setItem(storeKey,JSON.stringify(G.pack(state)));storageWarning='';}
    catch{storageWarning='浏览器未能保存；可在场次菜单下载提示本。';}
  }
  function announce(text){$('announce').textContent=text;}
  function showPane(name){
    $('layout').dataset.pane=name;
    document.querySelectorAll('.mobile-tabs button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pane===name)));
  }
  document.querySelectorAll('.mobile-tabs button').forEach(b=>b.onclick=()=>showPane(b.dataset.pane));
  function scene(s){
    const p=s.board, zone=i=>[24,50,75][i];
    $('scene').querySelector('.player').style.left=(zone(p.a)-4)+'%';
    $('scene').querySelector('.prop').style.left=(zone(p.c)+5)+'%';
    $('scene').style.setProperty('--light',zone(p.l)+'%');
    $('scene').classList.toggle('sailor',p.r===1);
    $('scene').querySelector('.player').src=s.player==='yu'?'assets/yu.png':'assets/actor.png';
    $('scene').setAttribute('aria-label','渡口布景。'+G.cast[s.player].name+'在'+G.zones[p.a]+'，椅在'+G.zones[p.c]+'，灯照'+G.zones[p.l]);
    $('stage-zones').innerHTML=G.zones.map((z,i)=>{
      const things=[p.a===i?G.cast[s.player].name:'',p.c===i?'椅':'',p.l===i?'灯':''].filter(Boolean);
      return '<div><b>'+z+'</b><small>'+(things.join(' · ')||'空')+'</small></div>';
    }).join('');
  }
  function render(){
    const s=state, cursor=Math.min(s.end?s.i-1:s.i,17), act=Math.floor(cursor/6), beat=s.sheet[cursor], count=cursor%6;
    $('select-cast').textContent=G.cast[s.player].name+' · 选角';
    $('ticket-no').textContent='№ '+pad(s.seed);
    $('act-id').textContent='ACT '+roman[act]+' / 第'+cn[act]+'幕';
    $('act-title').textContent=G.acts[act];
    $('pips').innerHTML=Array.from({length:6},(_,i)=>'<i class="'+(i<count||s.end?'past':i===count?'current':'')+'"></i>').join('');
    $('pips').setAttribute('aria-label','本幕第'+(count+1)+'拍，共六拍');
    scene(s);
    const last=s.log.at(-1);
    $('speech-label').textContent=last?'ON STAGE / 刚才台上':'PROMPT BOOK / 开场旁白';
    $('line').textContent=last?'“'+last.line+'”':'“渡船早就停了。可你听，河心还有人在检票。”';
    $('stage-note').textContent=last?(last.ok?'准点。':'漏项：'+last.missing.join('、')+'。')+'后台：'+fmtActions(last.actions)+'。':'后台来电：'+G.cast[s.player].name+'接替主演，先从'+G.roles[G.cast[s.player].role]+'演起。';
    $('playing').hidden=!!s.end;$('ending').hidden=!s.end;
    $('beatno').textContent=pad(count+1)+' / 06';
    $('cue-title').textContent=beat.title+(beat.reveal?' ◆':'');
    const items=G.items(beat.q,s.board);
    $('needs').innerHTML=items.map(x=>'<span class="tag '+(x.ok?'':'missing')+'">'+(x.ok?'✓ ':'○ ')+x.text+'</span>').join('');
    $('remaining').textContent='本拍可用 '+s.used.filter(x=>!x).length+' / 2 人';
    $('book-status').textContent=G.roles[s.board.r]+' · 存词 '+s.board.b+'/'+G.cast[s.player].cap+' · '+(s.used[0]?'已行动':'待命');
    $('set-status').textContent=s.used[1]?'已行动':'待命';
    document.querySelectorAll('[data-cmd]').forEach(b=>{
      const cmd=b.dataset.cmd, why=G.denied(s,cmd);
      b.disabled=!!why;b.title=why||G.names[cmd];
      b.setAttribute('aria-label',G.names[cmd]+(why?'，'+why:''));
    });
    $('extra-note').textContent=s.spent?'本幕已用':'每幕一次，重新启用两人';
    $('undo').disabled=!s.pending.length||!!s.end;
    const missed=items.filter(x=>!x.ok);
    let status=missed.length?'现在叫场会漏 '+missed.length+' 项。':'本拍已就绪，可先预置下一拍。';
    $('call-state').textContent=(beat.reveal?'◆ 揭示 · ':'')+(missed.length?'漏 '+missed.length+' 项':'已就绪');
    if(beat.reveal)status='◆ 关键揭示。'+status;
    if(s.edge!==null)status+=' '+G.zones[s.edge]+'—'+G.zones[s.edge+1]+' 已占用。';
    $('verdict').textContent=storageWarning||status;
    const next=s.end?[]:s.sheet.slice(s.i+1,s.i+4);
    $('preview').innerHTML=next.map((e,j)=>{
      const n=s.i+1+j;return '<div class="preview-item"><span>'+roman[Math.floor(n/6)]+'·'+(n%6+1)+'</span><b>'+e.title+(e.reveal?' ◆':'')+'</b><small>'+G.items(e.q,s.board).map(x=>x.text).join(' / ')+'</small></div>';
    }).join('')||'<p class="fine">'+(s.end?'舞台已收灯。':'本拍是最后一道提示。')+'</p>';
    $('clear-stat').textContent=s.good+' / '+s.i;$('reveal-stat').textContent=s.found+' / 3';
    if(s.end){
      const rescue=s.log.filter(x=>x.actions.includes('extra')).length;
      const title=s.end==='loss'?'雾吞了末班船':s.found===3?'河对岸，灯亮了':'一张留白的船票';
      const review=s.end==='loss'?'两次关键揭示沉进了河底。前排有人还在等那句解释，幕布先落了。':
        s.found===3?'三张票根拼成一个名字。那把旧椅子成了全场最后一个谢幕的人。':'还有一句话留在雾里。散场时，有人把自己的票根搁在了那把椅子上。';
      $('ending').innerHTML='<span class="kicker">CURTAIN CALL / '+(s.end==='win'?'演出成功':s.i===18?'终场失利':'提前落幕')+'</span><h2>'+title+'</h2><p>'+review+'</p><p class="fine">剧评手记：'+(rescue?'替角在 '+rescue+' 处续了即兴。观众记住的是她说的盐。':'没有加戏，渡口的钟一直走在原拍上。')+'</p><button class="barbtn" id="watch">逐拍重放</button> <button class="barbtn" id="again">另开一场</button>';
      $('watch').onclick=replay;$('again').onclick=archive;
    }
  }
  function commit(command){
    if(G.denied(state,command))return;
    state=G.step(state,command);save();render();
    announce(command==='go'?(state.end?'已落幕。':'已叫场。')+state.log.at(-1).line:G.names[command]+'，'+$('verdict').textContent);
    if(document.activeElement?.disabled && !state.end)$('controls').focus({preventScroll:true});
    if(state.end){showPane('desk');$('watch').focus({preventScroll:true});}
  }
  document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>commit(b.dataset.cmd));
  $('undo').onclick=()=>{if(!state.pending.length)return;const pack=G.pack(state);pack.actions.pop();state=G.restore(pack);save();render();announce('已撤回上一条指令。');};
  function open(html){
    $('dialog-body').innerHTML=html;
    if(!$('dialog').open)$('dialog').showModal();
    $('dialog').scrollTop=0;
  }
  $('close').onclick=()=>$('dialog').close();
  $('dialog').addEventListener('click',e=>{if(e.target===$('dialog')){const r=$('dialog').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('dialog').close();}});
  function rehearsal(){
    let t=G.start(), index=0;
    const steps=[
      ['book','温词','当前「借火」只要求替角在左岸，她已就位。第二拍会消耗一份台词，现在可以先把储备填满。'],
      ['cr','搬椅向右','把椅子从左岸搬到台口，为第四拍预置。阿岑走过的路段本拍不能再走人。'],
      ['go','叫场执行','两位场务均已行动。叫 GO 让台上的黎禾说出本句，下一拍两人恢复待命。']
    ];
    function frame(){
      const q=steps[index];
      open('<h2>一拍排练</h2><p>'+(q?q[2]:'第一拍已准点完成。你为以后留下了两份台词，以及一把已经在台口的椅子。')+'</p><p class="fine">练习席 · 存词 '+t.board.b+'/2 · 椅在'+G.zones[t.board.c]+' · 本拍可用 '+t.used.filter(x=>!x).length+' 人</p><div class="dialog-actions"><button id="teach-next">'+(q?q[1]:'返回正式演出')+'</button></div>');
      $('teach-next').onclick=()=>{if(!q){$('dialog').close();return;}t=G.step(t,q[0]);index++;frame();if($('dialog').open)$('teach-next').focus();};
    }
    frame();
  }
  function help(){
    open('<h2>排练手册</h2><p>演完三幕十八拍，至少保住两幕末尾的 ◆ 揭示。第二次丢揭示时会落幕。普通漏项仍可继续。</p><div class="dialog-actions"><button id="teach">试排第一拍 →</button></div><ol><li>当前提示列出本拍要求。✓ 表示就绪，○ 表示缺项。读「待命后三拍」的提示，提前把人和椅送到位。</li><li>阿乔每拍能让当晚替角移一站、温一份词或翻外套换角。阿岑每拍搬椅一站或把灯打到任一站。人和椅不能在同一拍走同一路段。</li><li>黎禾最多存两份词。余汀只存一份，但每次换角都会补满。「台词×1」会在叫场时消耗一份。台口无椅的提示要求把椅搬到任一岸。</li><li>每幕可即兴续拍一次，释放人员和路段，下一句会回应该即兴。GO 会结算整拍，已叫场的拍不能撤回。</li></ol><p class="fine">键盘：Tab 选控件，Enter 或空格操作，G 叫场。Esc 关闭手册。操作后自动保存在此浏览器。</p>');
    $('teach').onclick=rehearsal;
  }
  $('help').onclick=help;
  function begin(seed,cast){
    state=G.start(seed,cast);showPane('desk');save();render();$('dialog').close();announce('已打开第 '+seed+' 场。');
  }
  function archive(focusCast=false){
    const choices=Array.from({length:6},(_,i)=>'<option value="'+(i+1)+'" '+(state.seed===i+1?'selected':'')+'>№ '+pad(i+1)+' · '+G.variants[i%3]+' · '+(i<3?'左岸开场':'右岸开场')+'</option>').join('');
    const cards=Object.entries(G.cast).map(([id,actor])=>'<label class="cast-card"><input type="radio" name="cast" value="'+id+'" '+(state.player===id?'checked':'')+'><span><b>'+actor.name+(id==='li'?' · 默认':'')+'</b><small>'+actor.notes+'</small></span></label>').join('');
    open('<h2>场次与存档</h2><p>六个场号，三份剧本变体，各有左右岸两种走位。同场号、替角和指令可还原整场。</p><label class="mode-choice">提示本 <select id="seed">'+choices+'</select></label><fieldset class="cast-list"><legend>当晚替角</legend>'+cards+'</fieldset><div class="dialog-actions"><button id="new">以所选替角开演</button><button id="download">下载当前提示本</button><button id="upload">载入提示本</button><input id="file" type="file" accept=".json,application/json" hidden></div><p id="archive-status" role="status" class="fine">'+(storageWarning||'每条指令会自动保存。下载提示本可在其他浏览器接演。')+'</p>');
    if(focusCast===true)document.querySelector('input[name=cast]:checked').focus();
    $('new').onclick=()=>{
      const seed=Number($('seed').value), cast=document.querySelector('input[name=cast]:checked').value;
      if(!state.actions.length){begin(seed,cast);return;}
      open('<h2>由'+G.cast[cast].name+'开演第 '+pad(seed)+' 场？</h2><p>当前进度将由新场次接替。需要留底可先回到菜单下载提示本。</p><div class="dialog-actions"><button id="yes">重新开演</button><button id="back">返回场次</button></div>');
      $('yes').onclick=()=>begin(seed,cast);$('back').onclick=archive;$('back').focus();
    };
    $('download').onclick=()=>{
      const a=document.createElement('a'), blob=new Blob([JSON.stringify(G.pack(state),null,2)+'\n'],{type:'application/json'}), url=URL.createObjectURL(blob);
      a.href=url;a.download='orpheum-'+pad(state.seed)+'.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
    };
    $('upload').onclick=()=>$('file').click();
    $('file').onchange=async e=>{
      const f=e.target.files[0];if(!f)return;
      try{
        if(f.size>16000)throw Error('文件过大');
        const s=G.restore(JSON.parse(await f.text()));
        open('<h2>接演第 '+pad(s.seed)+' 场？</h2><p>替角：'+G.cast[s.player].name+'。已核对 '+s.actions.length+' 条指令、'+s.i+' 拍记录。这份提示本将接替当前进度。</p><div class="dialog-actions"><button id="load">接演此记录</button><button id="back">返回</button></div>');
        $('load').onclick=()=>{state=s;save();render();$('dialog').close();announce('提示本已载入。');};$('back').onclick=archive;$('back').focus();
      }catch{$('archive-status').textContent='提示本无效。请选择本游戏下载的 JSON 文件。';}
    };
  }
  $('archive').onclick=()=>archive();
  $('select-cast').onclick=()=>archive(true);
  function logItem(x){
    return '<div class="logitem"><b>'+roman[Math.floor(x.i/6)]+'·'+(x.i%6+1)+' '+x.title+' / '+(x.ok?'准点':'漏项')+'</b><p>“'+x.line+'”</p><small>后台：'+fmtActions(x.actions)+(x.missing.length?'。缺 '+x.missing.join('、'):'')+'</small></div>';
  }
  function history(){
    open('<h2>演出日志</h2>'+(state.log.length?'<div class="dialog-actions"><button id="replay">逐拍重放</button></div>'+state.log.map(logItem).join(''):'<p>第一声 GO 之后，台词和后台指令会记在这里。</p>'));
    if($('replay'))$('replay').onclick=replay;
  }
  $('history').onclick=history;
  function replay(){
    const beats=state.actions.reduce((all,x)=>{all.at(-1).push(x);if(x==='go')all.push([]);return all;},[[]]).filter(x=>x.at(-1)==='go');
    let cursor=0;
    function frame(){
      const s=G.restore({...G.pack(state),actions:beats.slice(0,cursor).flat()});
      open('<h2>重放提示本 · № '+pad(s.seed)+'</h2><p class="fine">第 '+cursor+' / '+beats.length+' 拍 · '+G.cast[s.player].name+'在'+G.zones[s.board.a]+' · 椅在'+G.zones[s.board.c]+' · 灯在'+G.zones[s.board.l]+' · 存词 '+s.board.b+'</p>'+(cursor?logItem(s.log.at(-1)):'<p>两位场务各就各位，幕将启。</p>')+'<div class="replaybar"><button id="prev" '+(!cursor?'disabled':'')+'>← 前一拍</button><button id="next" '+(cursor===beats.length?'disabled':'')+'>后一拍 →</button><button id="return-log">看全部日志</button></div>');
      $('prev').onclick=()=>{cursor--;frame();($('prev').disabled?$('next'):$('prev')).focus();};
      $('next').onclick=()=>{cursor++;frame();($('next').disabled?$('prev'):$('next')).focus();};$('return-log').onclick=history;
    }frame();
  }
  document.addEventListener('keydown',e=>{
    if(!e.repeat&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!$('dialog').open && e.key.toLowerCase()==='g' && !state.end){
      e.preventDefault();commit('go');
    }
  });
  render();
})();
