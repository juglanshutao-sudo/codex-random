(() => {
  'use strict';
  const E=window.Twist, $=id=>document.getElementById(id);
  const KEY='twist-domino.match.v1';
  const pair=p=>p[0]+' / '+p[1];
  const tag=n=>String(n).padStart(2,'0');
  const name=i=>i===0?'You':'Spindle';
  let live, selected, rev=false, swap=false, side=0, cursor=null, timer=null;
  let returnDraftFocus=false;
  let storageOK=true, starter='Sea glass', restoreMessage='';
  try {
    const raw=localStorage.getItem(KEY);
    if(raw) live=E.restore(JSON.parse(raw));
  } catch {restoreMessage='Saved match unavailable. A fresh match is open.';}
  live??=E.start(starter);
  const playing=()=>cursor===null;
  const boardState=()=>playing()?live:E.restore(E.record(live),cursor);
  const announce=message=>{$('announce').textContent=message;};
  function save() {
    try {localStorage.setItem(KEY,JSON.stringify(E.record(live)));storageOK=true;}
    catch {storageOK=false;}
  }
  function freshSelection(){
    selected=live.rack[0]?.id;
    rev=false;swap=false;
  }
  function pipEnd(p) {
    return '<span class="pip-end">'+p.map(n=>'<i class="pip n'+n+'"></i>').join('')+'</span>';
  }
  function drawRack(s, interactive) {
    const focus=document.activeElement?.dataset?.tile;
    $('rack').replaceChildren();
    for(const tile of s.rack) {
      const active=tile.id===selected && interactive;
      const orient={id:tile.id,rev:active&&rev,swap:active&&swap};
      const m=E.preview(s,orient), button=document.createElement('button');
      button.className='tile';button.dataset.tile=String(tile.id);button.disabled=!interactive;
      button.setAttribute('aria-pressed',String(active));
      button.setAttribute('aria-label','Ribbon '+tile.id+', incoming '+pair(m.left)+', outgoing '+pair(m.right)+', '+m.gain+' points');
      button.innerHTML='<span class="tile-top"><span class="tile-id">T'+tag(tile.id)+'</span><span class="tile-fit">+'+m.gain+' pts</span></span><span class="pip-board" aria-hidden="true">'+pipEnd(m.left)+pipEnd(m.right)+'</span>';
      button.onclick=()=>{selected=tile.id;rev=false;swap=false;side=0;render();};
      $('rack').append(button);
    }
    if(focus&&interactive) $('rack').querySelector('[data-tile="'+focus+'"]')?.focus({preventScroll:true});
  }
  function showComparison(pairs,note,gain) {
    $('compare').innerHTML=pairs.map(([label,p])=>'<div><small>'+label+'</small><span class="pair">'+pair(p)+'</span></div>').join('');
    $('join-note').textContent=note;
    $('gain').textContent=gain;
  }
  function render() {
    const s=boardState(), human=s.turn===0, over=s.taken.length===E.LENGTH*2;
    const interactive=playing()&&human&&!over;
    const phase=Math.min(3,Math.floor(s.taken.length/E.PACK)+1);
    $('board-title').textContent=side===0?'Your circuit':'Spindle’s circuit';
    document.querySelector('.minor').innerHTML='<i></i>'+(playing()?'LIVE TABLE':'MATCH REPLAY');
    $('art').innerHTML=window.renderBand(s,side);
    $('board-you').setAttribute('aria-pressed',String(side===0));
    $('board-rival').setAttribute('aria-pressed',String(side===1));
    $('progress').textContent=s.players[side].track.length+' / '+E.LENGTH+' ribbons';
    $('score-you').textContent=tag(s.players[0].score);
    $('score-rival').textContent=tag(s.players[1].score);
    $('packet').textContent=playing()?'Packet '+tag(phase)+' / 03':'Move '+cursor+' / '+live.taken.length;
    $('seed-display').textContent='Seed · '+s.seed;
    $('save-status').textContent=storageOK?'Saved on this device':'Storage unavailable · export replay to keep it';
    $('draft-title').textContent=playing()?(over?'Match complete':human?'Draft a ribbon':'Spindle is drafting…'):'Replay the duel';
    $('draft-help').textContent=playing()?(over?'Both circuits have reached the crossed seam.':human?'Match the two incoming pips to your open end.':'Your opponent is searching the remaining ribbons in this packet.'):'Step through each pick to see how the circuits and scores changed.';
    drawRack(s,interactive);
    if(over) {
      const [a,b]=s.players;
      $('rack').innerHTML='<div class="done"><strong>'+(a.score>b.score?'You win.':a.score<b.score?'Spindle wins.':'A tied circuit.')+'</strong>'+a.score+' – '+b.score+' after the crossed seam.</div>';
    }
    $('actions').hidden=!playing()||over;
    $('replay-tools').hidden=playing();
    $('end-tools').hidden=!playing()||!over;
    $('step-prev').disabled=cursor===0;
    $('step-next').disabled=cursor===live.taken.length;
    $('reverse').disabled=!interactive;
    $('swap').disabled=!interactive||!s.players[0].swaps;
    $('swap').title=s.players[0].swaps+' lane swaps left';
    $('reverse').setAttribute('aria-pressed',String(rev));
    $('swap').setAttribute('aria-pressed',String(swap));
    $('place').disabled=!interactive;
    $('study').hidden=over || (!playing() ? false : !human);
    $('open-replay').disabled=!live.taken.length||!playing();
    if(interactive) {
      const m=E.preview(s,{id:selected,rev,swap});
      const matches=Number(s.players[0].tip[0]===m.left[0])+Number(s.players[0].tip[1]===m.left[1]);
      const rows=[['Your open end',s.players[0].tip],['Tile incoming',m.left],['Tile outgoing',m.right]];
      rows.push(['Crossed target',[s.anchor[1],s.anchor[0]]]);
      const desc=matches===2?'Both lanes match.':matches===1?'One lane matches.':'No incoming matches.';
      if(side===1) rows[0][0]='Your draft · open end';
      showComparison(rows,desc+(m.closing?' Seam +'+m.seam+'.':'')+' '+s.players[0].swaps+(s.players[0].swaps===1?' lane swap left.':' lane swaps left.'),'+'+m.gain+' pts');
    } else {
      const p=s.players[side], target=[s.anchor[1],s.anchor[0]];
      showComparison([['Open end',p.tip],['Crossed target',target]],p.track.at(-1)?.closing?'Crossed seam scored +'+p.track.at(-1).seam+'.':'Final outgoing pips meet the anchor in reverse order.','');
    }
    const entries=s.taken.map((_,i)=>{const p=i%2,m=s.players[p].track[Math.floor(i/2)];return '<li><span>'+name(p)+' · T'+tag(m.id)+(m.rev?' ↔':'')+(m.swap?' ↕':'')+(m.closing?' · seam +'+m.seam:'')+'</span><small>+'+m.gain+'</small></li>';});
    $('log').innerHTML=entries.length?entries.slice(-4).reverse().join(''):'<li>Anchor set · '+pair(s.anchor)+'</li>';
  }
  function act(action) {
    const mover=live.turn, m=E.preview(live,action);
    live=E.advance(live,action);freshSelection();save();render();
    announce(name(mover)+' placed ribbon '+m.id+' for '+m.gain+' points. '+(live.taken.length===12?$('rack').innerText:live.turn===0?'Your turn.':'Spindle’s turn.'));
    if (mover===1 && returnDraftFocus) {
      if (document.activeElement===document.body && !$('dialog').open) {
        const next=live.rack.length ? $('rack').querySelector('button') : $('review');
        next?.focus({preventScroll:true});
      }
      returnDraftFocus=false;
    }
    schedule();
  }
  function schedule(){
    clearTimeout(timer);
    if(playing()&&live.turn===1&&live.rack.length) timer=setTimeout(()=>act(E.choose(live).action),460);
  }
  function dialog(title,html) {
    $('dialog-title').textContent=title;
    $('dialog-content').innerHTML='<div class="modal-body">'+html+'</div>';
    $('dialog').showModal();
  }
  function newMatch(){
    dialog('New match','<p>Start a new duel with a word or number as its seed. The same seed deals the same packets.</p><label>Match seed<input id="seed-input" maxlength="48" autocomplete="off"></label><p>Starting replaces the match saved on this device.</p><div class="modal-actions"><button class="primary" id="start">Deal ribbons</button><button id="export">Export current replay</button></div><h3>Open a replay</h3><label>Choose a Twist Domino JSON file<input id="import" type="file" accept=".json,application/json"></label><p class="err" id="error" role="alert"></p>');
    const names=['Copper','Clover','Indigo','Pearl','Saffron','Amber'];
    $('seed-input').value=names[Math.floor(Math.random()*names.length)]+' '+Math.floor(Math.random()*900+100);
    $('seed-input').onkeydown=e=>{if(e.key==='Enter') $('start').click();};
    $('start').onclick=()=>{
      try{live=E.start($('seed-input').value);}
      catch(e){$('error').textContent=e.message;return;}
      cursor=null;side=0;freshSelection();save();$('dialog').close();render();schedule();$('rack').querySelector('button')?.focus();
    };
    $('import').onchange=async e=>{
      const file=e.target.files[0]; if(!file)return;
      try{
        if(file.size>32000)throw Error('This file exceeds the replay size limit.');
        const restored=E.restore(JSON.parse(await file.text()));
        live=restored;freshSelection();cursor=0;side=0;save();$('dialog').close();render();schedule();
      }catch(err){$('error').textContent='Could not open replay. '+err.message;}
    };
    $('export').onclick=exportReplay;
  }
  function exportReplay(){
    const blob=new Blob([JSON.stringify(E.record(live),null,2)+'\n'],{type:'application/json'});
    const url=URL.createObjectURL(blob), a=document.createElement('a');
    a.href=url;a.download='twist-domino-replay.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function openReplay(){cursor=0;side=0;render();schedule();$('step-next').focus();}
  function step(delta){
    cursor=Math.min(live.taken.length,Math.max(0,cursor+delta));
    side=cursor===0?0:(cursor-1)%2;render();
    announce('Move '+cursor+' of '+live.taken.length+'. '+name(side)+' circuit.');
  }
  const actions=document.querySelector('.actions');actions.id='actions';
  actions.insertAdjacentHTML('afterend','<div class="extra" id="replay-tools" hidden><button id="step-prev">← Previous</button><button id="step-next">Next →</button><button id="exit-replay" class="primary">Return to match</button></div><div class="extra" id="end-tools" hidden><button id="review">Watch replay</button><button id="save-replay">Export replay</button><button id="again" class="primary">New match</button></div>');
  $('board-you').onclick=()=>{side=0;render();};
  $('board-rival').onclick=()=>{side=1;render();};
  $('reverse').onclick=()=>{rev=!rev;side=0;render();};
  $('swap').onclick=()=>{swap=!swap;side=0;render();};
  $('place').onclick=(event)=>{
    if(!playing() || live.turn!==0 || !live.rack.length) return;
    returnDraftFocus=event.detail===0;
    act({id:selected,rev,swap});
  };
  $('study').onclick=()=>{
    const s=boardState();
    if(s.taken.length===2*E.LENGTH) return;
    const line=[];
    let position=s;
    while(position.rack.length){
      const {action}=E.choose(position);
      const move=E.preview(position,action);
      line.push('<li>'+name(position.turn)+' · T'+tag(move.id)+
        (action.rev?' · reverse':'')+(action.swap?' · swap lanes':'')+
        ' · +'+move.gain+'</li>');
      position=E.advance(position,action,false);
    }
    dialog('Study this packet','<p>One best-play line through the remaining visible ribbons. '+
      'No future packet is used.</p><ol>'+line.join('')+'</ol>');
  };
  $('rules').onclick=()=>dialog('How to play','<p>Outscore Spindle by building a six-ribbon circuit. Both players start from the same two numbered anchor lanes.</p><h3>Read the tile</h3><p>The two left squares are incoming, top then bottom. The two right squares become your next open end. Each square holds one, two or three pips.</p><h3>Choose a junction</h3><p>Draft one tile from the shared packet. Match either incoming lane for 1 point, or both for 3. All tiles are playable. Reverse exchanges the left and right ends for free. Swap lanes exchanges top and bottom at both ends and costs one of your two swaps when placed.</p><h3>Close the twist</h3><p>After four picks, a new packet opens. On your sixth pick, the outgoing top lane meets the bottom of the starting anchor and vice versa. Score 2 extra points for one seam match or 6 for both. Highest total wins; equal totals draw.</p><button id="got-it" class="primary">Back to table</button>');
  $('dialog-content').addEventListener('click',e=>{if(e.target.id==='got-it')$('dialog').close();});
  $('close').onclick=()=>$('dialog').close();$('new').onclick=newMatch;$('again').onclick=newMatch;
  $('open-replay').onclick=openReplay;$('review').onclick=openReplay;$('save-replay').onclick=exportReplay;
  $('step-prev').onclick=()=>step(-1);$('step-next').onclick=()=>step(1);
  $('exit-replay').onclick=()=>{cursor=null;side=0;render();schedule();(live.rack.length?$('rack').querySelector('button'):$('review'))?.focus();};
  freshSelection();save();render();schedule();
  if(restoreMessage) announce(restoreMessage);
})();
