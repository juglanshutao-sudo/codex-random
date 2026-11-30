(() => {
  'use strict';

  const $ = id => document.getElementById(id);
  const {specimens, traits} = window.ForkData;
  const copy = matrix => matrix.map(row => row.slice());
  let matrix = copy(ForkData.matrix);
  let mode = 'adversary';
  let hidden = -1;
  let par;
  let history = [];
  let node;

  function drawPlate(canvas, specimen, width, height) {
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    PocketArt.draw(ctx, specimen.id, 8, 8, width - 16, height - 16, '#234135', '#a95337', '#f6f2e5');
  }

  function tag(name, text, className) {
    const element = document.createElement(name);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function openSpecimen(index) {
    const specimen = specimens[index];
    drawPlate($('specimen-art'), specimen, 550, 480);
    $('specimen-art').setAttribute('aria-label', specimen.name + '版画');
    $('specimen-name').textContent = specimen.name;
    $('specimen-note').textContent = specimen.note;
    const facts = traits.flatMap((trait, col) => matrix[index][col] ? [tag('li', trait.label)] : []);
    $('facts').replaceChildren(...(facts.length ? facts : [tag('li', '当前没有肯定记录')]));
    $('specimen-dialog').showModal();
  }

  const plates = specimens.map((specimen, index) => {
    const button = tag('button', undefined, 'plate');
    button.type = 'button';
    button.dataset.id = specimen.id;
    const top = tag('span', undefined, 'plate-top');
    top.append(tag('span', 'PL. ' + String(index + 1).padStart(2, '0')), tag('span', '', 'plate-state'));
    const illustration = tag('canvas', undefined, 'illustration');
    illustration.setAttribute('aria-hidden', 'true');
    drawPlate(illustration, specimen, 300, 250);
    const label = tag('span', undefined, 'plate-label');
    label.append(tag('b', specimen.name), tag('small', '查看图版 ↗'));
    button.append(top, illustration, label);
    button.addEventListener('click', () => openSpecimen(index));
    $('cabinet').append(button);
    return button;
  });

  function ask(trait) {
    if (!node.options.some(option => option.trait === trait)) return;
    const focusWasOnQuestion = $('probes').contains(document.activeElement) || document.activeElement === $('recommend');
    const reply = mode === 'adversary' ? ForkSolver.adversary(matrix, node.indices, trait) : null;
    const value = reply ? reply.value : matrix[hidden][trait];
    const before = node.indices.length;
    const after = node.indices.filter(index => matrix[index][trait] === value).length;
    let reason = '';
    if (reply) {
      const other = node.indices.filter(index => matrix[index][trait] !== value);
      const otherDepth = ForkSolver.analyze(matrix, other).depth;
      const decision = reply.depth > otherDepth
        ? '这一支还需 ' + reply.depth + ' 问，另一支只需 ' + otherDepth + ' 问。'
        : (after > other.length ? '两支同样难，馆员保留图版更多的一支。' : '两支的难度与张数都相同，按约定答「无」。');
      reason = '「' + traits[trait].label + '」答' + (value ? '有' : '无') + '。' + decision;
    }
    history.push({trait, value, before, after, reason});
    render();
    if (focusWasOnQuestion) (node.trait === null ? $('result') : $('recommend')).focus({preventScroll: true});
  }

  function probeButton(option) {
    const trait = traits[option.trait];
    const button = tag('button', undefined, 'probe');
    button.dataset.trait = option.trait;
    button.title = trait.detail;
    button.setAttribute('aria-label', '询问' + trait.label + '。' + trait.detail + ' 回答有，剩' + option.yesCount + '张；回答无，剩' + option.noCount + '张。');
    const name = tag('span', trait.label, 'probe-name');
    const split = tag('span', '有 ' + option.yesCount + ' · 无 ' + option.noCount, 'split');
    const bar = tag('span', undefined, 'tinybars');
    bar.setAttribute('aria-hidden', 'true');
    const mark = tag('i');
    mark.style.width = (100 * option.yesCount / (option.yesCount + option.noCount)) + '%';
    bar.append(mark);
    button.append(name, split, bar);
    button.addEventListener('click', () => ask(option.trait));
    return button;
  }

  function renderQuestions() {
    const terminal = node.trait === null;
    $('jump-probes').href = terminal ? '#result' : '#question-title';
    $('jump-probes').textContent = terminal ? '看结果 ↓' : '去提问 ↓';
    $('question-help').hidden = terminal;
    $('recommend').hidden = terminal;
    $('probes').replaceChildren();
    $('result').hidden = !terminal;
    if (terminal) {
      const names = node.indices.map(index => specimens[index].name).join('、');
      const exact = node.indices.length === 1;
      $('result').replaceChildren(
        tag('small', exact ? '已锁定图版' : '这些图版仍无法区分'),
        tag('h3', names),
        tag('p', exact ? '本轮 ' + history.length + ' 问，最坏情况的最优基准为 ' + par + ' 问。' +
          (mode === 'adversary' ? (history.length === par ? '你达到了基准。' : '撤回一步，试试怎样缩短路径。') : '可点图版核对记录。') :
          '它们在当前表中的每项记录都相同。可以修改特征表，再试一次。'));
      return;
    }
    // Keep named observations in catalogue order so a person can choose their own path.
    const options = [...node.options].sort((a, b) => a.trait - b.trait);
    const make = items => items.map(probeButton);
    $('probes').append(...make(options.slice(0, 4)));
    if (options.length > 4) {
      const details = tag('details');
      details.id = 'more-probes';
      details.append(tag('summary', '其余 ' + (options.length - 4) + ' 个特征'), ...make(options.slice(4)));
      $('probes').append(details);
    }
  }

  function render() {
    const indices = ForkSolver.candidates(matrix, history);
    node = ForkSolver.analyze(matrix, indices);
    const latest = history[history.length - 1];
    $('last-answer').hidden = !latest?.reason;
    $('last-answer').textContent = latest?.reason || '';
    $('asked').textContent = history.length + ' 问';
    $('depth').textContent = node.depth + ' 问';
    $('count').textContent = '候选 ' + indices.length + ' / ' + specimens.length;
    $('round-state').textContent = latest ?
      '最近回报：' + traits[latest.trait].label + ' · ' + (latest.value ? '有' : '无') :
      (mode === 'adversary' ? '馆员尚未选定图版，等待你出题。' : '已封存一张图版，等待第一次提问。');
    plates.forEach((plate, index) => {
      const eliminated = !indices.includes(index);
      const identified = !eliminated && indices.length === 1;
      plate.classList.toggle('eliminated', eliminated);
      plate.classList.toggle('identified', identified);
      const state = identified ? '已锁定' : eliminated ? '已排除' : '';
      plate.querySelector('.plate-state').textContent = state;
      plate.setAttribute('aria-label', specimens[index].name + '，' + (state || '候选') + '，查看档案');
    });
    $('undo').disabled = history.length === 0;
    const trace = history.map((step, index) => {
      const li = tag('li');
      li.append(tag('strong', String(index + 1).padStart(2, '0') + '　' + traits[step.trait].label),
        tag('span', (step.value ? '有' : '无') + '　' + step.before + ' → ' + step.after + ' 张'));
      return li;
    });
    if (!trace.length) trace.push(tag('li', '你的问题、标本的回答和候选数会按顺序记在这里。', 'empty-trace'));
    $('trace').replaceChildren(...trace);
    renderQuestions();
  }

  function startRound(chosen = -1) {
    if (mode === 'fixed' && chosen < 0) {
      const pool = specimens.map((_, i) => i).filter(i => i !== hidden);
      chosen = pool[Math.floor(Math.random() * pool.length)];
    }
    hidden = chosen;
    history = [];
    par = ForkSolver.analyze(matrix).depth;
    $('new-round').textContent = mode === 'adversary' ? '重新挑战 ↻' : '换一张图版 ↻';
    $('adversary-mode').setAttribute('aria-pressed', String(mode === 'adversary'));
    $('fixed-mode').setAttribute('aria-pressed', String(mode === 'fixed'));
    $('intro-rule').textContent = mode === 'adversary'
      ? '你选问题，馆员总是留下最难辨的一组。' +
        (par ? '试试能否在 ' + par + ' 问内锁定结果。' : '当前的特征记录完全相同。')
      : '柜中藏着一张预先选定的图版。选一个特征发问，看哪几张仍有可能。';
    render();
  }

  function switchMode(next) {
    if (next !== mode) { mode = next; startRound(); }
  }
  $('adversary-mode').addEventListener('click', () => switchMode('adversary'));
  $('fixed-mode').addEventListener('click', () => switchMode('fixed'));
  $('recommend').addEventListener('click', () => ask(node.trait));
  $('undo').addEventListener('click', () => { history.pop(); render(); });
  $('new-round').addEventListener('click', () => startRound());
  $('close-specimen').addEventListener('click', () => $('specimen-dialog').close());
  $('open-tree').addEventListener('click', () => ForkAtlas.tree(matrix));
  $('open-matrix').addEventListener('click', () => ForkAtlas.matrix(matrix, next => {
    matrix = copy(next);
    startRound();
  }));
  const requested = new URLSearchParams(location.search).get('specimen');
  const chosen = specimens.findIndex(specimen => specimen.id === requested);
  if (chosen >= 0) mode = 'fixed';
  startRound(chosen);
})();
