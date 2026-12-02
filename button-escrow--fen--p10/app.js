'use strict';
(() => {
  const G = window.ButtonEscrow;
  const key = 'button-escrow.v1';
  const names = ['Coral','Cobalt','Pearl','Brass'];
  const classes = ['coral','cobalt','pearl','brass'];
  const who = ['You','Rival'];
  const $ = id => document.getElementById(id);
  const signed = n => n>0 ? '+'+n : String(n).replace('-', '−');
  const pointText = n => signed(n)+' point'+(Math.abs(n)===1?'':'s');
  let seed=G.firstDeal, moves=[], deal, states, analyst, cursor=null, timer=null;
  const latest = () => states[states.length-1];

  function notice(text) {
    $('notice').textContent=text;
    $('notice').hidden=!text;
  }
  function save() {
    try { localStorage.setItem(key,JSON.stringify({version:1,seed,moves})); }
    catch { notice('Saving is unavailable. This deal can still be played in this tab.'); }
  }
  function openDeal(id,record) {
    const verified=G.replay(id,record);
    seed=id; moves=record.slice(); deal=verified.deal; states=verified.states;
    analyst=G.analyst(deal); cursor=null;
  }
  function load() {
    openDeal(G.firstDeal,[]);
    let raw;
    try { raw=localStorage.getItem(key); }
    catch {notice('Saving is unavailable. This deal can still be played in this tab.');return;}
    if (!raw) return;
    try {
      const saved=JSON.parse(raw);
      if (saved.version!==1) throw Error('Unknown save version.');
      openDeal(saved.seed,saved.moves);
    } catch {
      openDeal(G.firstDeal,[]);
      save();
      notice('The previous save could not be read. A fresh opening deal is ready.');
    }
  }
  function summary(s,action) {
    const actor=who[s.turn];
    if (action==='take') return actor+' took lot '+(s.lot+1)+' for '+pointText(G.claim(deal,s,s.turn))+'.';
    return actor+' passed, adding brass and '+names[deal[s.lot].spool].toLowerCase()+'.';
  }
  function counts(arr) {
    return arr.flatMap((n,i)=>n ? [n+' '+names[i].toLowerCase()] : []).join(', ');
  }

  function renderAnalysis(s, step, archived) {
    const show=archived && step<moves.length;
    $('analysis').hidden=!show;
    if (!show) return;
    const player=s.turn;
    const options=analyst.branches(s);
    const lead=s.scores[player]-s.scores[1-player];
    const margin=action=>lead + (player===0 ? 1 : -1)*options[action];
    const action=moves[step], chosen=margin(action);
    const best=Math.max(...Object.keys(options).map(margin));
    const label=player===0?'You':'Rival';
    const moveLabel=action==='take'?'took the pot':'passed';
    $('analysis-text').textContent=label+' '+moveLabel+'. '+(chosen===best?'This preserved the best final margin.':'The other move improves the guaranteed margin by '+(best-chosen)+' points.');
    $('analysis-body').innerHTML=Object.keys(options).map(option=>'<tr><th>'+ (option==='take'?'Take':'Pass')+(action===option?' · played':'')+'</th><td>'+signed(option==='take'?G.claim(deal,s,player):0)+'</td><td>'+signed(margin(option))+'</td></tr>').join('');
    $('analysis-foot').textContent='* '+(player===0?'Your':'Rival’s')+' score minus the opponent’s at settlement, assuming best play after this move.';
  }
  function enterReplay() {
    clearTimeout(timer);cursor=0;render();
    $('replay-actions').scrollIntoView({block:'center'});$('forward').focus();
  }
  function render() {
    const step=cursor===null ? moves.length : cursor, s=states[step];
    const ended=s.lot===G.lotCount, archived=cursor!==null;
    const viewing = archived ? 'Replay' : ended ? 'Settled' : s.turn===0?'Your turn':'Rival’s turn';
    $('deal-id').textContent='№ '+seed;
    $('lot-number').textContent=ended?'All 7 lots settled':'Lot '+String(s.lot+1).padStart(2,'0')+' / 07';
    $('turn').textContent=viewing;
    $('pot-label').textContent=ended?'Final settlement':'Shared pot';
    $('pot-title').textContent=ended ? s.scores[0]===s.scores[1]?'A draw':s.scores[0]>s.scores[1]?'You win!':'Rival wins' : 'In escrow';
    const amounts=G.pot(deal,s);
    $('buttons').classList.toggle('four',amounts.every(n=>n>0));
    if (ended) {
      $('buttons').innerHTML='<div class="ending"><strong>'+s.scores[0]+' · '+s.scores[1]+'</strong>You &nbsp; / &nbsp; Rival</div>';
      $('buttons').setAttribute('aria-label','Final scores');
    } else {
      $('buttons').setAttribute('aria-label','Buttons in pot: '+counts(amounts));
      $('buttons').innerHTML=amounts.map((n,i)=>n ? '<div class="token-stack"><i aria-hidden="true" class="token '+classes[i]+'"></i><small>'+names[i]+' ×'+n+'</small></div>' : '').join('');
    }
    $('fee').textContent=ended?'Seven lots complete':'Lot fee  /  '+deal[s.lot].fee+' pts';
    $('next-add').textContent=ended?'Final margin  /  '+signed(s.scores[0]-s.scores[1]):'Raise  /  Brass + '+names[deal[s.lot].spool];
    $('moves').hidden=ended || archived;
    $('end-actions').hidden=!ended || archived;
    $('replay-actions').hidden=!archived;
    $('finish-review').hidden=!ended || archived;
    renderAnalysis(s,step,archived);
    if (!ended) {
      $('take-detail').textContent=pointText(G.claim(deal,s,0))+' for you';
      $('pass-detail').textContent=s.stock[0]?'Spend 1 brass reserve':'No brass remaining';
      $('pass').disabled=archived || s.turn!==0 || !s.stock[0];
      $('take').disabled=archived || s.turn!==0;
    }
    if (archived) {
      $('frame').textContent='Move '+step+' / '+moves.length;
      $('back').disabled=!step; $('forward').disabled=step===moves.length;
    }
    const last=step?summary(states[step-1],moves[step-1]):'';
    $('feedback').textContent=last || 'Opening lot. Check your payout before taking.';
    $('players').innerHTML=who.map((name,i)=>'<div class="player"><div><strong>'+name+(i?' · CPU':'')+'</strong><small>Brass reserve '+s.stock[i]+' / 3</small></div><span class="points" aria-label="'+s.scores[i]+' points">'+s.scores[i]+'</span></div>').join('');
    $('move-count').textContent=moves.length+' move'+(moves.length===1?'':'s');
    $('review').disabled=!moves.length || archived;
    $('history').innerHTML=moves.length ? '<ol class="history-list">'+moves.map((a,i)=>'<li>'+summary(states[i],a)+'</li>').join('')+'</ol>' : '<p class="feedback">Moves appear after the first turn.</p>';
    $('manifest-body').innerHTML='<table class="manifest-table"><thead><tr><th>Lot</th><th>Opening pot</th><th>Fee</th><th>Raise color</th></tr></thead><tbody>'+deal.map((lot,i)=>'<tr><td>'+String(i+1).padStart(2,'0')+'</td><td>'+counts(lot.base)+'</td><td>'+lot.fee+'</td><td>'+names[lot.spool]+'</td></tr>').join('')+'</tbody></table>';
  }
  function scheduleCpu() {
    clearTimeout(timer);
    const s=latest();
    if (cursor!==null || s.turn!==1 || s.lot===G.lotCount || $('instructions').open) return;
    timer=setTimeout(()=>act(analyst.pick(latest())),500);
  }
  function act(action) {
    if (cursor!==null || latest().lot>=G.lotCount) return;
    let next;
    try {next=G.apply(deal,latest(),action);}
    catch (error) {notice(error.message);return;}
    states.push(next);moves.push(action);save();render();scheduleCpu();
  }
  for (const action of ['take','pass']) $(action).onclick=()=>{
    if (latest().turn===0 && !$(action).disabled) act(action);
  };
  function reset(id) {
    clearTimeout(timer);openDeal(id,[]);notice('');save();render();$('take').focus();
  }
  $('new').onclick=()=>reset((seed + 1 + Math.floor(Math.random()*999998) - 1)%999999+1);
  $('retry').onclick=()=>reset(seed);
  $('review').onclick=$('finish-review').onclick=enterReplay;
  $('back').onclick=()=>{if (cursor>0) cursor--;render();};
  $('forward').onclick=()=>{if (cursor<moves.length) cursor++;render();};
  $('live').onclick=()=>{cursor=null;render();scheduleCpu();if (!latest().turn && latest().lot<G.lotCount) $('take').focus();};
  $('rules').onclick=()=>{clearTimeout(timer);$('instructions').showModal();};
  $('close').onclick=$('got-it').onclick=()=>$('instructions').close();
  $('instructions').addEventListener('close',scheduleCpu);
  $('rate-rows').innerHTML=names.map((label,i)=>'<tr><td><i class="swatch '+classes[i]+'" aria-hidden="true"></i>'+label+'</td><td>'+G.rates[0][i]+'</td><td>'+G.rates[1][i]+'</td></tr>').join('');
  load();render();scheduleCpu();
})();
