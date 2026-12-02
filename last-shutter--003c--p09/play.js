(() => {
  'use strict';
  const E = Shutter;
  const by = id => document.getElementById(id);
  const key = 'table-and-pip:last-shutter:v1';
  let record = E.start('HARBOR-09');
  let state = E.replay(record);
  let picked = 0;
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const saved = JSON.parse(raw);
      const restored = E.replay(saved.record);
      record = saved.record;
      state = restored;
      if (state.phase === 'choose' && Number.isInteger(saved.picked) && saved.picked > 0 &&
          saved.picked <= E.FULL && (saved.picked & state.mask) === saved.picked) picked = saved.picked;
    }
  } catch (_) { storageNotice('The previous save could not be read. A fresh table is open.'); }
  function storageNotice(message) {
    by('storage-note').hidden = false;
    by('storage-note').textContent = message;
  }
  function save() {
    try { localStorage.setItem(key, JSON.stringify({record,picked})); }
    catch (_) { storageNotice('This browser cannot save the table. Keep this tab open to continue playing.'); }
  }
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  const label = move => E.tiles(move).join(' + ');
  const score = () => state.scores.reduce((a,b) => a+b,0);
  const turns = () => state.rounds[state.round-1];
  const last = () => turns().at(-1);
  const fmt = n => n.toFixed(2);
  function quality(turn) {
    const best = E.choices[turn.before][turn.target][0];
    const actual = E.expected(turn.before ^ turn.move);
    return {best,actual,cost:actual-E.expected(turn.before ^ best)};
  }
  function act(action) {
    const next = {...record,actions:[...record.actions,action]};
    state = E.replay(next);
    record = next;
    picked = 0;
    save();
    render();
    by('live').textContent = [by('instruction').textContent, by('selection-note').textContent].join('. ');
  }
  function toggle(n) {
    const bit = 1 << (n-1);
    if (state.phase !== 'choose' || !(bit & state.mask)) return;
    picked ^= bit;
    save();
    render();
    by('live').textContent = by('selection-note').textContent;
  }
  for (let n = 1; n <= 9; n++) {
    const button = el('button',undefined,'shutter');
    button.dataset.n = n;
    button.append(el('span',String(n)));
    button.addEventListener('click', () => toggle(n));
    by('rail').append(button);
  }
  const pips = [[],[5],[1,9],[1,5,9],[1,3,7,9],[1,3,5,7,9],[1,3,4,6,7,9]];
  function drawDice() {
    const area = by('dice');
    area.replaceChildren();
    area.setAttribute('role','img');
    area.setAttribute('aria-label',state.dice.length ? 'Dice showing '+state.dice.join(' and ') : 'No roll yet');
    for (const face of state.dice) {
      const d = el('span',undefined,'die');
      for (const spot of pips[face]) {
        const p = el('i',undefined,'pip');
        p.style.gridRow = Math.ceil(spot/3);
        p.style.gridColumn = (spot-1)%3+1;
        d.append(p);
      }
      area.append(d);
    }
    if (!state.dice.length) area.append(el('span','Awaiting roll','empty-dice'));
    by('target').textContent = state.target || '—';
    by('roll-caption').textContent = state.phase === 'choose' ? 'Roll total' : 'Last roll';
  }
  function render() {
    const active = state.phase === 'choose';
    const ended = state.phase === 'ended';
    const finale = ended && state.round === E.ROUNDS;
    const total = E.sum[picked];
    by('round-label').textContent = 'ROUND 0'+state.round+' / 03';
    for (const button of by('rail').children) {
      const bit = 1 << (Number(button.dataset.n)-1);
      const closed = !(state.mask & bit);
      button.disabled = !active || closed;
      button.classList.toggle('closed',closed);
      button.setAttribute('aria-pressed',Boolean(picked & bit));
      button.setAttribute('aria-label','Shutter '+button.dataset.n+(closed ? ', closed' : ', open'));
    }
    drawDice();
    by('instruction-label').textContent = finale ? 'Campaign complete' : ended ? 'Round complete' : 'Turn '+String(turns().length+(active?0:1)).padStart(2,'0');
    by('instruction').textContent = active ? 'Make a total of '+state.target : ended ? (state.mask ? 'No matching shutters' : 'You shut the box!') : 'Roll '+(E.diceCount(state.mask) === 1 ? 'one die' : 'two dice');
    by('selection-note').textContent = active ? (picked ? label(picked)+' = '+total+(total===state.target?' · Ready to close':total>state.target?' · Over by '+(total-state.target):' · Need '+(state.target-total)+' more') : 'Select one or more open shutters.') : ended ? 'Round '+state.round+' scored '+E.sum[state.mask]+(finale ? ' · Campaign total '+score() : ' points.') : E.sum[state.mask]+' open points · '+E.tiles(state.mask).length+' shutters left';
    by('action').textContent = active ? 'Close shutters' : finale ? 'View result' : ended ? 'Next round →' : E.diceCount(state.mask)===1?'Roll die':'Roll dice';
    by('action').disabled = active && total !== state.target;
    by('score').textContent = String(score()).padStart(2,'0');
    const rows = by('score-rows');
    rows.replaceChildren();
    for (let i = 1; i <= E.ROUNDS; i++) {
      const current = i === state.round && !ended;
      const done = state.scores[i-1] !== undefined;
      const row = el('div',undefined,'score-row'+(current?' current':''));
      row.append(el('span','Round 0'+i),done?el('strong',state.scores[i-1]+' pts'):el('small',current?'In play':'—'));
      rows.append(row);
    }
    by('seed').textContent = state.seed;
    const reviewed = turns().filter(t => t.move !== null).at(-1);
    by('strat-title').textContent = active ? E.choices[state.mask][state.target].length+' legal '+(E.choices[state.mask][state.target].length===1?'move':'moves') : reviewed ? 'Last closure' : 'Before the roll';
    by('strat-note').textContent = active ? 'Compare the expected final score for each way to close '+state.target+'.' : reviewed ? label(reviewed.move)+' left an expected '+fmt(quality(reviewed).actual)+' points.' : 'This board averages '+fmt(E.expected(state.mask))+' points with optimal play.';
    by('advice').textContent = active ? 'Compare moves →' : 'Review turns →';
    renderLedger();
  }
  function makeTable(headers,rows) {
    const table = el('table',undefined,'ledger-table');
    const head = table.createTHead().insertRow();
    for (const title of headers) {
      const th=el('th',title); th.scope='col'; head.append(th);
    }
    const body=table.createTBody();
    for (const values of rows) {
      const row=body.insertRow();
      values.forEach(v=>row.insertCell().textContent=v);
    }
    return table;
  }
  function renderLedger() {
    const rows = turns().map((t,i) => [String(i+1).padStart(2,'0'),t.faces.join(' + ')+' = '+t.target,t.move===null ? '—' : label(t.move),t.move!==null ? E.sum[t.before ^ t.move] : (state.phase==='choose'?'Choosing':'Blocked')]).reverse();
    by('ledger').replaceChildren(rows.length ? makeTable(['Turn','Roll','Closed','Open points'],rows) : el('p','Roll the dice to enter the first turn.','empty'));
  }
  const dlg = by('dialog');
  let opener;
  function modal(title) {
    if (!dlg.open) { opener = document.activeElement; dlg.showModal(); }
    by('dialog-title').textContent=title;
    by('dialog-body').replaceChildren();
    dlg.scrollTop=0;
    return by('dialog-body');
  }
  function closeDialog() { dlg.close(); if (opener && !opener.disabled) opener.focus(); }
  function button(text,cls,click) { const b=el('button',text,cls); b.addEventListener('click',click); return b; }
  function rulebook() {
    const body=modal('How to play');
    const list=el('ol',undefined,'dialog-copy');
    ['The first turn is rolled for you. Pick open shutters whose numbers add up to the dice total, then close them.',
     'Roll again. You use two dice while the open numbers sum to more than six. At six or fewer, roll one die.',
     'If no combination matches, bank the sum of the open numbers. Closing every shutter banks zero. Play three rounds and aim for the lowest total.',
     'Compare moves to see expected points under optimal future play. Use the same seed to replay the same throws when making the same choices.'].forEach(t=>list.append(el('li',t)));
    body.append(list,el('p','Keyboard: 1–9 select shutters. Enter activates the main action when no other control has focus. Escape closes a panel.','dialog-copy'));
  }
  function fresh() {
    const body=modal('New campaign');
    body.append(el('p','Choose a seed or reuse the current one to replay its rolls. Starting replaces the campaign saved on this device.','dialog-copy'));
    const form=el('form');
    const field=el('label','Campaign seed','field'); field.htmlFor='new-seed';
    const input=el('input',undefined,'seed-input'); input.id='new-seed'; input.value=state.seed; input.maxLength=40;input.required=true;
    const actions=el('div',undefined,'dialog-actions');
    const random=button('Random seed','outlined',()=>{input.value='TABLE-'+crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase();input.setCustomValidity('');});
    random.type='button';
    const submit=el('button','Start campaign','primary');submit.type='submit';
    actions.append(submit,random);
    form.append(field,input,actions);body.append(form);
    input.addEventListener('input',()=>input.setCustomValidity(''));
    form.addEventListener('submit',event=>{
      event.preventDefault();
      if(!input.value.trim()){input.setCustomValidity('Enter a seed.');input.reportValidity();return;}
      record=E.start(input.value);state=E.replay(record);picked=0;save();render();closeDialog();
      by('live').textContent='New campaign. '+by('instruction').textContent;
    });
  }
  function advice() {
    if(state.phase!=='choose'){historyView(state.round);return;}
    const body=modal('Compare moves');
    const options=E.choices[state.mask][state.target];
    const best=E.expected(state.mask ^ options[0]);
    body.append(el('p','For a roll of '+state.target+', lower expected final points are better. The calculation weighs every future roll and assumes you choose the lowest-score move each time.','dialog-copy'));
    const list=el('ol',undefined,'advice-list');
    for(const move of options){
      const val=E.expected(state.mask ^ move);
      const row=el('li');row.append(el('strong',label(move)),el('span',fmt(val)+' pts · '+(Math.abs(val-best)<1e-10?'Lowest':'+'+fmt(val-best))));
      list.append(row);
    }
    body.append(list,button('Select '+label(options[0]),'primary',()=>{picked=options[0];save();render();closeDialog();by('action').focus();by('live').textContent=by('selection-note').textContent;}));
  }
  function historyView(round) {
    const body=modal('Turn review');
    const nav=el('div',undefined,'history-controls');
    state.rounds.forEach((_,i)=>{
      const b=button('Round '+(i+1),'outlined',()=>historyView(i+1));b.setAttribute('aria-pressed',i+1===round);nav.append(b);
    });
    body.append(nav);
    const history=state.rounds[round-1];
    if(!history.length)body.append(el('p','No turns in this round yet.','empty'));
    for(const [i,t] of history.entries()){
      const row=el('div',undefined,'history-item');
      row.append(el('span','Turn '+(i+1)),el('strong',t.faces.join(' + ')+' → '+t.target),el('span','Open before: '+E.tiles(t.before).join(', '),'history-explain'));
      const terminal=!E.choices[t.before][t.target].length;
      if(t.move!==null){
        const q=quality(t);
        row.append(el('span','Closed '+label(t.move)+'. '+fmt(q.actual)+' expected points. '+(q.cost<1e-10?'Lowest expectation.':'Best: '+label(q.best)+' (saves '+fmt(q.cost)+' on average).'),'history-explain'));
      }else row.append(el('span',terminal?'Blocked. Banked '+E.sum[t.before]+' points.':'Awaiting your choice.','history-explain'));
      body.append(row);
    }
  }
  function results() {
    const body=modal('Campaign result');
    body.append(el('p',state.seed,'detail-label'),el('h3',score()+' points across three rounds'),makeTable(['Round','Banked'],state.scores.map((n,i)=>[i+1,n+' pts'])),el('p','A lower total is better. Replay this seed to compare another line of play.','dialog-copy'));
    const actions=el('div',undefined,'dialog-actions');actions.append(button('Replay or change seed','primary',fresh),button('Review turns','outlined',()=>historyView(3)));body.append(actions);
  }
  function mainAction() {
    if(by('action').disabled)return;
    if(state.phase==='choose')act(picked);
    else if(state.phase==='ready')act('roll');
    else if(state.round<E.ROUNDS)act('next');
    else results();
  }
  by('rules').onclick=rulebook;by('new').onclick=fresh;by('advice').onclick=advice;
  by('dismiss').onclick=closeDialog;by('history').onclick=()=>historyView(state.round);by('action').onclick=mainAction;
  dlg.addEventListener('click',event=>{if(event.target===dlg){const r=dlg.getBoundingClientRect();if(event.clientX<r.left||event.clientX>r.right||event.clientY<r.top||event.clientY>r.bottom)closeDialog();}});
  document.addEventListener('keydown',event=>{
    if(dlg.open||event.altKey||event.ctrlKey||event.metaKey||event.repeat)return;
    if(/^[1-9]$/.test(event.key)){event.preventDefault();toggle(Number(event.key));}
    else if(event.key==='Enter' && document.activeElement===document.body){event.preventDefault();mainAction();}
  });
  render();
  save();
})();
