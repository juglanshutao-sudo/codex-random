(() => {
  'use strict';
  const $=s=>document.getElementById(s), boards=Yards.map(l=>Dock.parse(l.rows));
  const pad=n=>String(n).padStart(2,'0');
  const names={R:'right',L:'left',U:'up',D:'down'}, arrows={R:'→',L:'←',U:'↑',D:'↓'};
  const symbols=DockChart.types, store='dockshift-v1';
  let idx=0,b=boards[0],state=b.start,route='',pushes=0,history=[],direction='R',best={},initialMessage='',playTimer=null;
  function decode(i,seq) {
    if (!Number.isInteger(i)||!boards[i]||typeof seq!=='string'||seq.length>20000) throw Error('Unsupported route or shift');
    return Dock.replay(boards[i],seq);
  }
  function restore(){
    try {
      const saved=JSON.parse(localStorage.getItem(store)||'{}');
      for(let i=0;i<boards.length;i++) {
        const seq=saved.best?.[i];
        if(typeof seq!=='string')continue;
        try{if(decode(i,seq).won)best[i]=seq;}catch{}
      }
      const active=saved.current;
      if(active && active.i<=unlocked() && decode(active.i,active.route)) {
        init(active.i,active.route);initialMessage='Resumed your shift.';return;
      }
    }catch{}
    init(0);
  }
  function save(){
    try {localStorage.setItem(store,JSON.stringify({best,current:{i:idx,route}}));} catch{}
  }
  function unlocked(){let i=0;while(i<boards.length-1 && best[i]!==undefined)i++;return i;}
  function init(i,seq='') {
    idx=i;b=boards[i];state=b.start;route='';history=[];pushes=0;direction='R';
    for(const d of seq) {
      const next=Dock.move(b,state,d);
      history.push({state,pushes,direction});state=next.state;pushes+=Number(next.push);route+=d;direction=d;
    }
  }
  function setStage(i){init(i);save();draw();}
  function message(txt){$('status').textContent=txt;}
  function button(label,fn,css){const el=document.createElement('button');el.textContent=label;el.addEventListener('click',fn);if(css)el.className=css;return el;}
  function draw(txt='') {
    const level=Yards[idx],done=Dock.won(b,state);
    $('chapter').textContent='SHIFT '+pad(idx+1)+' / '+pad(Yards.length);
    $('stage').textContent=level.name;$('berth').textContent=level.berth;
    $('ticket-id').textContent='No. '+pad(idx+1);
    $('order').textContent=level.note;$('pushes').textContent=pad(pushes);$('moves').textContent=pad(route.length);
    const closed=b.gates.filter(p=>state.closed & b.gateBit[p]).length;
    $('gateCount').textContent=closed+'/'+b.gates.length;$('undo').disabled=!route;
    $('hint').hidden=done;$('next').hidden=!done;
    $('next').textContent=idx+1===Yards.length?'Open completed log ↗':'Next shift →';
    $('progress').replaceChildren(...boards.map((_,i)=>{
      const el=button(String(i+1),()=>{if(i!==idx)setStage(i);});
      el.title=Yards[i].name+(i>unlocked()?' · Locked':'');
      el.setAttribute('aria-label','Shift '+(i+1)+', '+el.title);
      el.disabled=i>unlocked();if(i===idx)el.setAttribute('aria-current','step');
      if(best[i]!==undefined)el.classList.add('done');return el;
    }));
    $('cargo').replaceChildren(...b.letters.map((l,i)=>{
      const item=document.createElement('div'),sw=document.createElement('span'),text=document.createElement('span'),mark=document.createElement('small');
      item.className='cargo-item';sw.className='swatch';sw.style.background=symbols[l].color;sw.textContent=symbols[l].glyph;
      text.textContent=symbols[l].name;mark.textContent=state.boxes[i]===b.goals[i]?'✓ BERTHED':'IN YARD';
      item.append(sw,text,mark);return item;
    }));
    DockChart.render($('yard'),b,state,direction);
    $('yard').setAttribute('aria-label','Dock plan. '+description());
    const teachGate=!txt && !done && !route;
    document.querySelector('.driver-symbol').classList.toggle('gate-marker',teachGate);
    document.querySelector('.driver-symbol').textContent=teachGate?'':'▣';
    message(txt || (done?'Cleared in '+pushes+' pushes and '+route.length+' moves.':route?'Drive the forklift to match every berth.':'Striped gate: open now. It seals when your forklift leaves the tile.'));
  }
  function description(){
    const loc=p=>'column '+(p%b.width)+', row '+Math.floor(p/b.width);
    const cargo=b.letters.map((l,i)=>l+' at '+loc(state.boxes[i])+', berth '+loc(b.goals[i]));
    return 'Forklift '+loc(state.player)+'. '+cargo.join('. ')+'.';
  }
  function drive(d){
    if(Dock.won(b,state))return;
    const n=Dock.move(b,state,d);
    if(!n){message('Blocked. Try another approach.');return;}
    history.push({state,pushes,direction});
    const was=state.closed;state=n.state;pushes+=Number(n.push);route+=d;direction=d;
    const done=Dock.won(b,state);
    if(done){
      const old=best[idx]===undefined?null:decode(idx,best[idx]);
      if(!old||pushes<old.pushes||pushes===old.pushes&&route.length<old.steps)best[idx]=route;
    }
    save();draw(done?'':was!==state.closed?'Gate sealed behind you. Undo can reopen it.':n.push?'Cargo moved '+names[d]+'.':'Forklift moved '+names[d]+'.');
  }
  function undo(){
    const prev=history.pop();if(!prev)return;
    ({state,pushes,direction}=prev);route=route.slice(0,-1);
    save();draw('Last move undone.');
  }
  function hint(){
    document.querySelector('.driver-symbol').classList.remove('gate-marker');
    document.querySelector('.driver-symbol').textContent='→';
    const res=Dock.solve(b,state);
    if(res.status==='limit'){message('Search limit reached. Undo or try another position.');return;}
    if(res.status==='deadlock'){message('No route from here. Undo a move or restart the shift.');return;}
    const d=res.route[0];message('Hint: move '+names[d]+' '+arrows[d]+'. '+res.pushes+' pushes remain on a best route.');
  }
  function show(title) {
    const el=$('dialog');$('dlgTitle').textContent=title;$('dlgBody').replaceChildren();
    if(!el.open)el.showModal();
    return $('dlgBody');
  }
  function log(){
    const el=show(Object.keys(best).length===boards.length?'All shifts cleared':'Shift log');
    boards.forEach((_,i)=>{
      const row=button('',()=>{$('dialog').close();setStage(i);},'log-row'),num=document.createElement('span'),badge=document.createElement('small');
      const saved=best[i]===undefined?null:decode(i,best[i]);
      row.disabled=i>unlocked();num.textContent=pad(i+1);badge.textContent=saved?saved.pushes+' pushes':row.disabled?'Locked':'Open';
      row.append(num,document.createTextNode(Yards[i].name),badge);el.append(row);
    });
  }
  function symForPush(board,from,to){
    const cargo=from.boxes.findIndex((pos,i)=>pos!==to.boxes[i]);
    return symbols[board.letters[cargo]].name.toLowerCase();
  }
  function certificate(i,seq){return JSON.stringify({format:'dockshift-1',shift:i+1,route:seq},null,2);}
  function stopPlayback(){if(playTimer!==null){clearInterval(playTimer);playTimer=null;}}
  function replayDialog(){
    const el=show('Route replay'), current=idx;
    el.innerHTML='<p class="dialog-copy">Inspect a route one move at a time. You can paste a route certificate from any shift.</p><canvas id="mini" aria-label="Replay dock plan"></canvas><div class="review-bar"><input type="range" id="frame" min="0" value="0" aria-label="Replay move"><output id="frameNo"></output></div><p id="eventLine" class="event-line" aria-live="polite"></p><div class="dlg-buttons" id="playButtons"></div><label class="route-label" for="tape">Route certificate</label><textarea id="tape" class="route-area" rows="4" spellcheck="false"></textarea><div class="dlg-buttons" id="tapeButtons"></div><p id="routeResult" class="error" role="status"></p>';
    let viewed=current,seq=route,cursor=0,frames=[],events=[];
    const frame=$('frame'),play=button('Play',()=>{
      if(playTimer!==null){stopPlayback();play.textContent='Play';return;}
      if(cursor===seq.length)cursor=0;
      showFrame();
      playTimer=setInterval(()=>{cursor++;showFrame();if(cursor>=seq.length){stopPlayback();play.textContent='Play';}},260);
      play.textContent='Pause';
    });
    const stepper=(label,delta)=>button(label,()=>{stopPlayback();play.textContent='Play';cursor=Math.max(0,Math.min(seq.length,cursor+delta));showFrame();});
    const previous=stepper('← Back',-1),forward=stepper('Step →',1);
    const nextGate=button('Next gate',()=>{
      stopPlayback();play.textContent='Play';
      const at=events.findIndex((event,i)=>i>cursor && event.gate);
      if(at!==-1){cursor=at;showFrame();}
    });
    $('playButtons').append(previous,play,forward,nextGate);
    function showFrame(){
      frame.value=cursor;$('frameNo').textContent=cursor+' / '+seq.length;
      previous.disabled=cursor===0;forward.disabled=cursor===seq.length;play.disabled=seq.length===0;
      nextGate.disabled=!events.some((event,i)=>i>cursor && event.gate);
      $('eventLine').textContent=events[cursor].text;
      DockChart.render($('mini'),boards[viewed],frames[cursor],seq[cursor-1]||'R');
    }
    function load(i,s) {
      const result=decode(i,s);
      stopPlayback();play.textContent='Play';viewed=i;seq=s;cursor=0;
      frames=[boards[i].start];events=[{gate:false,text:'Departure position.'}];
      for(const d of s) {
        const previous=frames[frames.length-1],move=Dock.move(boards[i],previous,d);
        const gate=move.state.closed!==previous.closed;
        const cargo=move.push?symForPush(boards[i],previous,move.state):null;
        let text=cargo?'Pushed '+cargo+' '+names[d]+'.':'Drove '+names[d]+'.';
        if(gate)text+=' Gate sealed.';
        if(Dock.won(boards[i],move.state))text+=' All cargo berthed.';
        frames.push(move.state);events.push({gate,text});
      }
      frame.max=seq.length;$('tape').value=certificate(i,s);showFrame();
      $('routeResult').textContent=Yards[i].name+' · '+result.pushes+' pushes · '+(result.won?'Clearance verified.':'Partial route.');
    }
    frame.addEventListener('input',()=>{stopPlayback();play.textContent='Play';cursor=Number(frame.value);showFrame();});
    const check=button('Load certificate',()=>{try {
      const raw=$('tape').value;
      if(raw.length>40000)throw Error('Route certificate is too long');
      const c=JSON.parse(raw);if(c?.format!=='dockshift-1'||!Number.isInteger(c.shift))throw Error('Unknown certificate');
      load(c.shift-1,c.route);
    }catch(e){$('routeResult').textContent='Invalid certificate. '+e.message;}});
    const download=button('Download JSON',()=>{
      const url=URL.createObjectURL(new Blob([certificate(viewed,seq)+'\n'],{type:'application/json'}));
      const link=document.createElement('a');link.href=url;link.download='dockshift-'+pad(viewed+1)+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    });
    $('tapeButtons').append(check,download);
    if(best[current]!==undefined)$('tapeButtons').append(button('Best clearance',()=>load(current,best[current])));
    load(current,route);
  }
  $('book').onclick=log;$('hint').onclick=hint;$('undo').onclick=undo;$('restart').onclick=()=>setStage(idx);
  $('next').onclick=()=>idx+1===Yards.length?log():setStage(idx+1);
  $('close').onclick=()=>$('dialog').close();$('dialog').addEventListener('close',stopPlayback);$('replay').onclick=replayDialog;
  document.querySelectorAll('[data-dir]').forEach(el=>el.onclick=()=>drive(el.dataset.dir));
  window.addEventListener('keydown',e=>{
    if($('dialog').open||e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,textarea,select'))return;
    const d={arrowup:'U',arrowdown:'D',arrowright:'R',arrowleft:'L',w:'U',a:'L',s:'D',d:'R'}[e.key.toLowerCase()];
    if(d){e.preventDefault();drive(d);}
    else if(e.key.toLowerCase()==='z'){e.preventDefault();undo();}
    else if(e.key.toLowerCase()==='r'){e.preventDefault();setStage(idx);}
  });
  restore();draw(initialMessage);
})();
