(() => {
  'use strict';
  const E = window.Harbor, levels = window.HarborLevels;
  const $ = id => document.getElementById(id);
  const letters = 'ABC';
  const key = 'hinge-harbor.v1';
  const dir = sign => sign === 1 ? 'clockwise' : 'counterclockwise';
  const arrow = sign => sign === 1 ? '↻' : '↺';
  const pad = n => String(n).padStart(2, '0');
  function directionIcon(sign) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 28 20'); svg.setAttribute('aria-hidden','true');
    const path = document.createElementNS(svg.namespaceURI,'path');
    path.setAttribute('d','M4 16a10 10 0 1 1 20-5 M25 4l-1 9-8-4');
    if (sign < 0) path.setAttribute('transform','translate(28 0) scale(-1 1)');
    svg.append(path);return svg;
  }
  const num = x => Number.isInteger(x) && x >= 0 && x < levels.length;
  const make = (tag, cls, content) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (content !== undefined) el.textContent = content;
    return el;
  };
  const progress = {berth:0, runs:{}, best:{}};
  let memoryOnly = false;
  const store = 'hinge-harbor.v2.';
  const runKey = i => store+'run.'+i;
  const bestKey = (i,len) => store+'best.'+i+'.'+len;
  function read(storage,name) {
    try { return JSON.parse(window[storage].getItem(name)); }
    catch { return null; }
  }
  function write(storage,name,value) {
    try { window[storage].setItem(name,JSON.stringify(value)); }
    catch { memoryOnly = true; }
  }
  function rememberBest(i,run) {
    const l = levels[i];
    if (!E.validRun(l,run) || E.boardAfter(l,run) !== E.goal(l.signs.length+1)) return;
    const prior = progress.best[i];
    if (prior && prior.length <= run.length) return;
    progress.best[i] = [...run];
    // Each length owns a separate slot. A slower win from another tab cannot erase a faster one.
    write('localStorage',bestKey(i,run.length),run);
  }
  function refreshBerth(i) {
    const l = levels[i], current = read('localStorage',runKey(i));
    if (E.validRun(l,current)) progress.runs[i] = current;
    for (let len=l.par;len<=l.limit;len++) {
      const candidate = read('localStorage',bestKey(i,len));
      if (candidate?.length === len) rememberBest(i,candidate);
    }
    rememberBest(i,progress.runs[i]);
  }
  const legacy = read('localStorage',key);
  if (legacy && num(legacy.berth)) {
    levels.forEach((l,i)=>{
      const old = legacy.runs?.[i];
      if (E.validRun(l,old) && !E.validRun(l,read('localStorage',runKey(i)))) {
        progress.runs[i] = old; write('localStorage',runKey(i),old);
      }
      rememberBest(i,legacy.best?.[i]);
      rememberBest(i,old);
    });
    write('localStorage',store+'berth',legacy.berth);
    write('sessionStorage',store+'berth',legacy.berth);
    if (!memoryOnly) { try { localStorage.removeItem(key); } catch {} }
  }
  const lastTab = read('sessionStorage',store+'berth'), lastVisit = read('localStorage',store+'berth');
  progress.berth = num(lastTab) ? lastTab : num(lastVisit) ? lastVisit : 0;
  write('sessionStorage',store+'berth',progress.berth);
  levels.forEach((_,i)=>refreshBerth(i));
  const level = () => levels[progress.berth];
  const moves = () => progress.runs[progress.berth] ??= [];
  let helpPort = null, notice = '', replayStep = null;
  function persistRun() { write('localStorage',runKey(progress.berth),moves()); }
  function checkPosition() {
    if (memoryOnly) return true;
    const i = progress.berth, current = read('localStorage',runKey(i));
    if (!E.validRun(level(),current) || JSON.stringify(current) === JSON.stringify(moves())) return true;
    progress.runs[i] = current; helpPort=null; notice='This berth changed in another tab. Check its new position.';
    render(); return false;
  }
  window.addEventListener('storage',event=>{
    if (!event.key?.startsWith(store) || event.key === store+'berth') return;
    const parts = event.key.slice(store.length).split('.');
    const i = Number(parts[1]);
    if (!num(i)) return;
    refreshBerth(i);
    if (i === progress.berth) {
      if (replayStep !== null) replayStep = Math.min(replayStep,progress.best[i].length);
      helpPort=null; notice='This berth was updated in another tab.'; render();
    }
  });
  function setBerth(i) {
    progress.berth = i; replayStep = null; helpPort = null; notice = '';
    if ($('dialog').open) $('dialog').close();
    refreshBerth(i);
    write('localStorage',store+'berth',i); write('sessionStorage',store+'berth',i); render();
  }
  const button = (caption, action) => {
    const el = make('button', '', caption);
    el.addEventListener('click',action);
    return el;
  };
  function highlight(port) {
    if (port === null) port = helpPort;
    const cells = port === null ? [] : E.ring(level().signs.length + 1, port);
    document.querySelectorAll('.cargo').forEach((el,i) => el.classList.toggle('affected',cells.includes(i)));
  }
  function advance(p) {
    const l = level(), run = moves(), finish = E.goal(l.signs.length + 1);
    if (replayStep !== null || !checkPosition() || run.length >= l.limit || E.boardAfter(l,run) === finish) return;
    run.push(p); helpPort = null; notice = '';
    rememberBest(progress.berth,run); persistRun(); render(true);
  }
  function undo() {
    if (replayStep !== null || !checkPosition() || !moves().length) return;
    moves().pop(); helpPort = null; notice = 'Last turn undone.'; persistRun(); render(true);
  }
  function restart() {
    if (replayStep !== null || !checkPosition() || !moves().length) return;
    progress.runs[progress.berth] = []; helpPort = null; notice = 'Berth restarted.'; persistRun(); render();
  }
  function hint() {
    const l = level(), route = E.solution(E.boardAfter(l,moves()),l.signs);
    if (!route?.length || moves().length >= l.limit) return;
    helpPort = route[0];
    const spare = l.limit - moves().length;
    notice = route.length > spare ? 'The shortest route needs '+route.length+' more turns. Undo or restart to stay within the limit.'
      : 'Turn hinge '+letters[helpPort]+' '+dir(l.signs[helpPort])+'. Shortest route from here: '+route.length+'.';
    render();
  }
  function createCrate(value, placed) {
    const el = make('div','cargo tone-'+value);
    el.dataset.value = value;
    el.setAttribute('aria-label','Cargo '+value+(placed?', at target berth':''));
    el.append(make('span','serial','HH–'+pad(value)),make('b','crate-id',value),make('span','dockmark',placed?'✓':''));
    return el;
  }
  function drawBoard(l,state,done,animated) {
    const grid = $('grid'), w = l.signs.length + 1;
    const last = new Map([...grid.querySelectorAll('.cargo')].map(el=>[el.dataset.value,el.getBoundingClientRect()]));
    const focusPort = document.activeElement?.dataset.port;
    grid.replaceChildren(); grid.style.setProperty('--w',w);
    [...state].forEach((v,i)=>grid.append(createCrate(v,Number(v) === i+1)));
    l.signs.forEach((sign,p) => {
      const control = button('',()=>advance(p));
      control.className = 'hinge'+(p === helpPort ? ' suggest':''); control.dataset.port = p;
      control.style.setProperty('--x',((p+1)*100/w)+'%');
      control.setAttribute('aria-label','Turn hinge '+letters[p]+' '+dir(sign));
      control.title = letters[p]+' · '+dir(sign); control.disabled = done;
      control.append(directionIcon(sign),make('span','letter',letters[p]+' '+(sign>0?'CW':'CCW')));
      control.addEventListener('pointerenter',()=>highlight(p));
      control.addEventListener('pointerleave',()=>highlight(null));
      control.addEventListener('focus',()=>highlight(p));
      control.addEventListener('blur',()=>highlight(null));
      grid.append(control);
      if (focusPort === String(p) && !done) control.focus({preventScroll:true});
    });
    highlight(focusPort !== undefined && !done ? Number(focusPort) : null);
    if (animated && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      grid.querySelectorAll('.cargo').forEach(el=>{
        const from = last.get(el.dataset.value), to = el.getBoundingClientRect();
        if (from && (from.x !== to.x || from.y !== to.y))
          el.animate([{transform:'translate('+(from.x-to.x)+'px,'+(from.y-to.y)+'px)'},{transform:'translate(0,0)'}],{duration:240,easing:'ease-out'});
      });
    }
  }
  function render(animated = false) {
    const l = level(), w = l.signs.length + 1, best = progress.best[progress.berth];
    const run = replayStep === null ? moves() : best.slice(0,replayStep);
    const state = E.boardAfter(l,run), solved = state === E.goal(w), spent = run.length >= l.limit;
    $('title').textContent = l.name; $('berth-n').textContent = pad(progress.berth+1);
    $('geometry').textContent = w*2+' CARGO / '+l.signs.length+' HINGES';
    $('count').textContent = pad(run.length); $('par').textContent = pad(l.par); $('limit').textContent = pad(l.limit);
    $('matched').textContent = [...state].filter((v,i)=>Number(v) === i+1).length+'/'+state.length+' IN PLACE';
    $('instruction').textContent = replayStep !== null ? 'Step through the saved turn record.' : solved ? 'All cargo is in place.' : spent ? 'Undo or restart to try again.' : 'Press a hinge to turn four crates.';
    drawBoard(l,state,solved || spent || replayStep !== null,animated);
    $('plan').disabled = solved || spent || replayStep !== null;
    const target = $('target'); target.style.setProperty('--w',w); target.replaceChildren();
    for (const n of E.goal(w)) target.append(make('span','sample tone-'+n,n));
    const history = $('history'); history.replaceChildren();
    if (!run.length) history.textContent = replayStep === null ? 'No turns recorded yet.' : 'Starting arrangement.';
    run.forEach(p=>history.append(make('span','log-token',letters[p]+' '+arrow(l.signs[p]))));
    $('replay').hidden = !best || replayStep !== null;
    $('status').textContent = replayStep !== null ? 'Best run replay · turn '+run.length+' of '+best.length+'.'
      : solved ? (progress.berth === levels.length-1 ? 'Deepwater cleared. ' : 'Cargo docked. ')+(run.length===l.par ? 'You matched par.' : 'Best run: '+best.length+' turns.')
      : spent ? 'Turn limit reached. Undo a turn or restart this berth.'
      : notice || 'You have '+(l.limit-run.length)+' turns left to dock the cargo.';
    if (memoryOnly) $('status').textContent += ' Saving is unavailable in this browser.';
    const primary = $('hint'), back = $('undo'), reset = $('reset');
    primary.disabled = false; back.disabled = false; reset.disabled = false;
    if (replayStep !== null) {
      primary.textContent = 'Exit replay'; primary.onclick = ()=>{replayStep=null;render();};
      back.textContent = 'Previous'; back.disabled = !replayStep; back.onclick = ()=>{replayStep--;render(true);};
      reset.textContent = 'Next turn'; reset.disabled = replayStep === best.length; reset.onclick = ()=>{replayStep++;render(true);};
    } else {
      primary.textContent = solved ? (progress.berth === levels.length-1 ? 'Open berth list' : 'Next berth →') : 'Show a hint';
      primary.onclick = solved ? ()=>progress.berth === levels.length-1 ? list() : setBerth(progress.berth+1) : hint;
      primary.disabled = !solved && spent;
      back.textContent = 'Undo turn'; back.disabled = !run.length; back.onclick = undo;
      reset.textContent = 'Restart berth'; reset.disabled = !run.length; reset.onclick = restart;
    }
  }
  function openDialog(heading) {
    const dialog = $('dialog'), body = $('dialog-content'); body.replaceChildren(make('h2','',heading));
    dialog.setAttribute('aria-label',heading);
    if (!dialog.open) dialog.showModal();
    return body;
  }
  function list() {
    const body = openDialog('Berth list'), list = make('div','berths');
    levels.forEach((l,i)=>{
      const el = button('',()=>setBerth(i));
      el.append(make('span','',pad(i+1)+'  '+l.name),make('small','',progress.best[i]?'Cleared · '+progress.best[i].length:'Par '+l.par));
      if (progress.berth === i) el.setAttribute('aria-current','true');
      list.append(el);
    });
    body.append(list);
  }
  function planRoute() {
    const i = progress.berth, l = level(), w = l.signs.length + 1;
    let base = [...moves()], draft = [], note = '';
    const panel = openDialog('Chart a route');
    function show(focus) {
      const whole = [...base,...draft], state = E.boardAfter(l,whole);
      const budget = l.limit-whole.length, chart = E.chart(state,l.signs);
      panel.replaceChildren(make('h2','','Chart a route'));
      const lead = make('p','plan-lead',note || 'Try a hinge. Each option shows the shortest finish after that turn.');
      lead.setAttribute('role','status'); panel.append(lead);
      const summary = make('div','plan-summary');
      const mini = make('div','target plan-grid');
      mini.style.setProperty('--w',w);mini.setAttribute('aria-label','Planned cargo arrangement');
      for (const v of state) mini.append(make('span','sample tone-'+v,v));
      const metric = make('div','plan-metric');
      metric.append(make('b','',chart.distance+' to dock'),make('small','',chart.distance ? chart.count+' shortest '+(chart.count===1?'route':'routes') : 'Cargo in order'));
      summary.append(mini,metric);panel.append(summary);
      const turns = make('div','plan-path',draft.length ? 'Charted: '+draft.map(p=>letters[p]).join(' → ') : 'No turns charted');
      panel.append(turns);
      if (chart.distance && budget) {
        const options = make('div','plan-options');
        for (const op of chart.options) {
          const remaining = budget-1-op.distance;
          const action = button('',()=>{draft.push(op.port);note='';show('plan-'+op.port);});
          action.id = 'plan-'+op.port;
          action.append(make('strong','',letters[op.port]+' '+(l.signs[op.port]===1?'CW':'CCW')),
            make('span','',op.distance ? op.distance+' more '+(op.distance===1?'turn':'turns') : 'Docks cargo'),
            make('small','',remaining<0 ? 'Over limit by '+(-remaining) : remaining===0?'At the limit':remaining+' to spare'));
          options.append(action);
        }
        panel.append(options);
      } else panel.append(make('p','',chart.distance ? 'No turns remain in this chart.' : 'This chart docks every crate.'));
      const foot = make('div','plan-actions');
      const back = button('Back one',()=>{draft.pop();note='';show('plan-back');});
      back.id = 'plan-back';back.disabled = !draft.length;
      const apply = button('Apply charted turns',()=>{
        if (!checkPosition() || i !== progress.berth || JSON.stringify(moves()) !== JSON.stringify(base)) {
          base=[...moves()];draft=[];note='This berth changed. Chart a route from the updated position.';show();return;
        }
        $('dialog').close();
        for (const p of draft) advance(p);
        if (draft.length) $('hint').focus({preventScroll:true});
      });
      apply.id='plan-apply';apply.disabled=!draft.length;
      foot.append(back,apply); panel.append(foot);
      if (focus) {
        const next = document.getElementById(focus);
        (next && !next.disabled ? next : back.disabled ? $('close') : back).focus({preventScroll:true});
      }
    }
    show();
  }
  $('plan').onclick = planRoute;
  $('campaign').onclick = list;
  $('help').onclick = () => {
    const body = openDialog('Field guide');
    for (const copy of ['Read the target left to right, top row first. A filled check on a crate marks its correct spot.',
      'Press a circular hinge to turn the four crates touching it by a quarter turn. Its arrow is fixed. Neighboring hinges share two crates.',
      'Par is the fewest turns possible. Dock every crate before or on the turn limit. Undo and restart are free.',
      'Keys A, B and C turn the corresponding hinge. Z undoes the last turn. Tab and Enter operate every control.',
      'Your current berth, turn records and best solutions save on this browser. Replay a cleared berth one turn at a time.']) body.append(make('p','',copy));
  };
  $('close').onclick = ()=>$('dialog').close();
  $('replay').onclick = ()=>{helpPort=null;notice='';replayStep=0;render();$('hint').focus();};
  document.addEventListener('keydown',event=>{
    if ($('dialog').open || replayStep !== null || event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    const k = event.key.toUpperCase(), p = letters.indexOf(k);
    if (k.length === 1 && p >= 0 && p < level().signs.length) { event.preventDefault(); advance(p); }
    if (k === 'Z') { event.preventDefault(); undo(); }
  });
  render();
})();
