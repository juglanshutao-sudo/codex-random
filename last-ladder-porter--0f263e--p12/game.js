'use strict';
const $ = id => document.getElementById(id);
const names = ['Ada', 'Kit', 'Noor', 'Otto', 'Bea', 'Finn'];
const shapes = ['◆', '●', '▲', '■', '✦', '⬟'];
const key = 'last-ladder-porter.1';
const lane = n => String.fromCharCode(65 + n);
const serial = n => String(n + 1).padStart(2, '0');
const empty = board => ({plan: [...board.default], history: [], tick: 0, done: false});
const validPlan = (plan, board) => Array.isArray(plan) && plan.length === board.rungs.length && plan.every(v => v === 0 || v === 1);
let index = 0, timer = null, storageOK = true;
let saves = CASES.map(empty);
try {
  const saved = JSON.parse(localStorage.getItem(key));
  if (saved && saved.version === 1 && Array.isArray(saved.saves)) {
    saves = CASES.map((board, i) => {
      const v = saved.saves[i];
      if (!v || !validPlan(v.plan, board)) return empty(board);
      const limit = board.rungs.length * board.entries.length;
      return {plan: v.plan, history: Array.isArray(v.history) ? v.history.filter(p => validPlan(p, board)).slice(-64) : [],
        tick: Number.isInteger(v.tick) && v.tick >= 0 && v.tick <= limit ? v.tick : 0, done: v.done === true};
    });
    if (Number.isInteger(saved.index) && saved.index >= 0 && saved.index < CASES.length) index = saved.index;
  }
} catch (error) { storageOK = error.name !== 'SecurityError'; }
function store() {
  try {
    localStorage.setItem(key, JSON.stringify({version: 1, index, saves}));
    storageOK = true;
  } catch { storageOK = false; }
  $('saveState').textContent = storageOK ? 'Saved on this device' : 'Storage unavailable';
}
function stop() { clearInterval(timer); timer = null; }
function announce(msg) { $('notice').textContent = msg; }
function arrow(n) { return n ? '←' : '→'; }
function lineText(e) {
  const m = CASES[index], l = m.rungs[e.rung];
  const action = e.crossed ? 'crossed and reversed the arrow' : e.from === l || e.from === l + 1 ? 'passed its head' : 'passed on another track';
  return names[e.traveller] + ' · R' + (e.rung + 1) + ' · ' + lane(e.from) + ' → ' + lane(e.to) + ' · ' + action + '.';
}
function line(x1, y1, x2, y2, color, width, extra = '') {
  return '<line x1="' + x1 + '" y1="' + y1 + '" x2="' + x2 + '" y2="' + y2 + '" stroke="' + color + '" stroke-width="' + width + '" vector-effect="non-scaling-stroke" ' + extra + '/>';
}
function diagram(board, state, recent, bits) {
  const h = Math.max(236, 100 + board.rungs.length * 49);
  const x = n => 15 + 72 * n / (board.width - 1);
  const y = n => (n + 1) * (h - 68) / (board.rungs.length + 1) + 34;
  const pos = (a, b) => 'left:' + a + '%;top:' + b + 'px';
  $('trackArea').style.height = h + 'px';
  $('rails').setAttribute('viewBox', '0 0 100 ' + h);
  let tracks = '', signs = '<span class="edgeWord" style="top:24px">IN</span><span class="edgeWord" style="top:' + (h-24) + 'px">OUT</span>';
  for (let i = 0; i < board.width; i++) {
    tracks += line(x(i), 30, x(i), h-28, '#768f7e', 6) + line(x(i), 30, x(i), h-28, '#244139', 2);
    signs += '<span class="terminal" style="' + pos(x(i),24) + '">' + lane(i) + '</span><span class="terminal bottom" style="' + pos(x(i),h-24) + '">' + lane(i) + '</span>';
  }
  let controls = '';
  board.rungs.forEach((l, r) => {
    const v = bits[r], entry = lane(l+v), dest = lane(l+1-v);
    tracks += line(x(l), y(r), x(l+1), y(r), '#a1b49d', 3);
    signs += '<span class="rowTag" style="top:' + y(r) + 'px">R' + (r+1) + '</span>';
    controls += '<button data-r="' + r + '" class="rung ' + (bits[r] !== board.default[r] ? 'changed ' : '') +
      (recent.at(-1)?.rung === r ? 'last' : '') + '" style="' + pos((x(l)+x(l+1))/2,y(r)) + '"' +
      (state.tick || timer ? ' disabled' : '') + ' aria-label="Rung ' + (r+1) + ', ' + entry + ' to ' + dest + '"><span>' + arrow(v) + '</span></button>';
  });
  if (recent.length) {
    const who = recent.at(-1).traveller;
    const sequence = recent.filter(e => e.traveller === who);
    const route = ['M', x(sequence[0].from), 24];
    for (const e of sequence) route.push('V', y(e.rung), 'H', x(e.to));
    const end = sequence.at(-1);
    const bottom = end.rung === board.rungs.length-1;
    if (bottom) route.push('V', h-24);
    tracks += '<path d="' + route.join(' ') + '" fill="none" stroke="#ffae6e" stroke-width="4" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>';
    if (!bottom) signs += '<span class="marker" style="' + pos(x(end.to), y(end.rung)) + '">' + shapes[who] + '</span>';
    else signs += '<span class="terminal active" style="' + pos(x(end.to), h-24) + '">' + lane(end.to) + '</span>';
  }
  $('rails').innerHTML = tracks;
  $('terminals').innerHTML = signs;
  $('switches').innerHTML = controls;
}
function render() {
  const board = CASES[index], state = saves[index];
  const {events, arrivals, success} = traceRoute(board, state.plan);
  const recent = events.slice(0, state.tick), finished = state.tick === events.length;
  const arrived = Math.floor(state.tick / board.rungs.length);
  const bits = [...state.plan];
  for (const e of recent) bits[e.rung] = e.after;
  if (finished && success) state.done = true;
  $('boardTitle').textContent = board.name;
  $('service').textContent = 'Nº ' + serial(index) + ' / ' + serial(CASES.length-1);
  $('phase').textContent = finished ? 'ARRIVED' : state.tick ? 'IN TRANSIT' : 'SETUP';
  $('boardSelect').innerHTML = CASES.map((b,i) => '<option value="' + i + '">' + serial(i) + ' · ' + b.name + (saves[i].done ? ' ✓' : '') + '</option>').join('');
  $('boardSelect').value = index;
  $('cost').textContent = state.plan.filter((v,r) => v !== board.default[r]).length;
  $('par').textContent = board.par;
  diagram(board, state, recent, bits);
  $('readout').textContent = recent.length ? lineText(recent.at(-1)) :
    'First up: ' + names[0] + ', platform ' + lane(board.entries[0]) + ' to exit ' + lane(board.goals[0]) + '. Flip a rung to plan.';
  $('passengers').innerHTML = board.entries.map((a,i) => {
    const settled = i < arrived;
    const status = settled ? 'At ' + lane(arrivals[i]) + (arrivals[i] === board.goals[i] ? ' · matched' : ' · missed') : i === arrived ? 'Next to arrive' : 'Waiting';
    return '<div class="person ' + (i === arrived ? 'current' : '') + '"><span class="stamp" aria-hidden="true">' + shapes[i] +
      '</span><div><b>' + names[i] + '</b><small>' + status + '</small></div><div class="trip"><small>FROM → TO</small>' + lane(a) + ' → ' + lane(board.goals[i]) + '</div></div>';
  }).join('');
  $('total').textContent = state.tick + ' / ' + events.length;
  $('events').innerHTML = recent.map(e => '<li>' + lineText(e) + '</li>').join('') || '<li>No rungs passed yet.</li>';
  $('run').textContent = timer ? 'Pause' : state.tick ? 'Continue' : 'Run service';
  $('run').disabled = finished;
  $('step').disabled = finished || !!timer;
  $('back').disabled = !state.tick;
  $('edit').disabled = !state.tick;
  $('undo').disabled = !!state.tick || !state.history.length || !!timer;
  $('hint').disabled = !!state.tick || !!timer;
  $('reset').disabled = !state.tick && !state.history.length && state.plan.every((v, i) => v === board.default[i]);
  $('result').innerHTML = '';
  if (finished) {
    const count = arrivals.filter((v,i) => v === board.goals[i]).length;
    const complete = saves.filter(s => s.done).length;
    const next = index < CASES.length-1 ? index+1 : saves.findIndex(s=>!s.done);
    $('result').innerHTML = '<strong>' + (success ? complete === CASES.length ? 'All eight services complete' : 'Service complete' : 'Missed connection') +
      '</strong><p>' + count + ' of ' + arrivals.length + ' passengers at their assigned exits. ' + (success ? complete + ' / 8 services complete.' : 'Rewind to inspect, or edit your plan.') +
      '</p>' + (success && next >= 0 ? '<button id="next" class="primary">Next service →</button>' : '');
    if ($('next')) $('next').onclick = () => changeBoard(next);
  }
  store();
}
function changeBoard(to) { stop(); index = to; announce(''); render(); }
function advance() {
  const s = saves[index], b = CASES[index], limit = b.rungs.length*b.entries.length;
  s.tick = Math.min(limit, s.tick+1);
  if (s.tick >= limit) stop();
  announce(''); render();
}
$('switches').onclick = event => {
  const btn = event.target.closest('button');
  if (!btn || btn.disabled) return;
  const s = saves[index], r = Number(btn.dataset.r);
  s.history.push([...s.plan]); if (s.history.length > 64) s.history.shift();
  s.plan[r] = 1-s.plan[r]; announce('Rung ' + (r+1) + ' flipped.'); render();
  $('switches').querySelector('[data-r="' + r + '"]').focus({preventScroll:true});
};
$('switches').onkeydown = e => {
  if (!['ArrowDown','ArrowUp'].includes(e.key)) return;
  e.preventDefault();
  const buttons = [...$('switches').querySelectorAll('button')], n = buttons.indexOf(e.target);
  buttons[(n + (e.key === 'ArrowDown' ? 1 : buttons.length-1)) % buttons.length].focus();
};
$('step').onclick = advance;
$('run').onclick = () => {
  if (timer) {stop(); render(); return;}
  timer = setInterval(advance, 620); advance();
};
$('back').onclick = () => {stop(); saves[index].tick = Math.max(0, saves[index].tick-1); announce(''); render();};
$('edit').onclick = () => {stop(); saves[index].tick = 0; announce('Departure plan restored.'); render();};
$('undo').onclick = () => {const s=saves[index]; s.plan=s.history.pop(); announce('Last flip undone.'); render();};
$('reset').onclick = () => {stop(); const done=saves[index].done; saves[index]=empty(CASES[index]); saves[index].done=done; announce('Original departure plan restored.'); render();};
$('hint').onclick = () => {
  const b = CASES[index], p = saves[index].plan, best = nearestPlan(b,p);
  const r = best.findIndex((v,i)=>v!==p[i]); announce(r < 0 ? 'The arrows are ready. Run this service.' : 'Flip rung ' + (r+1) + ' to move one change closer.');
};
$('boardSelect').onchange = event => changeBoard(Number(event.target.value));
$('rules').onclick = () => {stop(); render(); $('help').showModal();};
$('export').onclick = () => {
  const board = CASES[index], s = saves[index], {events,arrivals,success} = traceRoute(board,s.plan);
  const output = {format:'porter-log/1',service:index+1,name:board.name,trackLabels:Array.from({length:board.width},(_,i)=>lane(i)),
    rungs:board.rungs.map(left=>[lane(left),lane(left+1)]),departureArrows:s.plan.map(arrow),
    passengers:board.entries.map((n,i)=>({name:names[i],from:lane(n),target:lane(board.goals[i]),actual:(i+1)*board.rungs.length<=s.tick?lane(arrivals[i]):null})),
    step:s.tick, total:events.length, result:s.tick===events.length?(success?'matched':'missed'):'unfinished',
    events:events.slice(0,s.tick).map(e=>({name:names[e.traveller],rung:e.rung+1,from:lane(e.from),to:lane(e.to),before:arrow(e.before),after:arrow(e.after),crossed:e.crossed}))};
  const u = URL.createObjectURL(new Blob([JSON.stringify(output,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a'); a.href=u; a.download='porter-service-'+serial(index)+'.json'; a.click(); setTimeout(()=>URL.revokeObjectURL(u),1000);
};
render();
