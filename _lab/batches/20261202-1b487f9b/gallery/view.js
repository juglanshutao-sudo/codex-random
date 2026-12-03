'use strict';
const catalogue = window.batchWorks;
const entries = document.getElementById('entries');
const detail = document.getElementById('detail');
const query = document.getElementById('query');
const direction = document.getElementById('direction');
const count = document.getElementById('count');
const element = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const link = (text, href, cls) => {
  const node = element('a', text, cls);
  node.href = href;
  return node;
};
let selected = location.hash.slice(1);
function show(work) {
  detail.replaceChildren();
  if (!work) { detail.append(element('p', '没有符合条件的作品。')); return; }
  const local = '../../../' + encodeURIComponent(work.path) + '/';
  const source = 'https://github.com/juglanshutao-sudo/codex-random/tree/main/' + encodeURIComponent(work.path) + '/';
  const heading = element('h2', work.title);
  heading.id = 'detail-heading';
  heading.tabIndex = -1;
  detail.append(element('p', work.slot + '  ·  ' + work.category, 'genre'), heading, element('p', work.summary,'summary'));
  if (work.preview) {
    const frame = element('div', undefined, 'plate');
    const media = element(work.media);
    if (work.media === 'img') media.alt = work.title + '的实际输出或运行画面';
    else { media.controls = true; media.preload = 'none'; }
    media.src = local + work.preview;
    frame.append(media);
    detail.append(frame);
  }
  const actions = element('div', undefined, 'actions');
  actions.append(link(work.action, work.readableDemo || local + work.demo, 'primary'), link('源码与说明', source), link('独立审查', source.replace('/tree/', work.review.endsWith('/') ? '/tree/' : '/blob/') + work.review));
  detail.append(actions, element('p','在项目目录运行','runlabel'),element('pre', work.run, 'code'),element('p', work.status, 'status'));
}
function render() {
  const words = query.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
  const visible = catalogue.filter(w => (!direction.value || w.category === direction.value) && words.every(k => w.search.toLocaleLowerCase().includes(k)));
  if (!visible.some(w => w.slot === selected)) selected = visible[0]?.slot || '';
  count.textContent = visible.length + ' 项作品';
  entries.replaceChildren();
  for (const w of visible) {
    const button = element('button', undefined, 'entry');
    button.type = 'button'; button.dataset.slot = w.slot;
    button.setAttribute('aria-current', String(w.slot === selected));
    button.append(element('span',w.slot,'number'),element('span',w.title));
    entries.append(button);
  }
  show(visible.find(w => w.slot === selected));
}
entries.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  selected = button.dataset.slot;
  history.replaceState(null,'','#'+selected);
  render();
  const chosen = entries.querySelector('[aria-current="true"]');
  if (event.detail === 0) detail.querySelector('.primary').focus();
  else chosen.focus({preventScroll:true});
});
for (const name of [...new Set(catalogue.map(w => w.category))]) direction.add(new Option(name, name));
query.addEventListener('input',render); direction.addEventListener('change',render);
document.querySelector('.skip').addEventListener('click',event => {
  event.preventDefault();
  detail.querySelector('h2')?.focus();
});
window.addEventListener('hashchange',() => {selected=location.hash.slice(1);render();});
render();
