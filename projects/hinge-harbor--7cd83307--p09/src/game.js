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
    path.setAttribute('d','M5 15a9 9 0 1 1 17-5 M23 4l-1 7-6-3');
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
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved && num(saved.berth)) {
      progress.berth = saved.berth;
      levels.forEach((level, i) => {
        if (E.validRun(level,saved.runs?.[i])) progress.runs[i] = saved.runs[i];
        if (E.validRun(level,saved.best?.[i]) && E.boardAfter(level,saved.best[i]) === E.goal(level.signs.length + 1))
          progress.best[i] = saved.best[i];
      });
    }
  } catch { /* A blocked store or obsolete JSON falls back to a new session. */ }
  const level = () => levels[progress.berth];
  const moves = () => progress.runs[progress.berth] ??= [];
  let helpPort = null, notice = '', replayStep = null;
  function persist() {
    try { localStorage.setItem(key, JSON.stringify(progress)); }
    catch { memoryOnly = true; }
  }
  function setBerth(i) {
    progress.berth = i; replayStep = null; helpPort = null; notice = '';
    if ($('dialog').open) $('dialog').close();
    persist(); render();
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
    if (replayStep !== null || run.length >= l.limit || E.boardAfter(l,run) === finish) return;
    run.push(p); helpPort = null; notice = '';
    if (E.boardAfter(l,run) === finish && (!progress.best[progress.berth] || run.length < progress.best[progress.berth].length))
      progress.best[progress.berth] = [...run];
    persist(); render(true);
  }
  function undo() {
    if (replayStep !== null || !moves().length) return;
    moves().pop(); helpPort = null; notice = 'Last turn undone.'; persist(); render(true);
  }
  function restart() {
    if (replayStep !== null || !moves().length) return;
    progress.runs[progress.berth] = []; helpPort = null; notice = 'Berth restarted.'; persist(); render();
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
      control.append(directionIcon(sign),make('span','letter',letters[p]));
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
  persist(); render();
})();
