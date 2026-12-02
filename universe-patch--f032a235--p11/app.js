'use strict';
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pad = n => String(n).padStart(3,'0');
const number = n => String(n).padStart(2,'0');
const range = (a,b) => a === b ? pad(a) : pad(a) + '–' + pad(b);
const stateKey = 'universepatch.v1';
let project = Patch.clone(DEMO), universe = 1, address = 1, board, actions;
let undoStack = [];
let initialMessage = '';
try {
  const saved = localStorage.getItem(stateKey);
  if (saved) project = Patch.validate(JSON.parse(saved));
} catch {
  initialMessage = 'The local draft could not be read. Open a saved project to recover your work.';
}

function notice(message) {
  $('notice').textContent = message;
  $('notice').hidden = !message;
}
function persist() {
  try { localStorage.setItem(stateKey,JSON.stringify(project)); return ''; }
  catch { return ' Browser storage unavailable. Use Save project to keep your changes.'; }
}
function replace(next, message, activeUniverse = universe) {
  Patch.validate(next);
  undoStack.push(project);
  if (undoStack.length > 30) undoStack.shift();
  project = next;
  universe = Math.min(project.universes,activeUniverse);
  const warning = persist();
  render();
  notice(message + warning);
}
function download(name, data, type) {
  const url = URL.createObjectURL(new Blob([data],{type}));
  const anchor = document.createElement('a');
  anchor.href = url; anchor.download = name; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}
const stem = () => project.name.replace(/[^\p{L}\p{N}._-]+/gu,'-').replace(/^-+|-+$/g,'') || 'patch';
function stateOf(owners) {
  if (!owners.length) return 'free';
  if (owners.length > 1) return 'collision';
  if (owners[0].kind === 'reserve') return 'held';
  return owners[0].fixed ? 'locked' : 'used';
}

function selectAddress(target) {
  address = Math.min(512,Math.max(1,target));
  document.querySelector('#map .selected')?.classList.remove('selected');
  const cell = document.querySelector('[data-channel="' + address + '"]');
  cell.classList.add('selected');
  $('channel').value = address;
  const owners = board[address - 1];
  $('readout').innerHTML = '<strong>U' + number(universe) + ' / ' + pad(address) + '</strong>' +
    (owners.length ? owners.map(e => esc(e.id) + ' · ' + esc(e.label)).join(' / ') : 'Free channel') +
    (owners.length === 1 ? '<button id="editSelected">Edit record</button>' : '');
  if ($('editSelected')) $('editSelected').onclick = () => editor(owners[0]);
}

function printView() {
  const sheet = $('printSheet');
  sheet.replaceChildren();
  const data = Patch.inspect(project);
  if (!project.entries.length || data.pending.length || data.issues.length) {
    sheet.textContent = project.name + ' — Draft. Resolve pending addresses and overlaps before field handoff.';
    return;
  }
  let html = '<h1>' + esc(project.name) + '</h1><p>DMX patch sheet · ' + project.entries.length +
    ' records · Address ranges include both endpoints.</p>';
  const ordered = Patch.handoff(project);
  for (const u of new Set(ordered.map(e=>e.universe))) {
    html += '<h2>Universe ' + number(u) + '</h2><table><thead><tr><th>ID</th><th>Address</th><th>CH</th><th>Mode / purpose</th><th>Position</th><th>State</th></tr></thead><tbody>';
    for (const e of ordered.filter(e=>e.universe === u)) {
      html += '<tr><td>' + esc(e.id) + '</td><td>' + range(e.start,Patch.end(e)) + '</td><td>' +
        e.size + '</td><td>' + esc(e.label) + '</td><td>' + esc(e.location) + '</td><td>' +
        (e.kind === 'reserve' ? 'Reserved' : e.fixed ? 'Fixed' : 'Patched') + '</td></tr>';
    }
    html += '</tbody></table>';
  }
  sheet.innerHTML = html;
}

function render() {
  $('projectName').textContent = project.name;
  document.title = project.name + ' · Universe Patch';
  const fixtures = project.entries.filter(e=>e.kind === 'fixture').length;
  $('summary').textContent = fixtures + ' fixtures  ·  ' + (project.entries.length - fixtures) +
    ' reservations  ·  ' + project.universes + (project.universes === 1 ? ' universe' : ' universes');
  $('uNum').textContent = number(universe);
  $('universe').innerHTML = Array.from({length:project.universes},(_,i)=>
    '<option value="' + (i+1) + '">U ' + number(i+1) + '</option>').join('') +
    (project.universes < 64 ? '<option value="add">+ Add universe</option>' : '');
  $('universe').value = universe;
  $('undo').disabled = !undoStack.length;
  board = Patch.slots(project.entries,universe);
  const gaps=Patch.freeRuns(board);
  $('gap-summary').textContent=gaps.length+' free range'+(gaps.length===1?'':'s')+' · longest '+Math.max(0,...gaps.map(g=>g.size))+' ch';
  $('free-ranges').replaceChildren();
  for(const gap of gaps){
    const button=document.createElement('button');button.type='button';
    button.textContent=range(gap.start,gap.start+gap.size-1)+' · '+gap.size+' ch';
    button.onclick=()=>{selectAddress(gap.start);$('map').focus();};
    $('free-ranges').append(button);
  }
  const free = board.filter(owners => !owners.length).length;
  $('stats').textContent = (512-free) + ' occupied  /  ' + free + ' free  /  512 channels';
  let matrix = '';
  for (let row = 0; row < 16; row++) {
    matrix += '<div class="matrixrow"><span class="rownum">' + pad(row*32+1) + '</span><div class="cells">';
    for (let column=0; column<32; column++) {
      const index = row*32 + column;
      matrix += '<span class="cell ' + stateOf(board[index]) + '" data-channel="' + (index+1) + '" aria-hidden="true"></span>';
    }
    matrix += '</div></div>';
  }
  $('map').innerHTML = matrix;
  selectAddress(address);
  const visible = project.entries.filter(e => e.universe === universe);
  $('records').innerHTML = visible.length ? visible.map((e,i) =>
    '<button class="regline" data-record="' + i + '"><span class="rid">' + esc(e.id) + '</span><span><span class="model">' +
    esc(e.label) + '</span><small>' + esc(e.location) + '</small></span><span class="addr ' + (e.start === null ? 'pending':'') + '">' +
    (e.start === null ? 'Pending' : range(e.start,Patch.end(e))) + '</span></button>').join('') :
    '<p class="empty">This universe is empty. Add a fixture or reserve an address range.</p>';
  $('records').onclick = event => {
    const row = event.target.closest('[data-record]');
    if (row) editor(visible[Number(row.dataset.record)]);
  };
  const diag = Patch.inspect(project);
  const ready = !diag.issues.length && !diag.pending.length && project.entries.length > 0;
  const blockers = $('handoffStatus');
  blockers.replaceChildren();
  const addIssue = (prefix, id) => {
    const record = project.entries.find(e => e.id === id);
    const button = document.createElement('button');
    button.className = 'locate';
    button.textContent = prefix + ' · U' + number(record.universe) + ' / ' + id;
    button.onclick = () => locateRecord(record);
    blockers.append(button);
  };
  for (const c of diag.issues) {
    const label = document.createElement('span');
    label.textContent = 'Overlap U' + c.universe + '/' + range(c.start,c.end) + ' ';
    blockers.append(label);
    for (const id of c.ids) addIssue('Edit', id);
  }
  for (const id of diag.pending) addIssue('Pending', id);
  if (ready || !project.entries.length) blockers.textContent = ready ?
    'All universes checked. The field sheet includes fixtures and reservations.' :
    'Add the first fixture or reservation to prepare a sheet.';
  $('csv').disabled = $('print').disabled = !ready;
  $('preview').disabled = !project.entries.length;
  printView();
}

function locateRecord(record) {
  universe = record.universe;
  address = record.start ?? 1;
  render();
  const row = project.entries.filter(e => e.universe === universe).indexOf(record);
  document.querySelector('[data-record="' + row + '"]').focus();
  editor(record);
}
$('jump').onsubmit = event => {
  event.preventDefault();
  selectAddress(Number($('channel').value));
};

function openDialog(title, body, buttons, submit) {
  $('dialogTitle').textContent = title;
  $('dialogBody').innerHTML = body;
  $('dialogActions').innerHTML = buttons;
  $('formError').hidden = true;
  actions = submit;
  $('dialog').showModal();
}
const cancel = '<button type="button" data-cancel>Cancel</button>';
const confirmButton = text => '<button type="submit" class="primary">' + text + '</button>';
$('form').onsubmit = event => {
  event.preventDefault();
  try { actions(); }
  catch (err) { $('formError').textContent = err.message; $('formError').hidden = false; }
};
$('close').onclick = () => $('dialog').close();
$('dialogActions').onclick = e => { if (e.target.closest('[data-cancel]')) $('dialog').close(); };
function editor(original, kind = 'fixture') {
  const e = original || {kind,id:'',label:'',location:'',universe,size:1,start:kind === 'reserve' ? address : null,fixed:kind === 'reserve'};
  const reserve = e.kind === 'reserve';
  const opts = Array.from({length:project.universes},(_,i)=>'<option value="' + (i+1) + '"' +
    (i+1 === e.universe ? ' selected' : '') + '>U ' + number(i+1) + '</option>').join('');
  const textInput = (label,id,value,max,wide=false) => '<label class="' + (wide ? 'wide' : '') + '">' + label +
    '<input id="' + id + '" required maxlength="' + max + '" value="' + esc(value) + '"></label>';
  const body = '<div class="fields">' + textInput('ID','eid',e.id,60) +
    '<label>Universe<select id="eu">' + opts + '</select></label>' +
    textInput(reserve?'Reservation purpose':'Model & mode','elabel',e.label,160,true) +
    textInput('Position','epos',e.location,160,true) +
    '<label>Footprint (channels)<input type="number" id="esize" min="1" max="512" required value="' + e.size + '"></label>' +
    '<label>Start address<input id="estart" min="1" max="512" type="number" placeholder="Pending" ' +
    (reserve ? 'required ' : '') + 'value="' + (e.start ?? '') + '"></label>' +
    (reserve ? '' : '<label class="wide check"><input type="checkbox" id="efixed" ' + (e.fixed?'checked':'') + '> Fix this address</label>') + '</div>';
  openDialog((original?'Edit ':'Add ') + (reserve?'reservation':'fixture'),body,
    (original?'<button type="button" class="delete" id="deleteRecord">Remove</button>':'') + cancel + confirmButton('Save record'),()=>{
    const record = {kind:e.kind,id:$('eid').value.trim(),label:$('elabel').value.trim(),location:$('epos').value.trim(),
      universe:Number($('eu').value),size:Number($('esize').value),start:$('estart').value === '' ? null : Number($('estart').value),
      fixed:reserve || $('efixed').checked};
    const next = Patch.clone(project);
    if (original) next.entries[project.entries.indexOf(original)] = record;
    else next.entries.push(record);
    replace(next,'Saved ' + record.id + '.',record.universe);
    if (record.start) selectAddress(record.start);
    $('dialog').close();
  });
  if (original) $('deleteRecord').onclick = () => {
    const next = Patch.clone(project);
    next.entries.splice(project.entries.indexOf(original),1);
    replace(next,'Removed ' + e.id + '. Undo restores the record.');
    $('dialog').close();
  };
}
$('add').onclick = () => editor(null);
$('reserve').onclick = () => editor(null,'reserve');
$('map').onclick = e => {
  const cell = e.target.closest('[data-channel]');
  if (cell) { selectAddress(Number(cell.dataset.channel)); $('map').focus({preventScroll:true}); }
};
$('map').onkeydown = e => {
  const delta = {ArrowLeft:-1,ArrowRight:1,ArrowUp:-32,ArrowDown:32};
  if (e.key in delta) {e.preventDefault();selectAddress(address+delta[e.key]);}
  else if (e.key === 'Home' || e.key === 'End') {e.preventDefault();selectAddress(e.key === 'Home'?1:512);}
  else if (e.key === 'Enter' && board[address-1].length === 1) { e.preventDefault(); editor(board[address-1][0]); }
};
$('universe').onchange = e => {
  address = 1;
  if (e.target.value === 'add') {
    const next = Patch.clone(project); next.universes++;
    replace(next,'Added universe ' + number(next.universes) + '.',next.universes);
  } else { universe = Number(e.target.value); render(); }
};
$('preview').onclick=()=>preview(false);
function preview(retry){
  let proposal;
  try { proposal = Patch.propose(project,retry); }
  catch (err) {
    const ids = err.recordIds || [];
    const links = ids.map((id, i) => '<button type="button" data-locate="' + i + '">Edit ' + esc(id) + '</button>').join('');
    const retryButton=err.canRetry?'<button type="button" id="retry" class="primary">Try other gap assignments</button>':'';
    openDialog('Allocation blocked','<p class="diagnosis">' + esc(err.message) + '</p>' + links,cancel+retryButton,()=>{});
    if($('retry'))$('retry').onclick=()=>{$('dialog').close();preview(true);};
    for (const button of $('dialogBody').querySelectorAll('[data-locate]')) {
      button.onclick = () => {
        $('dialog').close();
        locateRecord(project.entries.find(e => e.id === ids[Number(button.dataset.locate)]));
      };
    }
    return;
  }
  const moves = proposal.moves;
  const content = moves.length ? '<p class="note">Fixed addresses and clear existing patches stay in place.</p>' +
    moves.map(m=>'<div class="diff"><b>' + esc(m.id) + ' · U' + number(m.universe) + '</b><span>' +
      (m.old === null?'Pending':pad(m.old)) + ' → ' + range(m.start,m.end) + '</span></div>').join('') :
    '<p>All records already have clear addresses.</p>';
  openDialog(retry?'Recovered allocation':'Allocation preview',content,cancel + (moves.length ? confirmButton('Apply ' + moves.length + (moves.length===1?' change':' changes')):''),
    ()=>{ if (moves.length) replace(proposal.project,'Applied ' + moves.length + ' address changes.'); $('dialog').close(); });
}
$('undo').onclick = () => {
  if (!undoStack.length) return;
  project = undoStack.pop(); universe = Math.min(universe,project.universes);
  const warning = persist(); render(); notice('Restored previous project state.' + warning);
};
$('rename').onclick = () => openDialog('Rename production','<div class="fields"><label class="wide">Production name<input id="pname" maxlength="120" required value="' +
  esc(project.name) + '"></label></div>',cancel+confirmButton('Rename'),()=>{
  const next=Patch.clone(project); next.name=$('pname').value.trim(); replace(next,'Renamed production.'); $('dialog').close();
});
$('new').onclick = () => openDialog('New production','<div class="fields"><label class="wide">Production name<input id="pname" required maxlength="120" placeholder="Untitled production"></label></div><p class="note">Save a project file to keep the current production.</p>',cancel+confirmButton('Create project'),()=>{
  replace({version:1,name:$('pname').value.trim(),universes:1,entries:[]},'Created an empty production.',1);
  selectAddress(1); $('dialog').close();
});
$('open').onclick = () => $('file').click();
$('file').onchange = async () => {
  const file = $('file').files[0]; if (!file) return;
  try {
    if (file.size > 8_000_000) throw Error('Project file exceeds 8 MB.');
    const next = Patch.validate(JSON.parse(await file.text()));
    replace(next,'Opened ' + file.name + '.',1); selectAddress(1);
  } catch (err) { notice('Could not open file. ' + err.message); }
  finally { $('file').value = ''; }
};
$('save').onclick = () => download(stem()+'.patch.json',JSON.stringify(project,null,2)+'\n','application/json');
$('csv').onclick = () => download(stem()+'.csv',Patch.csv(project),'text/csv;charset=utf-8');
$('print').onclick = () => window.print();
render(); notice(initialMessage);
