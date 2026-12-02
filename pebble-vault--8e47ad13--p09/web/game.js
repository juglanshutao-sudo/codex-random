const policies = JSON.parse(document.querySelector('#policy').textContent);
const chambers = JSON.parse(document.querySelector('#data').textContent);
const names = chambers.map(level => level.id);
let book = {};
const storageKey = 'pebble-vault.v1';
try { book = JSON.parse(localStorage.getItem(storageKey)) || {}; } catch { book = {}; }
if (typeof book !== 'object' || Array.isArray(book)) book = {};

function store() {
  try { localStorage.setItem(storageKey, JSON.stringify(book)); } catch { /* Offline play still works. */ }
}

function attempt(level, stones, name) {
  if (stones.has(level.goal)) return '这关已开。可以撤回或进入下一关。';
  if (stones.has(name)) { stones.delete(name); return ''; }
  const miss = level.parents[name].filter(p => !stones.has(p));
  if (miss.length) return '先在 ' + miss.join('、') + ' 放石，再来 ' + name + '。';
  if (stones.size === level.cap) return '三石已满。先点一颗已放的石子取回。';
  stones.add(name);
  return '';
}

function restore(level, history) {
  const stones = new Set();
  if (!Array.isArray(history)) return null;
  for (const name of history) {
    if (!Object.hasOwn(level.parents, name) || attempt(level, stones, name)) return null;
  }
  return stones;
}

function start(level) {
  const sheet = document.querySelector('#room-' + level.id);
  const nodes = [...sheet.querySelectorAll('.node')];
  const history = restore(level, book[level.id]) ? book[level.id] : [];
  book[level.id] = history;
  let stones = restore(level, history);
  const note = sheet.querySelector('.message');
  const undo = sheet.querySelector('.undo');
  const coach = sheet.querySelector('.coach');
  const policy = policies[level.id];
  coach.addEventListener('click', () => {
    const key = Object.keys(level.parents).filter(n => stones.has(n)).join('');
    const [remaining, move] = policy[key];
    const action = move[0] === '+' ? '放上' : '取回';
    note.textContent = '下一手' + action + ' ' + move[1] + '。从当前局面最快还需 ' + remaining + ' 手。';
  });
  function paint(message) {
    const win = stones.has(level.goal);
    for (const node of nodes) {
      const name = node.dataset.name;
      const occupied = stones.has(name);
      node.classList.toggle('occupied', occupied);
      node.setAttribute('aria-pressed', String(occupied));
      node.setAttribute('aria-label', name + (occupied ? '，已放石' : '，空位') +
        (name === level.goal ? '，目标' : ''));
    }
    const rack = sheet.querySelector('.rack');
    rack.textContent = '余石 ' + (level.cap - stones.size) + ' / ' + level.cap;
    sheet.querySelector('.count').textContent = history.length + ' 手';
    const board = new Set();
    const moves = history.map(n => {
      const sign = board.has(n) ? '−' : '+';
      attempt(level, board, n); return sign + n;
    });
    sheet.querySelector('.trace').textContent = moves.join('  ') || '尚未落子';
    undo.disabled = !history.length;
    coach.disabled = win;
    note.textContent = message || (win ? (level.id === '04' ? '四号井已开。核对四张图的通关记录。' : '门已开。可进入下一张关图。') : '点空位放石，点已放的石子取回。');
    sheet.querySelector('.win').hidden = !win;
    sheet.querySelector('.page-link').hidden = !win || level.id === '04';
    document.querySelector('[data-tab="' + level.id + '"]').classList.toggle('solved', win);
  }
  function move(node) {
    const name = node.dataset.name;
    const was = stones.has(name);
    const error = attempt(level, stones, name);
    if (!error) { history.push(name); store(); }
    paint(error || (stones.has(level.goal) ? '' : (was ? '已取回 ' : '已放置 ') + name + '。'));
  }
  for (const node of nodes) {
    node.addEventListener('click', () => move(node));
    node.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); move(node); }
    });
  }
  undo.addEventListener('click', () => { history.pop(); stones = restore(level, history); store(); paint('已撤回上一手。'); });
  paint();
}

function switchRoom() {
  const id = location.hash.replace('#room-', '');
  const pick = names.includes(id) ? id : names[0];
  document.querySelectorAll('.sheet').forEach(s => s.hidden = s.id !== 'room-' + pick);
  document.querySelectorAll('[data-tab]').forEach(link =>
    link.setAttribute('aria-current', link.dataset.tab === pick ? 'page' : 'false'));
}
chambers.forEach(start);
window.addEventListener('hashchange', () => { switchRoom(); window.scrollTo(0,0); });
switchRoom();
document.querySelector('#print').addEventListener('click', () => window.print());
