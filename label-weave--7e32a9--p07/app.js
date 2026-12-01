'use strict';
const weave = window.LabelWeave;
const $ = id => document.getElementById(id);
const EXAMPLE = [
  '0.4\t4.65\tOpening narration',
  '1.1\t2.26\tgarden gate',
  '2.55\t3.5\tfootstep detail',
  '3.7\t5.23\tstreet fades in',
  '5.5\t8.73\tGuest reply',
  '6.32\t7.49\t“Morning light”',
  '8.7\t8.7\tedit click',
  '8.7\t8.7\tdesk cue',
  '\\\t-1\t4400',
  '9.15\t11.4\tClosing narration',
  '10.05\t10.05\tbackground bell',
  '11.55\t12\tRoom tone tail',
].join('\n');
const nfmt = new Intl.NumberFormat('en-US',{maximumSignificantDigits:5,useGrouping:false});
const fullNumber = n => String(n);
const showText = e => e.text || 'Empty label';
const clipLabel = e => showText(e).length > 160 ? showText(e).slice(0, 160) + '…' : showText(e);
const MIB = 1024 * 1024;
// JSON can expand one source byte to six. Allow room for generated metadata.
const LABEL_MIB = 5;
const PROJECT_MIB = 40;
let current;
let selected;
let fileRequest = 0;
let tiers;
let destinations;
let view;

function node(tag,text) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  return e;
}

function status(message) {
  $('error').hidden = true;
  $('status').textContent = message;
}

function fail(error, anchor = document.querySelector('.source')) {
  anchor.after($('error'));
  $('error').textContent = error.message;
  $('error').hidden = false;
}

function load(p) {
  current = p;
  view = null;
  selected = null;
  render();
  status(`Loaded ${p.filename}.`);
}

function render() {
  tiers = weave.layout(current);
  destinations = new Map(tiers.flatMap(t => t.entries.map(e => [e.id,t])));
  $('workspace').hidden = false;
  $('filename').textContent = current.filename;
  const intervalCount = tiers.filter(t => t.type === 'I').length;
  $('summary').textContent = `${current.labels.length} labels · ${intervalCount} interval ${intervalCount === 1 ? 'tier' : 'tiers'} · ${tiers.length - intervalCount} point ${tiers.length - intervalCount === 1 ? 'tier' : 'tiers'}`;
  $('grid-end').value = String(current.end);
  renderTimeline();
  renderRows();
  selectLabel(selected);
}

function renderTimeline() {
  const {left,width} = view || {left:0,width:current.end};
  const right = view ? Math.min(current.end,left+width) : current.end;
  const fraction = t => ((t-left)/width)*100;
  $('focus-label').disabled = selected === null;
  $('show-all').hidden = view === null;
  $('pan-control').hidden = view === null;
  $('view-range').textContent = view
    ? nfmt.format(left) + '–' + nfmt.format(right) + ' s shown'
    : 'Full time range';
  const ruler = node('div');
  ruler.className = 'ruler';
  const axis = node('div');
  axis.className = 'axis';
  ruler.append(node('span','Time (s)'),axis);
  for (let i=0;i<=6;i++) {
    const tick = node('span');
    tick.className = 'tick';
    tick.style.left = (i/6*100) + '%';
    tick.append(node('span',nfmt.format(left+width*(i/6))));
    axis.append(tick);
  }
  $('timeline').replaceChildren(ruler);
  for (const t of tiers) {
    const lane = node('div');
    lane.className = 'lane';
    const name = node('span',t.name);
    name.className = 'lane-name';
    const track = node('div');
    track.className = 'track';
    for (const e of t.entries) {
      if (t.type === 'P' && (e.start < left || e.start > right)) continue;
      if (t.type === 'I' && (e.end <= left || e.start >= right)) continue;
      const mark = node('button',t.type === 'I' ? clipLabel(e) : '');
      mark.type = 'button';
      mark.className = 'mark' + (t.type === 'P' ? ' point' : '');
      mark.dataset.mark = e.id;
      mark.setAttribute('aria-label',`Inspect label ${e.id}: ${clipLabel(e)}`);
      mark.setAttribute('aria-pressed',String(e.id === selected));
      mark.title = `${clipLabel(e)} · ${fullNumber(e.start)}–${fullNumber(e.end)} s`;
      mark.style.left = fraction(Math.max(left,e.start)) + '%';
      if (t.type === 'I') {
        mark.style.width = ((Math.min(right,e.end) - Math.max(left,e.start)) / width * 100) + '%';
      }
      mark.addEventListener('click',() => selectLabel(e.id, true));
      track.append(mark);
    }
    lane.append(name,track);
    $('timeline').append(lane);
  }
}

function renderRows() {
  $('labels').replaceChildren();
  const fragment = document.createDocumentFragment();
  for (const e of current.labels) {
    const row = node('tr');
    row.dataset.row = e.id;
    const action = node('button',clipLabel(e));
    action.type = 'button';
    action.setAttribute('aria-label',`Select label ${e.id}: ${clipLabel(e)}`);
    action.addEventListener('click',() => selectLabel(e.id,true));
    const cell = node('td');
    cell.append(action);
    row.append(node('td',e.line),cell,node('td',`${fullNumber(e.start)} → ${fullNumber(e.end)}`),node('td',destinations.get(e.id).name));
    fragment.append(row);
  }
  $('labels').append(fragment);
  updateScrollCue();
}

function selectLabel(id, interactive = false) {
  if (selected) {
    document.querySelector(`[data-mark="${selected}"]`)?.setAttribute('aria-pressed','false');
    document.querySelector(`[data-row="${selected}"]`)?.classList.remove('selected');
  }
  selected = id;
  $('detail-prompt').hidden = id !== null;
  $('inspector').hidden = id === null;
  $('focus-label').disabled = id === null;
  if (id === null) return;
  const label = current.labels[id-1];
  const currentTier = destinations.get(id);
  document.querySelector(`[data-mark="${id}"]`)?.setAttribute('aria-pressed','true');
  document.querySelector(`[data-row="${id}"]`).classList.add('selected');
  $('selected-label').textContent = showText(label);
  $('selected-time').textContent = `Line ${label.line} · ${fullNumber(label.start)}${currentTier.type === 'I' ? '–'+fullNumber(label.end) : ''} s`;
  const hz = n => n === -1 ? 'undefined' : `${n} Hz`;
  $('selected-frequency').textContent = label.frequency ? `Frequency bounds: ${label.frequency.map(hz).join(' / ')}` : '';
  const peers = tiers.filter(t => t.type === currentTier.type);
  const present = new Set(peers.map(t => t.key));
  let newId = 1;
  while (present.has(currentTier.type+newId)) newId++;
  $('destination').replaceChildren(...peers.map(t => new Option(t.name,t.key)),
    new Option('New tier',currentTier.type+newId));
  $('destination').value = currentTier.key;
  $('tier-name').value = current.names[currentTier.key] || '';
  if (interactive) {
    status(`Selected label ${id}: ${showText(label)}.`);
    if (window.matchMedia('(max-width: 640px)').matches) $('inspect-title').scrollIntoView({block:'center'});
  }
}

const tableFrame = document.querySelector('.table-frame');
function updateScrollCue() {
  $('label-scroll').hidden = tableFrame.scrollHeight <= tableFrame.clientHeight + 1;
  const remaining = tableFrame.scrollHeight - tableFrame.clientHeight - tableFrame.scrollTop;
  $('label-scroll').textContent = (remaining > 2 ? 'Scroll for more labels' : 'End of labels') +
    ' · ' + current.labels.length + ' total';
}
tableFrame.addEventListener('scroll',updateScrollCue);
new ResizeObserver(() => {
  if (current) updateScrollCue();
}).observe(tableFrame);

$('focus-label').addEventListener('click',() => {
  if (selected === null) return;
  const entry = current.labels[selected-1];
  const duration = entry.end-entry.start;
  const width = Math.min(current.end*.8,Math.max(current.end/12,duration*1.55));
  if (width <= 0 || width === current.end) return;
  const left = Math.max(0,Math.min(current.end-width,entry.start+duration/2-width/2));
  view = {left,width};
  $('pan').value = Math.round(left/(current.end-width)*1000);
  renderTimeline();
});
$('show-all').addEventListener('click',() => {
  view = null;
  renderTimeline();
});
$('pan').addEventListener('input',() => {
  if (!view) return;
  view = {...view,left:Number($('pan').value)/1000*(current.end-view.width)};
  renderTimeline();
});

$('input-file').addEventListener('change',async event => {
  const input = event.target;
  if (!input.files.length) return;
  const f = input.files[0];
  input.value = '';
  const request = ++fileRequest;
  try {
    const isProject = /\.json$/iu.test(f.name);
    const limit = isProject ? PROJECT_MIB : LABEL_MIB;
    if (f.size > limit * MIB) {
      throw Error('Choose a ' + (isProject ? 'project' : 'label') + ' file up to ' + limit + ' MiB.');
    }
    const buffer = await f.arrayBuffer();
    if (request !== fileRequest) return;
    const data = new TextDecoder('utf-8',{fatal:true}).decode(buffer);
    load(isProject ? weave.reopen(data) : weave.project(f.name,weave.parse(data)));
  } catch (error) {
    if (request === fileRequest) fail(error);
  }
});
$('sample').addEventListener('click',() => {
  ++fileRequest;
  load(weave.project('radio-desk-labels.txt',weave.parse(EXAMPLE)));
});
$('destination').addEventListener('change',() => {
  $('tier-name').value = current.names[$('destination').value] || '';
});
$('apply').addEventListener('click',() => {
  const key = $('destination').value;
  try {
    current = weave.edit(current,{assign:{[selected]:key},names:{[key]:$('tier-name').value.trim()}});
    render();
    status(`Label moved to ${destinations.get(selected).name}.`);
  } catch (error) {
    fail(error,$('apply'));
  }
});
$('set-end').addEventListener('click',() => {
  try {
    current = weave.edit(current,{end:$('grid-end').valueAsNumber});
    view = null;
    render();
    status(`Grid end set to ${current.end} seconds.`);
  } catch (error) {
    fail(error,$('timeline-title').parentElement.parentElement);
  }
});

function download(data,extension,type) {
  const url = URL.createObjectURL(new Blob([data],{type}));
  const link = node('a');
  link.href = url;
  const base = current.filename.replace(/\.[^.]*$/u,'').replace(/[^\p{L}\p{N}_.-]+/gu,'-').slice(0,100);
  link.download = (base || 'labels') + extension;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
  status(`Exported ${link.download}.`);
}
$('textgrid').addEventListener('click',() => download(weave.textGrid(current),'.TextGrid','text/plain;charset=utf-8'));
$('csv').addEventListener('click',() => download(weave.audit(current),'.csv','text/csv;charset=utf-8'));
$('save').addEventListener('click',() => {
  const json = JSON.stringify(current,null,2)+'\n';
  if (new Blob([json]).size > PROJECT_MIB * MIB) {
    fail(Error('This project exceeds the 40 MiB reopen limit.'), $('export-actions'));
    return;
  }
  download(json,'.labelweave.json','application/json');
});
