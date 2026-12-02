import { start, step, encode, replay, clock, riders, paces, rivals, laps } from './engine.mjs';
import { drawTrack } from './track.mjs';
const $ = (id) => document.getElementById(id);
const choices = [...document.querySelectorAll('[data-pace]')],
  key = 'pursuit-line:last:v1';
const names = { win: '本队获胜', loss: '对手获胜', dnf: '未能完赛', tie: '同秒平局' };
const notes = {
  float: '降低速度，给疲劳队员留出距离余量。',
  tempo: '按巡航速度过线，轮换能分摊迎风消耗。',
  drive: '抢回秒差，领骑与跟骑的体能消耗都会上升。',
};
let live = start(),
  pace = 'tempo',
  saved = null,
  viewing = null,
  tick = 0,
  baseline = null;
function command() {
  return { pace, rotate: $('rotate').checked, release: $('release').checked };
}
function clearTactics() {
  $('rotate').checked = false;
  $('release').checked = false;
  $('tactic').open = false;
}
try {
  const record = JSON.parse(localStorage.getItem(key));
  if (record && replay(record).ending) saved = record;
} catch {}
function delta(gap) {
  return gap === null
    ? '—'
    : gap === 0
      ? '齐平'
      : (gap < 0 ? '−' : '+') + (Math.abs(gap) / 1000).toFixed(3) + ' s';
}
function render(previous = null) {
  const s = viewing ? replay(viewing, tick) : live,
    ended = !!s.ending;
  $('league').textContent = '对阵 ' + rivals[s.course];
  $('time').textContent = clock(s.third);
  $('rtime').textContent = clock(s.rival);
  $('gap').textContent = delta(s.gap);
  $('glabel').textContent =
    s.gap === null ? '同圈时间差' : s.gap < 0 ? '本队领先' : s.gap > 0 ? '本队落后' : '同圈时间差';
  $('result').textContent = s.ending ? names[s.ending] : s.lap ? '第 ' + s.lap + ' 圈' : '发车就位';
  const split = s.splits.at(-1);
  $('summary').textContent = split
    ? [
        split.release ? '领骑战术离队' : split.rotate ? '已换领骑' : '保持队列',
        split.finishers[2] ? '计时轮 ' + riders[split.finishers[2].id].name : '不足三人',
        ...split.dropped.map(
          (d) => riders[d.id].name + (d.reason === 'tactical' ? ' 退赛' : ' 掉队'),
        ),
      ].join(' · ')
    : '从相对的直道发车，十六圈后比较第三轮时间。';
  const reference = baseline?.splits[s.lap - 1];
  $('comparison').hidden = !baseline || !s.lap || !!viewing;
  if (baseline && !reference && s.lap > baseline.lap)
    $('comparison').textContent = '原方案在第 ' + baseline.lap + ' 圈退赛。';
  if (reference) {
    $('comparison').textContent =
      reference.third === null
        ? '原方案在本圈退赛。'
        : s.third === null
          ? '本轮缺员；原方案 ' + clock(reference.third)
          : '对照原方案 ' +
            clock(reference.third) +
            ' · ' +
            (s.third === reference.third
              ? '同秒'
              : (s.third < reference.third ? '快 ' : '慢 ') +
                (Math.abs(s.third - reference.third) / 1000).toFixed(3) +
                ' 秒');
  }
  $('controls').hidden = ended || !!viewing;
  $('finish').hidden = !ended || !!viewing;
  $('review').hidden = !viewing;
  $('bench-title').textContent = viewing ? '逐圈回放' : ended ? '比赛结果' : '场边指挥';
  if (ended)
    $('finishtext').textContent =
      s.ending === 'dnf'
        ? '第 ' + s.lap + ' 圈仅剩 ' + s.order.length + ' 名队员，没有第三轮成绩。'
        : names[s.ending] +
          ' · ' +
          riders[split.finishers[2].id].name +
          ' 在 ' +
          clock(s.third) +
          ' 压线。';
  if (viewing) {
    $('scrub').max = viewing.actions.length;
    $('scrub').value = tick;
    $('scrubval').textContent = tick + ' / ' + viewing.actions.length;
    $('prev').disabled = tick === 0;
    $('next').disabled = tick === viewing.actions.length;
    $('branch').disabled = ended;
  }
  $('upcoming').textContent = '第 ' + Math.min(laps, s.lap + 1) + ' / 16 圈';
  for (const b of choices) b.setAttribute('aria-pressed', String(pace === b.dataset.pace));
  $('pace-note').textContent = notes[pace];
  $('rotate').disabled = !s.lap;
  $('change').textContent = !s.lap
    ? '首圈固定队列'
    : s.order.length > 1
      ? riders[s.order[0]].name + ' → ' + riders[s.order[1]].name
      : '';
  $('release').disabled = !s.lap || s.order.length !== 4;
  const projected = !viewing && !ended ? step(s, command()) : null;
  $('budget-label').textContent = projected ? '本圈预计消耗 / 剩余体能' : '剩余体能';
  $('roster').replaceChildren();
  const occupants = [...s.order, ...s.drops.map((d) => d.id)];
  for (const [i, id] of occupants.entries()) {
    const li = document.createElement('li'),
      out = !s.order.includes(id);
    li.className = 'rider' + (s.energy[id] < 25 ? ' low' : '');
    li.innerHTML =
      '<span class="rank"></span><strong></strong><div class="energy"><span></span></div><span class="number"></span>';
    li.querySelector('.rank').textContent = out ? '×' : String(i + 1).padStart(2, '0');
    li.querySelector('strong').textContent = riders[id].name;
    const role = document.createElement('small');
    role.textContent = out
      ? s.drops.find((d) => d.id === id)?.reason === 'tactical'
        ? '战术退赛'
        : '已掉队'
      : i === 0
        ? '领骑'
        : i === 2
          ? '计时轮'
          : '跟骑';
    li.querySelector('strong').append(role);
    li.querySelector('.energy span').style.width = (100 * s.energy[id]) / riders[id].stock + '%';
    if (projected && !out) {
      const cost = document.createElement('small');
      const d = projected.drops.find((item) => item.id === id);
      cost.textContent = d
        ? d.reason === 'tactical'
          ? '将退'
          : '将掉'
        : '−' + (s.energy[id] - projected.energy[id]);
      li.querySelector('.number').append(cost);
    }
    li.querySelector('.number').append(String(s.energy[id]));
    $('roster').append(li);
  }
  $('rows').replaceChildren();
  for (const x of [...s.splits].reverse()) {
    const tr = document.createElement('tr');
    for (const v of [
      x.lap,
      riders[x.leader].name,
      paces[x.pace].name + (x.rotate ? ' ↺' : ''),
      clock(x.third),
      delta(x.gap),
      x.dropped
        .map((d) => riders[d.id].name + (d.reason === 'tactical' ? ' 退赛' : ''))
        .join('、') || '—',
    ]) {
      const td = document.createElement('td');
      td.textContent = v;
      tr.append(td);
    }
    $('rows').append(tr);
  }
  $('count').textContent = s.lap + ' / 16';
  $('saved').hidden = !saved || !!viewing;
  drawTrack(s, previous);
}
choices.forEach(
  (b) =>
    (b.onclick = () => {
      pace = b.dataset.pace;
      render();
    }),
);
$('rotate').onchange = () => {
  if ($('rotate').checked) $('release').checked = false;
  render();
};
$('release').onchange = () => {
  if ($('release').checked) $('rotate').checked = false;
  render();
};
$('ride').onclick = () => {
  const prev = live;
  live = step(live, command());
  clearTactics();
  if (live.ending) {
    saved = encode(live);
    try {
      localStorage.setItem(key, JSON.stringify(saved));
    } catch {}
  }
  render(prev);
};
function watch(record) {
  viewing = record;
  tick = 0;
  render();
  $('scrub').focus();
}
$('watch').onclick = () => watch(encode(live));
$('saved').onclick = () => watch(saved);
$('scrub').oninput = (e) => {
  tick = Number(e.target.value);
  render();
};
$('prev').onclick = () => {
  tick--;
  render();
};
$('next').onclick = () => {
  tick++;
  render();
};
$('back').onclick = () => {
  viewing = null;
  render();
};
$('branch').onclick = () => {
  live = replay(viewing, tick);
  baseline = replay(viewing);
  viewing = null;
  pace = 'tempo';
  clearTactics();
  render();
  $('ride').focus();
};
$('reset').onclick = () => {
  live = start($('course').value);
  viewing = null;
  baseline = null;
  pace = 'tempo';
  clearTactics();
  render();
};
render();
