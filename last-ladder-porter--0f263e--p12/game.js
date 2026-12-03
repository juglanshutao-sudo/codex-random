'use strict';
const $ = id => document.getElementById(id);
const names = ['Ada', 'Kit', 'Noor', 'Otto', 'Bea', 'Finn'];
const shapes = ['◆', '●', '▲', '■', '✦', '⬟'];
const legacyKey = 'last-ladder-porter.1';
const prefix = 'last-ladder-porter.2.';
const key = (i, field) => prefix + i + '.' + field;
const lane = n => String.fromCharCode(65 + n);
const serial = n => String(n + 1).padStart(2, '0');
const empty = board => ({plan: [...board.default], history: [], tick: 0, done: false});
const validPlan = (plan, board) => Array.isArray(plan) && plan.length === board.rungs.length && plan.every(v => v === 0 || v === 1);
let index = 0, timer = null, storageOK = true, legacy = null;
let saves = CASES.map(empty);
const revisions = CASES.map(() => null);
function readItem(storage, name) {
  try { return window[storage].getItem(name); }
  catch { storageOK = false; return null; }
}
function writeItem(storage, name, value) {
  try { window[storage].setItem(name, value); return true; }
  catch { storageOK = false; return false; }
}
function unpack(value) {
  try { return JSON.parse(value); } catch { return null; }
}
function restore(i) {
  const raw = readItem('localStorage',key(i,'plan'));
  if (!storageOK) return;
  const v = unpack(raw) || legacy?.saves?.[i];
  const b = CASES[i], s = empty(b);
  if (v && validPlan(v.plan,b)) {
    s.plan = v.plan;
    s.history = Array.isArray(v.history) ? v.history.filter(p => validPlan(p,b)).slice(-64) : [];
    const limit = b.entries.length*b.rungs.length;
    if (Number.isInteger(v.tick) && v.tick>=0 && v.tick<=limit) s.tick=v.tick;
  }
  s.done = saves[i].done || legacy?.saves?.[i]?.done === true || readItem('localStorage',key(i,'completed')) === '1';
  saves[i] = s;
  revisions[i] = raw;
}
legacy = unpack(readItem('localStorage',legacyKey));
const initialIndex = readItem('sessionStorage',prefix+'index') ?? readItem('localStorage',prefix+'index') ?? legacy?.index;
if (Number.isInteger(Number(initialIndex)) && Number(initialIndex)>=0 && Number(initialIndex)<CASES.length) index=Number(initialIndex);
CASES.forEach((_,i) => restore(i));
writeItem('sessionStorage',prefix+'index',String(index));
function rememberPage() {
  writeItem('sessionStorage',prefix+'index',String(index));
  writeItem('localStorage',prefix+'index',String(index));
}
function persist(i) {
  const s = saves[i], b = CASES[i];
  if (s.tick === b.entries.length*b.rungs.length && traceRoute(b,s.plan).success) s.done = true;
  if (s.done) writeItem('localStorage',key(i,'completed'),'1');
  const raw = JSON.stringify({plan:s.plan,history:s.history,tick:s.tick});
  if (writeItem('localStorage',key(i,'plan'),raw)) revisions[i] = raw;
}
function editState(action) {
  const i = index, expectedRevision = revisions[i];
  function commit() {
    if (index !== i) return;
    if (storageOK && readItem('localStorage',key(i,'plan')) !== expectedRevision) {
      stop(); restore(i); announce('Another tab updated this service. Latest plan loaded; repeat your move.'); render(); return;
    }
    action();
    persist(i);
    render();
  }
  if (navigator.locks) return navigator.locks.request(key(i,'writer'),commit);
  commit();
}
window.addEventListener('storage', event => {
  if (!event.key?.startsWith(prefix) || event.key === prefix+'index') return;
  const i = Number(event.key.slice(prefix.length).split('.')[0]);
  if (!Number.isInteger(i) || !CASES[i]) return;
  if (i === index) { stop(); announce('Service updated in another tab.'); }
  restore(i); render();
});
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
let selectedRung = 0, selectedPair = 0;
function inspectMemory(board, state, recent, finished) {
  const select = $('memoryRung');
  select.innerHTML = board.rungs.map((l,i) => '<option value="'+i+'">R'+(i+1)+' · '+lane(l)+'–'+lane(l+1)+'</option>').join('');
  select.value = selectedRung;
  const visited = recent.filter(e=>e.rung===selectedRung);
  $('memoryRows').innerHTML = visited.map(e => '<tr><th scope="row">'+names[e.traveller]+'</th><td>'+lane(e.from)+' → '+lane(e.to)+'</td><td>'+arrow(e.before)+' / '+arrow(e.after)+'</td><td>'+(e.crossed?'Reversed':'Held')+'</td></tr>').join('');
  $('memoryTable').hidden = !visited.length;
  $('memoryEmpty').hidden = !!visited.length;
  $('swap').hidden = !finished;
  $('swapWait').hidden = finished;
  if (!finished) return;
  const control = $('pair');
  control.innerHTML = board.entries.slice(1).map((_,i)=>'<option value="'+i+'">'+names[i]+' ↔ '+names[i+1]+'</option>').join('');
  control.value = selectedPair;
  const {order,identities,witness} = compareNeighbours(board,state.plan,selectedPair);
  $('swapQueue').textContent = order.map(i=>names[i]).join(' → ');
  $('swappedRows').innerHTML = identities.map(p=>'<tr><th scope="row">'+names[p.id]+'</th><td>'+lane(p.actual)+'</td><td>'+lane(p.alternative)+'</td><td>'+(p.actual===p.alternative?'Same':'Changed')+'</td></tr>').join('');
  if (witness) {
    const {id,original,changed} = witness;
    $('witness').textContent = 'First changed crossing: '+names[id]+' approaches R'+(changed.rung+1)+' from '+lane(changed.from)+'. In the original queue the arrow points '+arrow(original.before)+' and '+names[id]+' exits this rung on '+lane(original.to)+'. In the swapped queue it points '+arrow(changed.before)+' and '+names[id]+' exits on '+lane(changed.to)+'.';
  } else {
    $('witness').textContent = 'Both travellers encounter the same crossing opportunities. Their reorder leaves all paths unchanged.';
  }
}
$('memoryRung').onchange = event => { selectedRung=Number(event.target.value); render(); };
$('pair').onchange = event => { selectedPair=Number(event.target.value); render(); };

function render() {
  const board = CASES[index], state = saves[index];
  const {events, arrivals, success} = traceRoute(board, state.plan);
  const recent = events.slice(0, state.tick), finished = state.tick === events.length;
  const arrived = Math.floor(state.tick / board.rungs.length);
  const bits = [...state.plan];
  for (const e of recent) bits[e.rung] = e.after;

  $('boardTitle').textContent = board.name;
  $('service').textContent = 'Nº ' + serial(index) + ' / ' + serial(CASES.length-1);
  $('phase').textContent = finished ? 'ARRIVED' : state.tick ? 'IN TRANSIT' : 'SETUP';
  $('boardSelect').innerHTML = CASES.map((b,i) => '<option value="' + i + '">' + serial(i) + ' · ' + b.name + (saves[i].done ? ' ✓' : '') + '</option>').join('');
  $('boardSelect').value = index;
  $('cost').textContent = state.plan.filter((v,r) => v !== board.default[r]).length;
  $('par').textContent = board.par;
  diagram(board, state, recent, bits);
  const last = recent.at(-1);
  const current = last?.traveller ?? 0;
  const ticketHolder = state.tick && state.tick % board.rungs.length === 0 && !finished ? current+1 : current;
  const prefixText = ticketHolder !== current ? 'Next: ' : '';
  const destination = prefixText + names[ticketHolder] + '’s ticket: ' + lane(board.entries[ticketHolder]) + ' → ' + lane(board.goals[ticketHolder]) + '.';
  $('readout').textContent = last ? lineText(last) + ' Arrow ' + arrow(last.before) + ' before, ' + arrow(last.after) + ' after. ' + destination :
    'First up: ' + names[0] + ', platform ' + lane(board.entries[0]) + ' to exit ' + lane(board.goals[0]) + '. Flip a rung to plan.';
  $('passengers').innerHTML = board.entries.map((a,i) => {
    const settled = i < arrived;
    const status = settled ? 'At ' + lane(arrivals[i]) + (arrivals[i] === board.goals[i] ? ' · matched' : ' · missed') : i === arrived ? state.tick % board.rungs.length ? 'In transit' : 'Next to depart' : 'Waiting';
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
    $('result').insertAdjacentHTML('beforeend','<button id="compareLaunch">Compare queue order</button>');
    $('compareLaunch').onclick = () => { $('inspection').open = true; $('pair').focus(); };
    if ($('next')) $('next').onclick = () => changeBoard(next);
  }
  inspectMemory(board,state,recent,finished);
  $('saveState').textContent = storageOK ? 'Local progress enabled' : 'Storage unavailable';
}
function changeBoard(to) {
  stop();
  index = to;
  selectedRung = 0;
  selectedPair = 0;
  restore(index);
  rememberPage();
  announce('');
  render();
}
function advance() {
  return editState(() => {
    const s = saves[index], b = CASES[index], limit = b.rungs.length*b.entries.length;
    s.tick = Math.min(limit, s.tick+1);
    if (s.tick >= limit) stop();
    announce('');
  });
}
$('switches').onclick = event => {
  const btn = event.target.closest('button');
  if (!btn || btn.disabled) return;
  const r = Number(btn.dataset.r);
  Promise.resolve(editState(() => {
    const s = saves[index];
    if (s.tick) return;
    s.history.push([...s.plan]); if (s.history.length > 64) s.history.shift();
    s.plan[r] = 1-s.plan[r]; announce('Rung ' + (r+1) + ' flipped.');
  })).then(() => $('switches').querySelector('[data-r="' + r + '"]')?.focus({preventScroll:true}));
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
$('back').onclick = () => editState(() => {stop(); saves[index].tick = Math.max(0, saves[index].tick-1); announce('');});
$('edit').onclick = () => editState(() => {stop(); saves[index].tick = 0; announce('Departure plan restored.');});
$('undo').onclick = () => editState(() => {const s=saves[index]; if (!s.tick && s.history.length) s.plan=s.history.pop(); announce('Last flip undone.');});
$('reset').onclick = () => editState(() => {stop(); const done=saves[index].done; saves[index]=empty(CASES[index]); saves[index].done=done; announce('Original departure plan restored.');});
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
