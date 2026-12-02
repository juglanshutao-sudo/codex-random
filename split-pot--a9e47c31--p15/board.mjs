import {names, labels, species, ROUNDS, newGame, apply, archive, restore, canDefer, totals, value} from './engine.mjs';

import {afterword} from './strategy.mjs';

const byId = id => document.getElementById(id);
const storeKey = 'split-pot-harbor-v1';
let state = newGame('LOW-TIDE');
let draft = Array(6).fill(-1);
let selected = 0;
let recovery = '';
try {
  const saved = JSON.parse(localStorage.getItem(storeKey));
  if (saved) {
    state = restore(saved.game);
    if (state.phase === 'split' && Array.isArray(saved.draft) && saved.draft.length === 6
        && saved.draft.every(n => Number.isInteger(n) && n >= -1 && n <= 2)) draft = saved.draft;
  }
} catch { recovery = 'The stored match could not be read. A fresh table is open.'; }

function save() {
  try {localStorage.setItem(storeKey, JSON.stringify({game:archive(state), draft}));}
  catch {announce('Browser storage unavailable. Export your replay to keep this match.');}
}
let alertTimer;
function announce(message) {
  clearTimeout(alertTimer);
  byId('status').textContent = message;
  alertTimer = setTimeout(() => { byId('status').textContent = ''; }, 4500);
}
const crateName = i => 'Crate ' + labels[i];
const speciesName = card => species[card.kind];
function good(card) {
  const name = speciesName(card);
  const bonus = card.kind === state.goals[0] ? '<span class="bonus" aria-label="Contract bonus two">+2</span>' : '';
  return '<div class="good k' + card.kind + '"><span class="pip" aria-label="Base value ' + card.base + '">' + card.base + '</span>' + bonus
    + '<img alt="" src="./art/' + name.toLowerCase() + '.svg"><span class="gname">' + name + '</span></div>';
}
function perform(action) {
  try {
    apply(state, action);
    draft = Array(6).fill(-1);
    selected = 0;
    save(); render();
    byId('title').focus({preventScroll:true});
    window.scrollTo(0, 0);
  } catch (e) {announce(e.message);}
}
function fresh(seed) {
  state = newGame(seed);
  draft = Array(6).fill(-1);
  selected = 0;
  save(); render(); byId('dialog').close(); window.scrollTo(0, 0);
}
function openDialog(title, html) {
  byId('dialogTitle').textContent = title;
  byId('dialogBody').innerHTML = html;
  if (!byId('dialog').open) byId('dialog').showModal();
}
function winner() {
  const margin = totals(state, 0) - totals(state, 1);
  return margin === 0 ? 'A shared victory.' : margin > 0 ? 'You win the harbor.' : 'Marlow wins the harbor.';
}
function section(title, detail) {
  return '<div class="section-head"><h2>' + title + '</h2><span class="smallnum">' + detail + '</span></div>';
}
function actionbar(title, desc, button, action, disabled = false) {
  return '<div class="actionbar"><div><h3>' + title + '</h3><p>' + desc + '</p></div><button class="secondary" data-action="' + action + '"' + (disabled ? ' disabled' : '') + '>' + button + '</button></div>';
}
function crate(group, lot) {
  const cargo = state.deals[state.round];
  const taken = state.taken.find(t => t.lot === lot);
  const available = !taken && state.phase === 'pick';
  const outcome = taken ? (taken.player === 0 ? 'Your haul' : 'Marlow’s haul') : 'Released';
  return '<article class="crate' + (taken ? ' taken' : '') + '"><div class="crate-head"><span class="letter" aria-hidden="true">' + labels[lot] + '</span><h3>' + crateName(lot) + '</h3><span class="eyetag">' + group.length + ' catch</span></div><div class="goods">'
    + group.map(i => good(cargo[i])).join('') + '</div><div class="footline"><span>Your value</span><strong>' + value(cargo, group, state.goals[0]) + ' pts</strong></div>'
    + (available ? '<button class="primary" data-lot="' + lot + '">Claim ' + labels[lot] + ' →</button>' : '<div class="result">' + outcome + '</div>') + '</article>';
}
function draftTable() {
  const cargo = state.deals[state.round];
  const choices = cargo.map((c, i) => '<button aria-pressed="' + (i === selected) + '" data-good="' + i + '">' + good(c) + '<span class="where">' + (draft[i] < 0 ? 'Unpacked' : crateName(draft[i])) + '</span></button>').join('');
  const groups = labels.map((_, i) => draft.map((n, id) => n === i ? id : -1).filter(id => id >= 0));
  const crates = groups.map((group, i) => '<article class="crate draftcrate"><div class="crate-head"><h3>' + crateName(i) + '</h3><span class="eyetag">' + value(cargo, group, state.goals[0]) + ' pts</span></div><div class="items">' + (group.map(id => speciesName(cargo[id]) + ' ' + cargo[id].base).join(' · ') || 'Empty crate') + '</div><button class="secondary place" data-place="' + i + '">Place in ' + labels[i] + '</button></article>').join('');
  return section('Packing bench', (6 - draft.filter(n => n === -1).length) + ' of 6 packed') + '<div class="catchlist">' + choices + '</div>' + section('Your three crates', 'Each needs a catch') + '<div class="crates">' + crates + '</div>'
    + actionbar('Ready to offer?', 'You can move any catch before sealing.', 'Seal the crates →', 'seal', draft.includes(-1) || groups.some(g => !g.length));
}
function nextManifest() {
  if (state.round + 1 >= ROUNDS) return '';
  return '<details><summary>Next round’s manifest</summary><p>' + state.deals[state.round+1].map(c => speciesName(c) + ' ' + c.base).join(' · ') + '</p></details>';
}
let lastAnalyzed;
let solvedGame;
function analysis(row) {
  if (lastAnalyzed !== state || !solvedGame) {
    solvedGame = afterword(state); lastAnalyzed = state;
  }
  const solved = solvedGame[row.round];
  const sign = n => n > 0 ? '+' + n : String(n);
  const cargo = state.deals[row.round].map((c,i) => '#' + (i+1) + ' ' + speciesName(c) + ' ' + c.base).join(', ');
  return '<h3>Open-contract analysis</h3><p>Projected margin from this round: ' + sign(solved.openingMargin) + ' pts with optimal play. The solver knows both contracts and the remaining manifest.</p>'
    + '<table><thead><tr><th>Decision</th><th>Your line</th><th>Best line</th></tr></thead><tbody>' + solved.decisions.map(d =>
      '<tr><th>' + d.kind + '</th><td>' + d.played + ' (' + sign(d.margin) + ')</td><td>' + d.example + ' (' + sign(d.best) + ')</td></tr>').join('') + '</tbody></table>'
    + (row.divider === 0 ? '<p>Packing indices: ' + cargo + '. Slashes separate crates.</p>' : '');
}
function ledgerRows(includeAnalysis = false) {
  return state.history.map(r => '<details><summary>Round ' + (r.round+1) + ' · You +' + r.payouts[0].total + ' / Marlow +' + (state.phase === 'end' ? r.payouts[1].total : r.payouts[1].base) + (state.phase === 'end' ? '' : ' base') + '</summary><p>Divider: ' + names[r.divider] + '. ' + (r.deferred === null ? 'No seal spent.' : names[r.deferred] + ' spent a seal.') + ' Pick order: ' + r.taken.map(t => names[t.player] + ' → ' + crateName(t.lot)).join(', ') + '.</p>'
    + '<p>' + r.groups.map((g,i) => crateName(i) + ' [' + g.map(id => { const c = state.deals[r.round][id]; return speciesName(c) + ' ' + c.base; }).join(', ') + ']').join(' · ') + '</p>' + (includeAnalysis ? analysis(r) : '') + '</details>').join('');
}
function render() {
  const s = state;
  const ended = s.phase === 'end';
  const settled = s.phase === 'settled';
  const picking = s.phase === 'pick';
  const heading = ended ? winner() : settled ? 'Catch landed.' : picking ? 'Choose your crate.' : 'Divide the catch.';
  byId('title').textContent = heading;
  byId('eyebrow').textContent = 'Round ' + String(s.round+1).padStart(2,'0') + ' / 06   ·   ' + (ended ? 'Final tally' : settled ? 'Settlement' : picking ? (s.taken.length ? 'Second pick' : 'First pick') : 'Your offer');
  let instruction;
  if (ended) instruction = 'Both contracts are open. Compare the scores and revisit your choices.';
  else if (settled) instruction = 'Both crews have claimed a crate. The unclaimed catch goes back to sea.';
  else if (!picking) instruction = 'Select a catch, then place it in a crate. ' + (s.priority === 0 ? 'You have first pick.' : 'Marlow has first pick.');
  else if (s.taken.length) instruction = 'Marlow claimed ' + crateName(s.taken[0].lot) + '. Choose one of the two remaining crates.';
  else if (s.deferred === 1) instruction = 'Marlow spent a seal to go second. Take first from your own split.';
  else if (s.priority === 0) instruction = 'Your saved priority gives you first pick from your own split.';
  else instruction = 'Marlow split the catch. ' + (canDefer(s) ? 'Take one crate or spend a seal to go second.' : 'Take first from the three crates.');
  byId('instruction').textContent = instruction;
  byId('contract').textContent = species[s.goals[0]] + ' +2 each';
  byId('yours').textContent = totals(s, 0) + ' pts';
  byId('rivalLabel').textContent = ended ? 'Marlow · final' : 'Marlow · public base';
  byId('hiddenScore').hidden = ended;
  byId('rival').title = ended ? 'Includes contract bonuses' : 'Contract bonuses are revealed after round six';
  byId('rival').textContent = totals(s,1,ended ? 'total' : 'base') + ' pts';
  byId('seals').textContent = 'You ' + s.seals[0] + ' · Marlow ' + s.seals[1];
  byId('seedLabel').textContent = 'Harbor seed · ' + s.seed;
  let html;
  if (s.phase === 'split') html = draftTable();
  else {
    html = section(ended ? 'Final landing' : 'The landing', names[s.divider] + ' divided') + '<div class="crates">' + s.groups.map(crate).join('') + '</div>';
    if (canDefer(s)) html += actionbar('Trade for priority', 'Marlow takes first now. You divide and take first next round.', 'Defer · 1 seal', 'defer') + nextManifest();
    if (settled) html += actionbar('Round ' + (s.round+1) + ' settled', 'Your haul +' + s.history.at(-1).payouts[0].total + ' pts. Next divider: ' + names[1 - s.divider] + '.', 'Next round →', 'next');
    if (ended) html += actionbar('Contracts revealed', 'You: ' + species[s.goals[0]] + '. Marlow: ' + species[s.goals[1]] + '. Each matching catch scored +2.', 'Play this seed again', 'again') + section('Strategy log', '6 rounds') + ledgerRows(true);
  }
  byId('table').innerHTML = html;
}
byId('table').addEventListener('click', e => {
  const button = e.target.closest('button');
  if (!button) return;
  const data = button.dataset;
  if ('lot' in data) perform({type:'take', lot:Number(data.lot)});
  if ('good' in data) {
    selected = Number(data.good); render();
    document.querySelector('[data-good="' + selected + '"]').focus();
  }
  if ('place' in data) {
    draft[selected] = Number(data.place);
    const next = draft.indexOf(-1);
    if (next >= 0) selected = next;
    save(); render();
    document.querySelector('[data-good="' + selected + '"]').focus({preventScroll:true});
  }
  if (data.action === 'defer' || data.action === 'next') perform({type:data.action});
  if (data.action === 'seal') perform({type:'split', groups:labels.map((_,i) => draft.flatMap((group,id) => group === i ? [id] : []))});
  if (data.action === 'again') fresh(state.seed);
});
byId('close').onclick = () => byId('dialog').close();
byId('rules').onclick = () => openDialog('Harbor rules', '<ol><li>Earn the most points in six rounds. Printed catch values are public. Each crew has a private species contract worth +2 on every matching catch. Contracts may match.</li><li>The divider alternates, starting with Marlow. Put all six catches into three nonempty crates in any proportions.</li><li>The other crew normally picks first. Each crew keeps one crate. The third is released.</li><li>Each crew starts with two public tide seals. The ordinary first picker may spend one to go second now and divide and pick first next round. That priority is compulsory and expires after one round. Deferring is unavailable in round six.</li><li>Your displayed score includes your bonus. Marlow shows base points until both contracts open at the end. Unused seals have no value. A tie is shared.</li></ol>');
byId('log').onclick = () => openDialog('Logbook', state.history.length ? ledgerRows(state.phase === 'end') : '<p>Your first settlement will appear here after both crates are claimed.</p>');
byId('new').onclick = () => {
  openDialog('Open a new table', '<p>A seed determines all six catches and both contracts. Starting a table replaces your current match.</p><form id="seedForm"><label for="seed">Harbor seed</label><input type="text" id="seed" maxlength="32" required pattern="[a-zA-Z0-9\\-]{1,32}"><button class="primary">Start game →</button></form>');
  byId('seed').value = 'TIDE-' + crypto.getRandomValues(new Uint32Array(1))[0].toString(36).toUpperCase();
  byId('seedForm').onsubmit = e => {e.preventDefault(); try {fresh(byId('seed').value.trim());} catch (err) {announce(err.message);}};
};
byId('replays').onclick = () => {
  openDialog('Replay files', '<p>Export the seed and move list. Importing a replay rebuilds its board and replaces your current table. An unsealed packing draft is only saved in this browser.</p><div class="dialog-actions"><button class="primary" id="export">Export JSON</button><label class="file">Import JSON<input type="file" id="import" accept=".json,application/json"></label></div><p id="replayError" role="alert"></p>');
  byId('export').onclick = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(archive(state),null,2)], {type:'application/json'}));
    const a = document.createElement('a'); a.href=url; a.download='split-pot-' + state.seed + '.json'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  byId('import').onchange = async e => {
    try {
      const file = e.target.files[0];
      if (!file || file.size > 65536) throw Error('Choose a replay file smaller than 64 KB.');
      const restored = restore(JSON.parse(await file.text()));
      state = restored; draft = Array(6).fill(-1); selected=0; save(); render(); byId('dialog').close(); announce('Replay restored.');
    } catch (err) {byId('replayError').textContent = err.message;}
  };
};
byId('title').tabIndex = -1;
render();
if (recovery) announce(recovery);
